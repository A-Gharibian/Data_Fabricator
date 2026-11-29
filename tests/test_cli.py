import json
import logging
import os
import stat
import sys

import pandas as pd
import pytest

from data_fabricator.__main__ import main
from data_fabricator.fabricated_generator import generate_synthetic_data


def run(output: str, n_samples: int = 8, seed: int = 1, *extra: str) -> int:
    return main(["--n-samples", str(n_samples), "--seed", str(seed), "--output", output,
                 *extra])


def expected(n_samples: int, seed: int) -> pd.DataFrame:
    data = generate_synthetic_data(n_samples=n_samples, output_file=None, seed=seed)
    return data.reset_index(drop=True)


def test_writes_a_local_path_and_leaves_nothing_beside_it(tmp_path) -> None:
    target = tmp_path / "out.csv"

    assert run(str(target), 16, 5) == 0

    assert list(tmp_path.iterdir()) == [target]
    pd.testing.assert_frame_equal(pd.read_csv(target), expected(16, 5))


@pytest.mark.parametrize("name", ["out.csv.gz", "out.csv.tar.gz"])
def test_infers_compression_from_the_target_name(name, tmp_path) -> None:
    target = tmp_path / name

    assert run(str(target), 16, 5) == 0

    assert list(tmp_path.iterdir()) == [target]
    assert target.read_bytes()[:2] == b"\x1f\x8b"
    pd.testing.assert_frame_equal(pd.read_csv(target), expected(16, 5))


def test_reads_the_generator_configuration_from_a_json_file(tmp_path) -> None:
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"feature_generators": {"categorical_features": {
        "enable": True, "labels_only": True, "labels": ["Control", "Treatment"]}}}))
    target = tmp_path / "out.csv"

    assert run(str(target), 24, 3, "--config", str(config)) == 0

    written = pd.read_csv(target)
    assert list(written.columns) == ["Cohort_Class"]
    assert set(written["Cohort_Class"]).issubset({"Control", "Treatment"})


def test_perfect_separation_uses_the_first_label_for_one_row(tmp_path) -> None:
    config = tmp_path / "config.json"
    config.write_text(json.dumps({
        "feature_generators": {"categorical_features": {
            "enable": True, "labels": ["Control", "Treatment"],
        }},
        "ground_truths": {"class_clustering": {
            "enforce_perfect_separation": True, "target_label": "Group",
        }},
    }))
    target = tmp_path / "out.csv"

    assert run(str(target), 1, 3, "--config", str(config)) == 0

    written = pd.read_csv(target)
    assert written.shape == (1, 7)
    assert written["Group"].tolist() == ["Control"]


@pytest.mark.parametrize(("config", "section"), [
    ({"feature_generators": None}, "feature_generators"),
    ({"feature_generators": {"categorical_features": []}}, "feature_generators.categorical_features"),
    ({"ground_truths": None}, "ground_truths"),
    ({"ground_truths": {"class_clustering": "invalid"}}, "ground_truths.class_clustering"),
])
def test_refuses_non_object_config_sections(config, section, tmp_path, capsys) -> None:
    config_path = tmp_path / "config.json"
    config_path.write_text(json.dumps(config))
    target = tmp_path / "out.csv"

    with pytest.raises(SystemExit) as stopped:
        run(str(target), 8, 1, "--config", str(config_path))

    assert stopped.value.code == 2
    assert f"{section} must be a JSON object" in capsys.readouterr().err
    assert not target.exists()


@pytest.mark.parametrize("argv", [["--n-samples", "0"], ["--seed", "-1"],
                                  ["--config", "missing.json"]])
def test_refuses_bad_arguments_before_writing(argv, tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)

    with pytest.raises(SystemExit) as stopped:
        main(argv)

    assert stopped.value.code == 2
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("output", [
    "file:///out.csv",
    "memory://out.csv",
    "s3://bucket/out.csv",
    "C://out.csv",
])
def test_refuses_a_url_or_protocol(output, tmp_path, monkeypatch, caplog) -> None:
    monkeypatch.chdir(tmp_path)

    with caplog.at_level(logging.ERROR):
        assert run(output) == 1

    assert "only a local file path is written" in caplog.text
    assert list(tmp_path.iterdir()) == []


@pytest.mark.skipif(sys.platform != "win32", reason="a ':' is part of a POSIX name")
@pytest.mark.parametrize("name", ["file:out.csv", "name.csv:stream", "{drive}victim.csv"])
def test_refuses_a_colon_after_the_drive_on_windows(name, tmp_path, monkeypatch,
                                                    caplog) -> None:
    monkeypatch.chdir(tmp_path)
    victim = tmp_path / "victim.csv"
    victim.write_text("kept\n")

    with caplog.at_level(logging.ERROR):
        assert run("./" + name.format(drive=tmp_path.drive)) == 1

    assert "after the drive" in caplog.text
    assert list(tmp_path.iterdir()) == [victim]
    assert victim.read_text() == "kept\n"


def test_refuses_a_link_and_leaves_its_target(tmp_path, caplog) -> None:
    target = tmp_path / "kept.csv"
    target.write_text("kept\n")
    link = tmp_path / "link.csv"
    try:
        os.symlink(target, link)
    except (OSError, NotImplementedError):
        pytest.skip("this system cannot create a symbolic link")

    with caplog.at_level(logging.ERROR):
        assert run(str(link)) == 1

    assert "it is a link" in caplog.text
    assert link.is_symlink()
    assert target.read_text() == "kept\n"


def test_replaces_a_hard_link_instead_of_writing_through_it(tmp_path) -> None:
    other_name = tmp_path / "other.csv"
    other_name.write_text("kept\n")
    target = tmp_path / "out.csv"
    try:
        os.link(other_name, target)
    except (OSError, NotImplementedError):
        pytest.skip("this system cannot create a hard link")

    assert run(str(target)) == 0

    assert other_name.read_text() == "kept\n"
    assert len(pd.read_csv(target)) == 8


def test_refuses_a_read_only_target(tmp_path, caplog) -> None:
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        pytest.skip("root can write a read-only file")
    target = tmp_path / "out.csv"
    target.write_text("kept\n")
    os.chmod(target, stat.S_IREAD)
    try:
        with caplog.at_level(logging.ERROR):
            assert run(str(target)) == 1

        assert "not writable" in caplog.text
        assert target.read_text() == "kept\n"
    finally:
        os.chmod(target, stat.S_IREAD | stat.S_IWRITE)

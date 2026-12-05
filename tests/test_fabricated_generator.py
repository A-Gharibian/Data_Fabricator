import copy
import itertools
import logging
from types import MappingProxyType

import numpy as np
import pandas as pd

from data_fabricator.fabricated_generator import generate_synthetic_data


def test_default_data_is_deterministic_and_scaled() -> None:
    first = generate_synthetic_data(n_samples=32, output_file=None, seed=7)
    second = generate_synthetic_data(n_samples=32, output_file=None, seed=7)

    assert list(first.columns) == [f"Feature_{number}" for number in range(1, 7)]
    assert list(first.index) == list(range(1000, 1032))
    assert first.shape == (32, 6)
    assert first.equals(second)
    assert ((first >= 0) & (first <= 1)).all().all()


def test_interleaved_seeds_reproduce_exactly() -> None:
    # A, B, A: state carried from one call to the next would change the third.
    first = generate_synthetic_data(n_samples=200, output_file=None, seed=42)
    generate_synthetic_data(n_samples=200, output_file=None, seed=7)
    third = generate_synthetic_data(n_samples=200, output_file=None, seed=42)

    assert first.equals(third)


def test_different_seeds_give_different_data() -> None:
    # A generator that ignored its seed would pass the reproducibility tests.
    first = generate_synthetic_data(n_samples=200, output_file=None, seed=42)
    second = generate_synthetic_data(n_samples=200, output_file=None, seed=7)

    assert not first["Feature_1"].equals(second["Feature_1"])


def test_global_numpy_rng_does_not_change_the_output() -> None:
    before = generate_synthetic_data(n_samples=200, output_file=None, seed=42)
    np.random.seed(999)
    np.random.rand(10_000)
    after = generate_synthetic_data(n_samples=200, output_file=None, seed=42)

    assert before.equals(after)


def test_global_numpy_rng_state_is_left_untouched() -> None:
    np.random.seed(999)
    state_before = np.random.get_state()
    config = {
        "feature_generators": {
            "categorical_features": {"enable": True, "labels": ["A", "B"]}
        }
    }

    generate_synthetic_data(n_samples=64, output_file=None, seed=42, config_dict=config)
    state_after = np.random.get_state()

    assert state_after[0] == state_before[0]
    assert np.array_equal(state_after[1], state_before[1])
    assert state_after[2:] == state_before[2:]


def test_config_dict_is_not_mutated() -> None:
    config = {
        "feature_generators": {
            "categorical_features": {
                "enable": True,
                "labels": ["Class_0", "Class_1", "Class_2", "Class_3"],
            }
        },
        "ground_truths": {
            "class_clustering": {
                "enforce_perfect_separation": True,
                "target_label": "Cohort_Class",
            }
        },
    }
    snapshot = copy.deepcopy(config)

    generate_synthetic_data(n_samples=40, output_file=None, seed=5, config_dict=config)
    assert config == snapshot

    frozen = MappingProxyType(config)
    data = generate_synthetic_data(n_samples=40, output_file=None, seed=5, config_dict=frozen)
    assert len(data) == 40


def test_labels_only_warns_and_returns_the_reserved_label_column(caplog) -> None:
    config = {
        "feature_generators": {
            "categorical_features": {
                "enable": True,
                "labels_only": True,
                "labels": ["Control", "Treatment"],
            }
        }
    }

    with caplog.at_level(logging.WARNING):
        data = generate_synthetic_data(
            n_samples=24,
            output_file=None,
            seed=3,
            config_dict=config,
        )

    assert "labels_only" in caplog.text
    assert list(data.columns) == ["Cohort_Class"]
    assert list(data.index) == list(range(1000, 1024))
    assert len(data) == 24
    assert set(data["Cohort_Class"]).issubset({"Control", "Treatment"})
    assert isinstance(data, pd.DataFrame)


def test_perfect_separation_bins_feature_1_into_ordered_quantiles() -> None:
    labels = ["Class_0", "Class_1", "Class_2", "Class_3"]
    config = {
        "feature_generators": {
            "categorical_features": {"enable": True, "labels": labels}
        },
        "ground_truths": {
            "class_clustering": {
                "enforce_perfect_separation": True,
                "target_label": "Cohort_Class",
            }
        },
    }

    data = generate_synthetic_data(n_samples=200, output_file=None, seed=42, config_dict=config)

    assert list(data.columns) == [*(f"Feature_{i}" for i in range(1, 7)), "Cohort_Class"]
    assert isinstance(data["Cohort_Class"].dtype, pd.CategoricalDtype)
    assert list(data["Cohort_Class"].cat.categories) == labels
    assert data["Cohort_Class"].value_counts().to_dict() == dict.fromkeys(labels, 50)
    for left, right in itertools.pairwise(labels):
        assert (
            data.loc[data["Cohort_Class"] == left, "Feature_1"].max()
            <= data.loc[data["Cohort_Class"] == right, "Feature_1"].min()
        )


def test_perfect_separation_assigns_the_first_label_to_a_single_row() -> None:
    labels = ["Control", "Treatment"]
    config = {
        "feature_generators": {
            "categorical_features": {"enable": True, "labels": labels}
        },
        "ground_truths": {
            "class_clustering": {
                "enforce_perfect_separation": True,
                "target_label": "Group",
            }
        },
    }

    data = generate_synthetic_data(n_samples=1, output_file=None, seed=42, config_dict=config)

    assert data.shape == (1, 7)
    assert (data.iloc[:, :6] == 0.0).all().all()
    expected = pd.Series(
        pd.Categorical(["Control"], categories=labels, ordered=True),
        index=[1000],
        name="Group",
    )
    pd.testing.assert_series_equal(data["Group"], expected)


def test_random_categorical_labels_use_an_independent_stream_from_features() -> None:
    plain = generate_synthetic_data(n_samples=80, output_file=None, seed=11)
    config = {
        "feature_generators": {
            "categorical_features": {
                "enable": True,
                "labels": ["Class_0", "Class_1", "Class_2", "Class_3"],
            }
        }
    }

    labelled = generate_synthetic_data(
        n_samples=80, output_file=None, seed=11, config_dict=config
    )

    pd.testing.assert_frame_equal(labelled.iloc[:, :6], plain)
    assert set(labelled["Cohort_Class"]).issubset(
        {"Class_0", "Class_1", "Class_2", "Class_3"}
    )


def test_output_file_writes_csv_matching_the_returned_frame(tmp_path) -> None:
    out = tmp_path / "direct.csv"

    returned = generate_synthetic_data(n_samples=16, output_file=str(out), seed=9)

    assert out.is_file()
    pd.testing.assert_frame_equal(pd.read_csv(out), returned.reset_index(drop=True))

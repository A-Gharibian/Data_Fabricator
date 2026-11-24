import numpy as np
import pandas as pd

from data_fabricator.fabricated_generator import generate_synthetic_data


def test_default_data_is_deterministic_and_scaled() -> None:
    first = generate_synthetic_data(n_samples=32, output_file=None, seed=7)
    second = generate_synthetic_data(n_samples=32, output_file=None, seed=7)

    assert list(first.columns) == [f"Feature_{number}" for number in range(1, 7)]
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


def test_labels_only_returns_the_reserved_label_column() -> None:
    config = {
        "feature_generators": {
            "categorical_features": {
                "enable": True,
                "labels_only": True,
                "labels": ["Control", "Treatment"],
            }
        }
    }

    data = generate_synthetic_data(
        n_samples=24,
        output_file=None,
        seed=3,
        config_dict=config,
    )

    assert list(data.columns) == ["Cohort_Class"]
    assert len(data) == 24
    assert set(data["Cohort_Class"]).issubset({"Control", "Treatment"})
    assert isinstance(data, pd.DataFrame)

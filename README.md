# Fabricated Data Generator

A small, offline Python library for creating reproducible synthetic tabular data. It produces six scaled numeric features and can optionally add a categorical cohort label.

## Install

Requires Python 3.12 or newer.

```bash
python -m pip install .
```

To use Faker-generated company names for cohort labels, install the optional extra:

```bash
python -m pip install ".[faker]"
```

## Quick start

```python
from fabricated_generator import generate_synthetic_data

data = generate_synthetic_data(
    n_samples=1_000,
    output_file="synthetic_features.csv",
    seed=42,
)

print(data.head())
```

The function returns a `pandas.DataFrame`. Passing `output_file=None` keeps the result in memory only.

## Categorical labels

Pass a configuration dictionary to enable a `Cohort_Class` column:

```python
config = {
    "feature_generators": {
        "categorical_features": {
            "enable": True,
            "labels": ["Control", "Treatment"],
        }
    }
}

data = generate_synthetic_data(
    n_samples=500,
    output_file=None,
    seed=42,
    config_dict=config,
)
```

With Faker installed, ordinary categorical mode maps the base labels to synthetic company names; without it, the configured labels are emitted directly. Set `ground_truths.class_clustering.enforce_perfect_separation` to `True` to derive labels from `Feature_1` percentile bins. In that mode, `use_faker: true` maps the bins to synthetic company names. Set `labels_only` to `True` to emit only `Cohort_Class`; this mode is useful for exercising label-only workflows rather than generating feature geometry.

## Development

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

## Output

Numeric features are scaled to the `[0, 1]` range. The default CSV output is `synthetic_features_scaled.csv`; generated datasets are ignored by version control.

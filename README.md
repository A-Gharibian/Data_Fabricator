# Fabricated Data Generator

A small, offline command-line tool for creating reproducible synthetic tabular data. It writes
scaled numeric features as a CSV and can optionally add a categorical cohort label.

## Install for Python

Requires Python 3.12 or newer.

```bash
python -m pip install .
```

## Quick start

```bash
data-fabricator --n-samples 1000 --seed 42 --output synthetic_features.csv
```

`python -m data_fabricator` runs the same command. `data-fabricator --help` lists the options.

## Categorical labels

Pass a JSON configuration file with `--config` to enable a `Cohort_Class` column:

```json
{
  "feature_generators": {
    "categorical_features": {
      "enable": true,
      "labels": ["Control", "Treatment"]
    }
  }
}
```

```bash
data-fabricator --n-samples 500 --seed 42 --config labels.json --output cohorts.csv
```

Categorical mode creates the configured labels directly. Set `ground_truths.class_clustering.enforce_perfect_separation`
to `true` to derive labels from `Feature_1` percentiles. A single row receives the first configured label in this mode.
Set `labels_only` to `true` to emit only `Cohort_Class`.

## Development

```bash
python -m pip install -e ".[dev]"
python -m pytest
```


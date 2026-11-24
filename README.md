# Fabricated Data Generator

A small, offline command-line tool for creating reproducible synthetic tabular data. It writes six scaled numeric features as a CSV and can optionally add a categorical cohort label.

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

With Faker installed, ordinary categorical mode maps the base labels to synthetic company names; without it, the configured labels are emitted directly. Set `ground_truths.class_clustering.enforce_perfect_separation` to `true` to derive labels from `Feature_1` percentile bins. In that mode, `use_faker: true` maps the bins to synthetic company names. Set `labels_only` to `true` to emit only `Cohort_Class`; this mode is useful for exercising label-only workflows rather than generating feature geometry.

## Development

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

The generator module, `src/data_fabricator/fabricated_generator.py`, is the same file as CLMSynth's fabricator, byte for byte. The command is this package's interface: the module's own `output_file` argument writes without the checks under Output.

## Output

Numeric features are scaled to the `[0, 1]` range. The default CSV output is `synthetic_features_scaled.csv`; generated datasets are ignored by version control.

`--output` must be a local file path. A URL or a protocol such as `s3://` is refused, and so are a symbolic link, an existing file that cannot be written and, on Windows, a `:` after the drive; the refusal is logged as an error, nothing is written, and the command exits with status 1. The CSV is written whole beside the target and then swapped in, so a second name of the old file keeps its content. See [SECURITY.md](SECURITY.md).

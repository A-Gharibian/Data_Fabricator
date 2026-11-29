# SPDX-License-Identifier: MIT
"""`data-fabricator` / `python -m data_fabricator`: generates the dataset and writes it
as a CSV."""

import argparse
import json
import logging
import sys
from collections.abc import Sequence
from typing import Any

from ._utils.write_files import local_path, write_csv
from .fabricated_generator import generate_synthetic_data

log = logging.getLogger(__name__)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="data-fabricator",
        description="Writes a reproducible synthetic dataset as a CSV: six numeric "
                    "features scaled to [0, 1], and optionally a Cohort_Class column.")
    parser.add_argument("--n-samples", type=int, default=2048,
                        help="rows to generate, 1 or more (default: 2048)")
    parser.add_argument("--seed", type=int, default=42,
                        help="random seed, 0 or more (default: 42)")
    parser.add_argument("--config", metavar="FILE",
                        help="JSON file with the generator configuration")
    parser.add_argument("--output", metavar="FILE", default="synthetic_features_scaled.csv",
                        help="local CSV file to write (default: synthetic_features_scaled.csv)")
    return parser


def _read_config(parser: argparse.ArgumentParser, path: str) -> dict[str, Any]:
    try:
        with open(path, encoding="utf-8") as file:
            config = json.load(file)
    except (OSError, ValueError) as e:
        parser.error(f"--config {path!r}: {e}")
    if not isinstance(config, dict):
        parser.error(f"--config {path!r}: expected a JSON object, not "
                     f"{type(config).__name__}")
    for section, subsection in (("feature_generators", "categorical_features"),
                                ("ground_truths", "class_clustering")):
        settings = config.get(section, {})
        if not isinstance(settings, dict):
            parser.error(f"--config {path!r}: {section} must be a JSON object")
        if not isinstance(settings.get(subsection, {}), dict):
            parser.error(f"--config {path!r}: {section}.{subsection} must be a JSON object")
    return config


def main(argv: Sequence[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    if args.n_samples < 1:
        parser.error("--n-samples must be 1 or more")
    if args.seed < 0:
        parser.error("--seed must be 0 or more")
    config = _read_config(parser, args.config) if args.config else None

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    data = generate_synthetic_data(n_samples=args.n_samples, output_file=None,
                                   seed=args.seed, config_dict=config)
    try:
        write_csv(data, local_path(args.output))
    except (OSError, ValueError) as e:
        log.error(f"Nothing written: {e}")
        return 1
    log.info(f"Saved {len(data)} rows to {args.output!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

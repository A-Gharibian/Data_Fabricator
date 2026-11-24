# Data Fabricator Roadmap

Planned work. Changes reach CLMSynth by copying `src/data_fabricator/fabricated_generator.py`,
which stays byte for byte the same as CLMSynth's.

## Planned

### Added

- **`fabricated_generator` overhaul.** The module is legacy code from another
  pipeline. Emit several ground-truth columns, as clustering benchmarks do.
  CLMSynth's `build_context` already collects every `GroundTruth_*` column. Derive
  them from different rules over one feature space.

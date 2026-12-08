# Blue Whale citation validation

Documented citation correction and its limitations.

Source: docs/citation-validation-evidence.md.

## Correction

- Introduced a shared conservative sentence parser.
- Required citations at the end of each sentence unit.
- Preserved citation-list consistency and source-range checks.
- Updated the offline extractive generator to cite each unit.

## Limitations

Citation validation checks citation placement and retrieved
source references. It does not establish semantic entailment.

The conservative parser may reject ambiguous formatting,
abbreviations or domain names.

No live model requests were made.

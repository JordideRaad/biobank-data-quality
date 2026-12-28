# Data quality report: synthetic biobank

Generated on 2026-12-28.

Synthetic data, generated for a portfolio project. Source: data/processed/sample_cleaned.csv (7,895 samples).

## Species trust
How far each sample's species label can be trusted.

| Category | Meaning | Samples | Share |
|---|---|---:|---:|
| verified | species confirmed by the linked animal | 7,166 | 90.8% |
| unverifiable | species recorded, but no linked animal to confirm it | 232 | 2.9% |
| inferred | species missing, taken from the linked animal | 405 | 5.1% |
| conflict | species differs from the linked animal's species | 81 | 1.0% |
| missing | no species, and no linked animal to take it from | 11 | 0.1% |

## Sampling date
Completeness: 93.5% of samples have a sampling date.

| Category | Meaning | Samples | Share |
|---|---|---:|---:|
| plausible | date recorded, after the animal's birth and before storage | 7,095 | 89.9% |
| plausible_unchecked | date recorded and before storage, but no linked animal to check the birth date | 227 | 2.9% |
| implausible | date before the animal's birth, or after storage | 61 | 0.8% |
| missing | no sampling date recorded | 512 | 6.5% |

## MTA coverage
Whether each sample has an MTA recorded for its own institute.

| Category | Meaning | Samples | Share |
|---|---|---:|---:|
| consistent | MTA recorded, and it belongs to the sample's institute | 6,555 | 83.0% |
| unchecked | MTA recorded, but the institute could not be compared (sample's institute unknown after cleaning) | 12 | 0.2% |
| institute_mismatch | MTA recorded, but it belongs to a different institute | 80 | 1.0% |
| no_mta | no MTA recorded | 1,248 | 15.8% |

## Assumptions and limits
- storage_date is used as the arrival date (MTAs are created at shipping).
- MTA signing dates are checked in SQL (v_mta_coverage), not in this report.
- "Plausible" and "verified" mean "no problem found": samples without a linked animal cannot be checked against a birth date or the animal's species, and are reported separately.
- "Inferred" species are taken from the animal record, and are only as reliable as that record.

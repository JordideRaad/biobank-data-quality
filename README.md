# Synthetic Biobank: data model, generator and validation

A reproducible Python data generator and PostgreSQL database for a synthetic biobank dataset focused on zoos and nature conservation. The design is informed by practical experience in zoo and conservation biobanking and reflects the needs of wildlife sample management and conservation research.

Biobanking requirements differ between conservation, medical and pharmaceutical contexts. This project is not intended to implement medical or pharmaceutical biobanking standards, although its data model could be adapted to other contexts depending on their specific requirements.

The project models a relational biobank database containing animals, species, samples, storage locations, institutions and Material Transfer Agreements (MTAs). It generates a clean dataset, introduces deliberate data quality errors into a separate raw dataset, and records each injected error in an error log. Both datasets are loaded into PostgreSQL, where constraints guarantee the clean data and validation queries detect the problems in the raw data.

**All data is synthetic.** The project uses invented institution names and synthetic identifiers. Its structure and error patterns are inspired by general biobank practices; no real records or identifiers are used.

## Requirements

- Python 3.13
- The Python standard library for the generator; no external packages are needed to create the data.
- [pandas](https://pandas.pydata.org/) for the cleaning scripts: `pip install pandas`
- PostgreSQL (tested with version 18) with `psql` on your `PATH`, to build the database and run the validation queries.

## Quick start

### 1. Clone the repository

```bash
git clone https://github.com/JordideRaad/biobank-data-quality.git
cd biobank-data-quality
```

### 2. Run the generator

```bash
python generator/generate_data.py
```

On macOS or Linux, you may need to use `python3` instead of `python`.

The generator uses the Python standard library and does not require installing additional packages.

### 3. Inspect the generated files

After a successful run, the output is organised into three locations:

```text
data/
├── clean/
│   ├── species.csv
│   ├── institute.csv
│   ├── tissue_type.csv
│   ├── box.csv
│   ├── animal.csv
│   ├── mta.csv
│   └── sample.csv
├── raw/
│   ├── species.csv
│   ├── institute.csv
│   ├── tissue_type.csv
│   ├── box.csv
│   ├── animal.csv
│   ├── mta.csv
│   └── sample.csv
└── logs/
    └── error_log.csv
```

## What the generator produces

### 1. Clean dataset

`data/clean/` contains the reference dataset, generated to satisfy the project's intended integrity rules.

The dataset consists of seven related tables:

| Table | Purpose |
|---|---|
| `species` | Species taxonomy and CITES appendix |
| `institute` | Canonical institution names and country information |
| `tissue_type` | Controlled sample types, measurement units and preservation methods |
| `box` | Physical storage locations and box capacities |
| `animal` | Individual animals, species, birth dates and ZIMS identifiers |
| `mta` | Donation and general Material Transfer Agreements |
| `sample` | Individual tubes, sample metadata and storage locations |

The `sample` table is the central entity. Each sample has a tube barcode and references relevant metadata, including species, tissue type, storage box, institution and, where applicable, animal and MTA.

An individual animal may be unknown, so `animal_id` can be empty. The species of a sample must still be known under the project's data model.

### 2. Raw dataset

`data/raw/` contains a deliberately corrupted version of the dataset, simulating problems that can occur in real-world data exports and manual data entry.

The raw dataset starts from copies of the generated records. Errors are injected after clean generation, so they do not alter the clean dataset.

The deliberate errors include:

- Inconsistent tissue-type labels.
- Amounts containing mixed units or inconsistent decimal notation.
- Missing sampling dates and species identifiers.
- Invalid storage-box references.
- Duplicate storage positions.
- Inconsistent institution names.
- Sampling dates after storage or before an animal's birth.
- Species mismatches between a sample and its animal.
- MTAs belonging to the wrong institution.
- Malformed tube barcodes and ZIMS identifiers.
- Duplicate tube barcodes.

The error catalogue and the associated integrity rules are documented in [`docs/design_decisions.md`](docs/design_decisions.md).

### 3. Error log

`data/logs/error_log.csv` records each deliberately injected error.

Each row contains:

| Column | Description |
|---|---|
| `table` | Table containing the affected record |
| `record_id` | Identifier of the affected record |
| `column` | Column in which the error was introduced |
| `error_type` | Category of injected error |
| `original` | Original value before corruption |
| `corrupted` | Value after corruption |

The error log provides a traceable record of the injected errors. It can be used as ground truth when testing whether validation queries correctly detect known problems.

## Build the database

Run from the repository root:

```bash
# 1. Clean model: schema with constraints, then the clean data
psql -U postgres -f sql/01_create_schema.sql
psql -U postgres -f sql/03_load_clean.sql

# 2. Staging: raw export and error log, all columns as text
psql -U postgres -f sql/04_create_staging.sql
psql -U postgres -f sql/05_load_raw.sql

# 3. Validation checks on the staging data
psql -U postgres -P pager=off -f sql/06_validation_checks.sql   # exploratory queries
psql -U postgres -P pager=off -f sql/07_validation_views.sql    # views and comparison with the log

# 4. Compliance views on the clean data
psql -U postgres -P pager=off -f sql/08_compliance_views.sql
```

`01` and `04` drop and recreate their schema, which also removes the views built on it. After rerunning `01` + `03`, rerun `08`; after rerunning `04` + `05`, rerun `07`.

Each load script ends with a row count per table. Expected: 20 species, 10 institutes, 4 tissue types, 4,000 animals, 125 boxes, 181 MTAs and 7,895 samples, in both schemas, plus 3,644 rows in `staging.error_log`.

The clean data loads into the constrained schema without a single error: the generator produces valid data by construction, and the constraints confirm it.

`sql/02_test_data.sql` is a small, stand-alone test of the constraints with a few invented rows. It is not part of the build; do not run it on the same schema as `03`.

Credentials are not part of this repository. Use your own PostgreSQL user, or a local `pgpass.conf` / `.pgpass` file.

On Windows, set `PGCLIENTENCODING=UTF8` (for example in `~/.bashrc` when using Git Bash), so that `psql` can display non-ASCII characters such as the Greek letter `μ`.

## Two schemas: clean and staging

| Schema | Contains | Rules |
|---|---|---|
| `biobank` | the clean data | real data types, primary and foreign keys, `NOT NULL`, `UNIQUE`, `CHECK` |
| `staging` | the raw export as delivered, plus the error log | every column `TEXT`, no constraints, so every row loads |

Constraints guarantee the clean data; validation queries explain what is wrong with the raw data. Of the 14 injected error codes, 10 would be refused by a constraint of the clean schema, 3 pass every constraint, and one (`zims_format`) is partly refused: repeated placeholders break `UNIQUE`, format variants do not. The errors that pass can only be found with a query. See [`docs/design_decisions.md`](docs/design_decisions.md), section 4.2.

## Validation

`sql/06_validation_checks.sql` holds one query per error type, run against `staging`. `sql/07_validation_views.sql` turns each check into a view, `staging.chk_<error_type>`, that returns one row per flagged record, and compares the results with the error log, which records every injected error with its original value.

The comparison is made at two levels:

- **Counts per error type:** all 14 checks find exactly as many errors as were injected.
- **Per record:** findings are matched to log entries by error type and key. Raw keys are first translated to clean keys, because a corrupted barcode (`tube4763`) no longer matches its clean key (`TUBE4763`). The 39 remaining differences are all explained by the pair errors (duplicate barcodes and double-occupied positions), where the data shows both tubes and the log names one, including one tube whose second error merged with its partner's under the shared barcode. No difference is unexplained. See section 4.5 of the design document.

The comparison already paid off: the barcode format check found 26 errors where the log listed 39. The difference turned out to be a bug in the generator (corruptions that changed nothing were still logged), which is now fixed and guarded against. See section 4.3 of the design document.

## Compliance

`sql/08_compliance_views.sql` derives compliance information from the **clean** data. Compliance is evaluated only on validated data: in the raw data, an institute ID with a trailing space would not match any institute, and a UK shipment would silently be missed.

| View | Question | Result (seed 422) |
|---|---|---|
| `biobank.v_sample_origin` | Does the sample have non-EU origin? (UK institute, arrival on or after 2021-01-01) | 502 samples |
| `biobank.v_cites_listing` | Is the species listed in a CITES appendix? | 7,434 of 7,895 samples |
| `biobank.v_mta_coverage` | Is the sample covered by a valid MTA? | 1,248 samples without an MTA; no general MTA applied retroactively |
| `biobank.v_animals_multi_institute` | Which animals were sampled at more than one institute? (an analysis, not a check) | 52 animals |

Each view states its assumptions in the script. Two to keep in mind: the origin rule assumes every other country in the data is an EU member state, and a CITES listing does not by itself mean that a permit is required.

## Data cleaning

The SQL checks *detect* errors in the raw data. The scripts in `cleaning/` *fix* them where that can be done safely, using pandas. Every cleaned column comes with a label that records how each value was handled, and every value that is not fixed gets a review reason, so every change stays traceable. Values that cannot be resolved automatically are flagged for review instead of being guessed.

Run the whole pipeline from the repository root:

```bash
python cleaning/run_cleaning.py
```

It runs every cleaning step, then the relationship checks, and writes four files to `data/processed/`:

| File | Content |
|---|---|
| `sample_cleaned.csv`, `animal_cleaned.csv` | The full table: original, clean, fix-label, review-reason and check-flag columns, so every value can be traced back |
| `sample_review.csv`, `animal_review.csv` | Only the rows a human must look at: a value that could not be fixed (`fix_review`) or a relationship that does not hold (`quarantine`) |

Each step can also be run on its own (for example `python cleaning/clean_amount.py`) to see its detailed summary.

| Script | What it fixes | Result (seed 422) |
|---|---|---|
| `explore_raw.py` | Nothing: a first look at the raw sample table (size, missing values, tissue values) | |
| `clean_tissue.py` | Free-text tissue types: case and spacing, plus a mapping table for synonyms (`whole blood`, `EDTA Blood` → `blood`), checked against the controlled vocabulary in `tissue_type.csv` | 998 reformatted, 199 synonyms mapped, 0 flagged |
| `clean_amount.py` | Amounts with units and decimal commas (`1,7 g`, `1400µl`): converted to the controlled unit of the tissue type (ml or mg). Flagged for review: unknown tissue, unreadable amount, unknown unit, or a unit from the wrong family (a mass on a blood sample) | 543 converted, 255 unit removed, 0 flagged |
| `clean_institute.py` | Institute ID variants: case and trailing spaces, full institute names (looked up in the institute table); truncated IDs are flagged | 237 reformatted, 35 names resolved, 51 flagged |
| `clean_barcode.py` | Tube barcode formats (case, spaces); unreadable barcodes and duplicates (after normalising) are flagged | 24 reformatted, 14 flagged (12 duplicates, 2 unreadable) |
| `clean_zims.py` | ZIMS ID formats in the animal table; placeholders (`0`, `NO ZIMS`, `UNKNOWN`) and unreadable IDs are flagged | 57 reformatted, 49 flagged (28 placeholders, 21 unreadable) |
| `clean_species.py` | Missing species in the sample table, recovered from the linked animal record. These are inferred, not verified: once copied, sample and animal share one source, so no later check can confirm them | 405 recovered, 11 flagged (no animal linked) |
| `check_relations.py` | Relationship checks that cleaning cannot fix (see below) | 282 samples in quarantine |
| `run_cleaning.py` | Runs all steps above and writes the output files | 356 sample rows and 49 animal rows to review |
| `compare_truth.py` | Compares the cleaned values with the ground truth (run after `run_cleaning.py`) | 0 wrong values without a flag |
| `quality_report.py` | Writes the data quality report to `reports/quality_report.md` (run after `run_cleaning.py`) | 3 KPIs, see below |

The relationship checks run after cleaning, because the MTA check compares against the cleaned institute ID. Each check adds a True/False column where True means "problem":

| Check | Rows flagged | Decision |
|---|---|---|
| `box_not_found` | 12 | box does not exist in the box table |
| `position_double_occupied` | 52 (26 positions) | every tube involved is flagged: only a physical check shows which one is misplaced |
| `sampled_after_storage` | 31 | sampled and stored on the same day is accepted: unusual, but possible |
| `sampled_before_birth` | 30 | sampling on the birth day is accepted: stillborn and neonatal deaths are sampled on the day itself |
| `species_mismatch` | 81 | named neutrally: it is not known whether the sample or the animal record is wrong |
| `mta_institute_mismatch` | 80 | compared on the cleaned institute ID; on the raw ID, formatting alone would give 283 |

A missing sampling date (512 samples) is reported for completeness, but is not a quarantine reason: the sample is still usable for questions that do not need a date. A check returns False when it cannot run (for example, no animal linked), so False means "no problem found", not "verified".

Design choices:

- **Fix what is unambiguous, flag the rest.** A truncated ID such as `RCF` happens to match one institute today, but a prefix rule could silently pick the wrong one tomorrow. Such values go to review. The same holds for three-digit barcodes (`TUBE619` could be `TUBE0619` or `TUBE6191`).
- **A later step must not hide that an earlier step failed.** An amount without a unit is only meaningful if the tissue, and therefore the controlled unit, is known. If the tissue goes to review, the amount does too.
- **Dependencies live inside the functions.** `clean_amount` cleans the tissue type itself, so the pipeline cannot run the steps in the wrong order.
- **Not every missing value is an error.** Missing animal IDs (unknown individuals) and missing MTAs (a compliance gap) are correct data and are left untouched.
- **The generator's ground truth is never overwritten.** `data/clean/` holds the data before errors were injected; the pipeline writes to `data/processed/`, so the two can be compared.
- **Quarantine only what is impossible, not what is improbable.** Rules are based on what can physically happen, not on what is common in practice.
- **A check needs two independent sources.** Comparisons with missing values are excluded explicitly, because `NaN != x` is True in pandas and would raise false alarms (729 instead of 81 for species).
- **Assumption:** a comma in an amount is read as a decimal separator (European notation).

### Test against the ground truth

`python cleaning/compare_truth.py` compares every cleaned value with the true value from the generator (`data/clean/`). Each value is `correct`, `wrong`, `no_clean_value` (deliberately left for review) or `not_compared` (its barcode went to review, so it has no match).

| Column | Correct | No clean value | Wrong |
|---|---:|---:|---:|
| tissue type | 7,881 | 0 | 0 |
| amount | 7,881 | 0 | 0 |
| institute | 7,830 | 51 | 0 |
| species | 7,789 | 11 | 81 |

The 81 wrong species are well-formed but wrong IDs, which the species step cannot recognise; all 81 are flagged by the relationship check. **Wrong values that are neither in quarantine nor in review: 0.** See section 5.8 of the design document.

## Data quality report

`python cleaning/quality_report.py` writes [`reports/quality_report.md`](reports/quality_report.md): a report for a biobank team, not for a programmer. Each KPI is a breakdown of all samples into categories, each with its meaning, count and share, rather than a single percentage. A single percentage hides the difference between "checked and fine" and "could not be checked".

| KPI | Question | Main result (seed 422) |
|---|---|---|
| Species trust | How far can each sample's species label be trusted? | 90.8% verified by the linked animal; 5.1% inferred from it; 2.9% unverifiable (no animal linked); 1.0% in conflict; 0.1% missing |
| Sampling date | Is there a sampling date, and is it plausible? | 93.5% complete; 0.8% implausible (before birth or after storage); 2.9% plausible but not checkable against a birth date |
| MTA coverage | Is an MTA recorded for the sample's own institute? | 83.0% consistent; 15.8% no MTA recorded; 1.0% MTA of another institute; 0.2% not checkable |

Every KPI uses all samples as its denominator, so the KPIs can be compared; samples that could not be checked get their own category instead of being excluded. The report ends with its assumptions and limits: `storage_date` stands in for the arrival date, MTA signing dates are checked in SQL rather than here, and "no MTA recorded" is a finding about the data, not proof that no MTA exists.

Next steps: a Power BI dashboard on the same definitions, and loading the cleaned data into a schema with the same constraints as `biobank` as a test of the cleaning.

## Dataset scale and reproducibility

The generator uses a fixed random seed to support reproducibility.

| Setting | Value |
|---|---:|
| Random seed | `422` |
| Species | 20 |
| Institutions | 10 |
| Tissue types | 4 |
| Animals | 4,000 |
| Shipments | 250 |
| Storage boxes | 125 |
| Samples | 7,895 |
| General MTAs | 2 institutions |

The generator models shipments as batches of 5–60 tubes, with shipment arrival dates between 2010 and 2025. Animal birth dates range from 2005 to mid-2021.

The committed CSV files serve as the reference output, generated with Python 3.13. After rerunning the generator, use `git status` to check whether tracked output files have changed. If the output differs from the committed reference, Git will show the affected files.

Identical output is intended for the same code, settings, Python environment and random seed; reproducibility across different Python versions is not guaranteed.

## Data quality and integrity principles

The project distinguishes three concepts:

**Data integrity rules** define what must be valid under the project's data model, such as unique tube barcodes, valid storage positions and sampling dates that fall within the intended biological timeline.

**Data quality errors** are deliberate corruptions introduced to test whether validation queries can detect them.

**Compliance gaps** are conditions that may be legitimate in the underlying data but require follow-up. For example, a shipment without an MTA is recorded as a compliance gap rather than automatically classified as a data-entry error.

This distinction is important when interpreting validation results and designing data quality or compliance KPIs.

## Limitations

The generator deliberately simplifies several aspects of real-world biobanking:

- **Species and CITES status:** CITES status is represented at the species level, rather than at the population or subspecies level.
- **Shipment management:** Shipments, and the host institute of each animal, exist only within the generator’s logic and are not stored as tables.
- **MTAs:** Loan MTAs are supported conceptually by the model but are not generated in the current dataset.
- **Sample storage:** Backup tubes and the splitting of sample amounts across multiple containers are not modelled.
- **Error rates:** Injected error frequencies are illustrative design choices, not estimates measured from real biobank records.
- **Compliance rules:** The compliance views are screening rules, not legal assessments. Non-EU origin is derived only for the United Kingdom; a CITES listing is reported without deciding whether a permit applies.
- **Standards and compliance:** The model is designed for portfolio and data-quality practice. It does not claim to implement every operational, regulatory or technical requirement of a real biobank.

Consequently, the clean dataset is valid according to the project's intended rules, not a guarantee of compliance with every real-world biobanking standard.

## Working with the CSV files

All generated CSV files use UTF-8 encoding.

When opening files in Excel, use **Data → From Text/CSV** and select UTF-8 if prompted. This helps preserve special characters in the data, including the micro symbols `µ` and `μ`.

Avoid editing generated CSV files manually. If the data needs to change, update the generator or its settings and regenerate the files. This keeps the script, datasets and error log consistent.

## Project structure

```text
biobank-data-quality/
├── generator/   Python data generator
├── data/        Generated datasets (raw/, clean/), error log (logs/) and cleaning output (processed/)
├── sql/         Schema, constraint test, data loading (clean and staging), validation and compliance views
├── cleaning/    Python (pandas) scripts that clean the raw data
├── docs/        Data model and design decisions
├── reports/     Generated data quality report
└── README.md    Project overview and instructions
```

## Status

| Part | Status |
|---|---|
| Data model, generator, clean and raw datasets, error log | done |
| PostgreSQL schema with constraints; clean data loaded | done |
| Validation views for 14 error types, compared with the error log | done |
| Compliance views | done |
| Data cleaning in Python (pandas): format errors in tissue types, amounts, institute IDs, barcodes and ZIMS IDs; pipeline with review lists | done |
| Relationship checks and quarantine in the pandas pipeline | done |
| Comparison of cleaned values with the ground truth | done |
| Data quality report (three KPIs, with assumptions and limits) | done |
| Cleaned dataset loaded into a constrained schema | optional |
| Power BI dashboard: collection and data integrity | next |

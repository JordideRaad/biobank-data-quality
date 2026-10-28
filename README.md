# Synthetic Biobank Data Generator

A reproducible Python data generator for a synthetic biobank dataset focused on zoos and nature conservation. The design is informed by practical experience in zoo and conservation biobanking and reflects the needs of wildlife sample management and conservation research.

Biobanking requirements differ between conservation, medical and pharmaceutical contexts. This project is not intended to implement medical or pharmaceutical biobanking standards, although its data model could be adapted to other contexts depending on their specific requirements.

The project models a relational biobank database containing animals, species, samples, storage locations, institutions and Material Transfer Agreements (MTAs). It generates a clean dataset, introduces deliberate data quality errors into a separate raw dataset, and records each injected error in an error log.

**All data is synthetic.** The project uses invented institution names and synthetic identifiers. Its structure and error patterns are inspired by general biobank practices; no real records or identifiers are used.

## Requirements

- Python 3.13
- The Python standard library; no external Python packages are required to run the generator.

## Quick start

### 1. Clone the repository

```bash
git clone https://github.com/JordideRaad/Biobank-portfolio.git
cd biobank-portfolio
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
- **Standards and compliance:** The model is designed for portfolio and data-quality practice. It does not claim to implement every operational, regulatory or technical requirement of a real biobank.

Consequently, the clean dataset is valid according to the project's intended rules, not a guarantee of compliance with every real-world biobanking standard.

## Working with the CSV files

All generated CSV files use UTF-8 encoding.

When opening files in Excel, use **Data → From Text/CSV** and select UTF-8 if prompted. This helps preserve special characters in the data, including the micro symbols `µ` and `μ`.

Avoid editing generated CSV files manually. If the data needs to change, update the generator or its settings and regenerate the files. This keeps the script, datasets and error log consistent.

## Project structure

```text
biobank-portfolio/
├── generator/   Python data generator
├── data/        Generated datasets and error log
├── sql/         PostgreSQL schema and SQL files
├── docs/        Data model and design decisions
└── README.md    Project overview and instructions
```

The next development steps are to build SQL validation queries, compare their results against the error log, and use the validated data to develop data quality analyses and a dashboard.

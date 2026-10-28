# Data model and generator — design decisions

This document explains the design of the synthetic biobank data model and the data generator: which choices were made, why, and where the model deliberately simplifies reality.

All data in this project is synthetic. Structure and error patterns are informed by practical experience in zoo and conservation biobanking; no real records, identifiers or institution names are used.

---

## 1. Tables

| Table | Primary key | Foreign keys → | Purpose |
|---|---|---|---|
| `species` | `species_id` | — | Taxonomy and CITES appendix; controlled list of species |
| `institute` | `institute_id` | — | One canonical name per institution |
| `tissue_type` | `tissue_type` | — | Controlled vocabulary of sample types, with unit and preservation method |
| `box` | `box_barcode_id` | — | Physical storage: freezer, rack, drawer, shelf, capacity |
| `animal` | `animal_id` | `species` | The individual; one animal → many samples |
| `mta` | `mta_id` | `institute` | Material transfer agreements (donation, general or loan) |
| `sample` | `tube_barcode_id` | `box`, `animal`, `species`, `tissue_type`, `institute`, `mta` | The physical tube — the core entity |

Creation order follows the dependencies: the four reference tables first, then `animal` and `mta`, then `sample`. The schema is defined in [`sql/01_create_schema.sql`](../sql/01_create_schema.sql).

---

## 2. Design decisions — data model and clean data

### 2.1 The tube barcode is the identity of a sample
A sample is identified by its tube barcode (primary key: unique, never empty). Without a barcode a sample cannot be traced to its location or metadata.

### 2.2 A sample may exist without a known individual — but never without a species
Samples from unidentified individuals remain scientifically valuable (population genetics, relatedness, species-level questions). Therefore:
- `sample.animal_id` is **nullable** (a foreign key does not check NULL values).
- `sample.species_id` is **NOT NULL**.

*Limitation (accepted):* an empty `animal_id` cannot distinguish "individual unknown" from "forgotten to enter". An explicit `individual_known` flag was considered and deliberately left out for simplicity.

### 2.3 Species is a separate table
Species is its own entity, referenced by both `animal` and `sample`. This gives a controlled vocabulary (no spelling variants) and a single place for taxonomy and CITES status.

### 2.4 Species mismatch between sample and animal is detected, not enforced
Because the species is stored on both `animal` and `sample`, they can contradict each other (update anomaly). Chosen solution: a **validation query** that reports samples whose species differs from their animal's species.
*Alternative noted:* a composite foreign key `(animal_id, species_id)` could enforce this in the database. Not used, to keep the model simple and explainable.
In the generator, a sample's species is taken from its animal, so the clean data never contains a mismatch.

### 2.5 CITES status belongs to the species
The CITES appendix (I, II, III) is a property of the species, not of the sample. NULL = not listed in CITES.
*Limitation:* status is recorded per species. Population- and subspecies-specific listings (e.g. white rhinoceros: Appendix II for the populations of South Africa and Eswatini, Appendix I otherwise; Appendix III listings of some red fox subspecies) are not modelled.

### 2.6 MTA as its own table, with three types
An MTA usually accompanies **one shipment** (a one-time agreement). Larger institutes sometimes sign a **general MTA**, under which all future samples count as donations. A **loan MTA** (the institute keeps full rights) exists but is rare.
- `mta.mta_type`: `'donation'`, `'general'` or `'loan'` (NOT NULL). The model allows loans; the generator only produces donation and general MTAs.
- `date_signed`, `valid_until` (empty = no end date). Donations and general MTAs do not expire in practice; a general MTA may be re-confirmed when a new veterinarian takes over.
- `sample.mta_id` points to either its shipment's MTA or its institute's general MTA.
- A general MTA covers shipments **from its signing date onward**, not retroactively.
- In the generator, a general MTA is signed on or after the arrival of one of that institute's shipments (an existing relationship precedes a general agreement). This is a realism pattern, not an integrity rule.
- No `general_mta` flag on `institute`: it is derivable from the `mta` table, and storing it separately could contradict it.

*Planned compliance check:* a sample is covered when its MTA belongs to the same institute as the sample and, for a general MTA, the shipment arrived on or after the signing date. Basis for the KPI "% samples with valid MTA".

### 2.7 Storage as box + position
- `box` holds the physical location (freezer, rack, drawer, shelf) and capacity — stored once per box instead of once per cell.
- `sample` holds `box_barcode_id` + `grid_position` (e.g. D7). Grid convention: 81 = 9 × 9 (A1–I9), 100 = 10 × 10 (A1–J10).
- `UNIQUE (box_barcode_id, grid_position)` prevents two samples in the same cell.
- `capacity` enables an "occupancy per box" KPI.

### 2.8 Unit and preservation method belong to the tissue type
- A tissue type always has one unit (`unit_of_measurement NOT NULL`); `sample.amount` is numeric only. Raw values such as "0,1g" or "900µl" are converted during cleaning.
- If one tissue can be preserved in different ways, each combination is a separate type (e.g. `blood_edta`, `blood_frozen`). The table is therefore effectively a list of *sample types*.
- Amounts are **estimates** in practice, so clean amounts are rounded to realistic steps: 0.05 ml (50 µl) and 50 mg.

### 2.9 Data types are constraints
Dates are `DATE`, amounts `NUMERIC`, capacity `INTEGER`. Storing these as text would accept impossible values ("2010-13-45", "500 µl", 80.5).

### 2.10 The generator is shipment-driven
Samples do not arrive one by one: a veterinarian sends a batch when their freezer is full, or a directed batch for a breeding programme. The generator therefore creates **shipments** (one institute, one arrival date, 5–60 tubes, one MTA or none) and generates the tubes within each shipment. Consequences:
- `institute_id`, `mta_id` and `storage_date` come from the shipment.
- `sampling_date` lies between the animal's birth date and the shipment's arrival date.
- Problems cluster per shipment, as in reality — a missing MTA affects a whole shipment, not random individual tubes.
- Shipments start in 2010 (animals are born from 2005), so earlier-born animals are available to sample.
- Shipments are **sorted by arrival date** before IDs and storage are assigned, so tube barcodes, donation MTA IDs and box filling follow arrival order, as in a real biobank.

The shipment itself is not stored as a separate table; it exists implicitly through shared institute, arrival date and MTA. Inside the generator, a parallel list (`sample_shipment`) records each tube's shipment, used for shipment-level error injection.

### 2.11 A missing MTA is a compliance gap, not a data error
Shipments frequently arrive without an MTA, which then has to be obtained afterwards. Because the data correctly records that no MTA was received, this belongs in the generated "true" data and is reported as a **compliance KPI**.
- Rate definition: `P_NO_MTA = 0.2` is the share of shipments **not covered by a general MTA** that arrive without one. Measured over all shipments it is therefore somewhat lower (observed: 16.8% of shipments, 15.8% of samples).
- Deliberately injected *data-entry* errors (section 4) are a different category and are reported as **data-quality** issues. The two are kept apart in reporting.

### 2.12 Clean by construction
The generator guarantees valid clean data structurally rather than by checking afterwards: sequential IDs (unique by design), dates built inside their valid range, species taken from the animal, storage slots handed out once each. Violations exist only where they are injected deliberately, at known rates, with a fixed random seed.
**Integrity rules** (e.g. sampling date on or after birth date) are never relaxed in the generator. **Realism patterns** (e.g. an animal is sampled at its own institute) are followed by default but may be broken deliberately at a low rate.

### 2.13 EU origin is derived, not stored
Shipments from outside the EU need extra paperwork. EU membership is a property of the sovereign state, not of the institute — and it changes over time: the United Kingdom left the EU, with EU rules applying until the end of the transition period on 31 December 2020. A stored `eu_member` flag (on `institute` or in a `country` table) would be wrong for every UK shipment before 2021.
Decision:
- `institute_country` records the sovereign state consistently (`United Kingdom`, not England or Scotland).
- "Non-EU origin" is **derived** in one place (a SQL view or validation query): country is `United Kingdom` **and** arrival date on or after 2021-01-01.
- No `country` table for now. Rule of thumb against table creep: add a table only when it answers a question that cannot be answered otherwise **and** the entity has several attributes or is referenced from multiple places.

Related derived compliance rule: CITES documents are needed when the species is listed in any appendix (I, II or III).

### 2.14 Animals have a host institute — in the generator only
An animal lives at one institute; transfers between institutes happen, but rarely. In the generator:
- each animal is assigned a **host institute** (a dictionary `animal_id → institute_id` inside the script);
- a shipment's tubes come from animals hosted by that institute and born on or before the arrival date;
- about **1% of tubes** come from an animal of another institute, simulating transfers (`P_TRANSFER = 0.01`);
- if an institute has no eligible animals of its own, any eligible animal is used (fallback).

The host institute is **not stored in the schema**: the holding institute changes over time, and the institute per sample already records where each sample came from.

---

## 3. Generator — settings and output

Script: `generator/generate_data.py` (Python 3.13, standard library only). One run produces three outputs, all UTF-8:

| Folder | Content |
|---|---|
| `data/clean/` | the "truth": all 7 tables, clean by construction |
| `data/raw/` | the same 7 tables as a messy export; errors are injected into `sample` and `animal`, the other five are unchanged copies |
| `data/logs/error_log.csv` | one row per injected error: `table`, `record_id` (the clean primary key), `column`, `error_type`, `original`, `corrupted` |

The CSVs are committed together with the script; they must never be edited by hand — regenerate instead. Errors are injected into in-memory copies (`[dict(s) for s in samples]`) **after** all clean generation, so changing or adding error types never changes the clean data.

| Setting | Value |
|---|---|
| Random seed | 422 |
| Species | 20 (curated; real Latin names with their CITES appendix) |
| Institutes | 10 (invented; 2 in the United Kingdom) |
| Tissue types | 4 |
| Animals | 4,000 (born 2005 – mid 2021) |
| Shipments | 250 (arrivals 2010–2025; 5–60 tubes each) |
| Storage boxes | 125 (capacity 81 or 100) |
| General MTAs | 2 institutes |
| Amount steps | 0.05 ml; 50 mg |
| `P_NO_MTA` | 0.2 of shipments not covered by a general MTA |
| `P_UNKNOWN_INDIVIDUAL` | 0.03 of samples |
| `P_TRANSFER` | 0.01 of tubes |

Observed clean output: 7,895 samples; 181 MTAs; 42 of 250 shipments (16.8%) and 1,248 of 7,895 samples (15.8%) without an MTA; 243 samples (3.1%) from unknown individuals.

---

## 4. Error injection

### 4.1 Principles
1. **Ground truth.** Every injected error is logged with the clean primary key and the original value, so validation results can be compared with exactly what was injected (detection rate, false positives).
2. **Integrity rules vs data errors vs compliance gaps.** Missing MTAs are a compliance gap in the true data (2.11); the error types below are data-entry errors.
3. **An error must not be undone by a later one.** Error types that touch a column already emptied by an earlier type skip that record; two error types on the same column use `elif`; barcode errors are injected **last** (they change the record ID) and in two passes, with duplicate pairs locked.
4. **Only inject errors that are detectable by design.** E.g. no species mismatch or "sampled before birth" for tubes without an animal.
5. **Paperwork errors are per shipment.** Institute variants and wrong-institute MTAs apply to all tubes of a shipment, as one person typically enters a whole shipment.

### 4.2 Error catalogue (observed counts, seed 422)

| # | Code | Example | Rule broken | Rate (denominator) | Count |
|---|---|---|---|---|---|
| 1 | `tissue_free_text` | `whole blood`, `EDTA Blood`, `MUSCLE` | controlled vocabulary | 15% of samples | 1,197 |
| 2 | `amount_unit_format` | `1200 µl`, `0,35g`, `1.2ml`; both `µ` (micro sign) and `μ` (Greek mu) | numeric amount in tissue unit | 10% of samples | 798 |
| 3 | `missing_sampling_date` | empty | completeness | 6% of samples | 512 |
| 4 | `missing_species_id` | empty | completeness / NOT NULL | 5% of samples | 416 |
| 5 | `barcode_format` | `tube0123`, `TUBE123`, `TUBE 0123` | ID format | 0.5% of samples | 39 |
| 6 | `barcode_duplicate` | another tube's barcode | uniqueness (primary key) | 0.1% of samples | 6 |
| 7 | `zims_format` | `zms00012`, `ZMS12`, `ZMS 00012`, `0`, `NO ZIMS`, `unknown` | ID format (placeholders also break UNIQUE) | 3% of animals | 106 |
| 8 | `institute_variant` | `lanz`, `Tiergarten Lanzig`, `LAN`, `LANZ ` (trailing space) | foreign key → institute | 3% of shipments | 323 tubes |
| 9a | `box_not_found` | `BOX0137` (only 125 boxes) | foreign key → box | 0.2% of samples | 12 |
| 9b | `position_double_occupied` | another tube's box/position | UNIQUE (box, position) | 0.3% of samples | 26 |
| 10a | `sampled_after_storage` | sampling date 1–365 days after storage | sampling ≤ storage | 0.5% of samples with a date | 31 |
| 10b | `sampled_before_birth` | 1–365 days before the animal's birth | sampling ≥ birth | 0.5% of samples with a date and an animal | 30 |
| 11 | `species_mismatch` | a different species than the animal's | consistency (2.4) | 1% of samples with species and animal | 81 |
| 12 | `mta_wrong_institute` | an MTA of another institute | MTA institute = sample institute | 2% of shipments with an MTA | 80 tubes |

### 4.3 Verification of the generator
A two-way check confirmed for the current output: every logged error is present in the raw data; there is no difference between raw and clean without a log entry; every log row has a record ID; the five unchanged tables are identical in `clean/` and `raw/`.

### 4.4 Notes for comparing validation results with the log
- One injected error can trigger more than one check (e.g. a ZIMS placeholder breaks format *and* uniqueness; a sampling date after storage may also lie beyond the end date).
- Pair errors (`position_double_occupied`, `barcode_duplicate`): validation finds two tubes; the log names one. A finding matches if either tube is logged.
- Overlaps across types (e.g. an institute variant and a wrong-institute MTA in the same shipment) make one comparison fail for two reasons; the log keeps them traceable.

---

## 5. Planned next steps

| Item |
|---|
| `CHECK` constraints for fixed value lists: `sex`, `cites_appendix`, `mta_type` |
| Raw/staging layer (all `TEXT`, no constraints) loaded from `data/raw/` |
| Validation queries for the error types, compared with `error_log.csv` |
| Derived rules as a view: non-EU origin (UK, arrival ≥ 2021-01-01) and CITES documents needed (species listed in any appendix) |
| Analysis query (not an error check): animals sampled at more than one institute (transfers) |
| Possible extensions: declared sample list vs tubes received (reconciliation); backup tubes with split amounts (`500ul/400ul`) |

**Architecture principle:** constraints guarantee the clean data; validation queries explain what was wrong with the raw data.

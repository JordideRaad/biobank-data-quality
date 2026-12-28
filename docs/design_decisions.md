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
| `sample` | `tube_barcode_id` | `box`, `animal`, `species`, `tissue_type`, `institute`, `mta`; composite: `(animal_id, species_id)` → `animal`, `(mta_id, institute_id)` → `mta` | The physical tube — the core entity |

Creation order follows the dependencies: the four reference tables first, then `animal` and `mta`, then `sample`. The schema is defined in [`sql/01_create_schema.sql`](../sql/01_create_schema.sql).

The database has two schemas:

| Schema | Content | Types and constraints | Scripts |
|---|---|---|---|
| `biobank` | the clean model, loaded from `data/clean/` | real data types; PK, FK, NOT NULL, UNIQUE, CHECK | `01_create_schema.sql`, `03_load_clean.sql` |
| `staging` | the raw export as delivered, loaded from `data/raw/`, plus the error log | all `TEXT`, no constraints | `04_create_staging.sql`, `05_load_raw.sql` |

`02_test_data.sql` is a stand-alone constraint test with a few invented rows; it is not part of the build and must not be combined with `03` on the same schema.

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

### 2.4 Species consistency between sample and animal is enforced with a composite foreign key
Because the species is stored on both `animal` and `sample`, they can contradict each other (update anomaly). A simple foreign key on `species_id` only checks that the species *exists*, not that it is the animal's species.
- `sample` has a composite foreign key `(animal_id, species_id)` → `animal (animal_id, species_id)`.
- PostgreSQL only lets a foreign key reference a column set declared unique, so `animal` has `UNIQUE (animal_id, species_id)`. This adds no new rule (`animal_id` is already unique on its own); it exists only as the target of the foreign key.
- When `animal_id` is NULL (unknown individual), the composite key is not checked (default `MATCH SIMPLE`), so such samples only need a valid species — exactly the rule of 2.2.
- In the raw data, the same rule is checked by a **validation query** (`species_mismatch`).

*Earlier decision, revised:* the first version detected mismatches only with a query, to keep the model simple. It was changed once it became clear that the constraint costs two lines and closes a gap that a simple foreign key cannot.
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

- The rule "the MTA belongs to the sample's institute" is enforced in `biobank` with a composite foreign key `(mta_id, institute_id)` → `mta (mta_id, institute_id)`, using the same pattern as 2.4. Samples without an MTA are not checked (NULL).

*Planned compliance check:* a sample is covered when its MTA belongs to the same institute as the sample (now enforced) and, for a general MTA, the shipment arrived on or after the signing date (a date comparison across tables, so a validation query). Basis for the KPI "% samples with valid MTA".

### 2.7 Storage as box + position
- `box` holds the physical location (freezer, rack, drawer, shelf) and capacity — stored once per box instead of once per cell.
- `sample` holds `box_barcode_id` + `grid_position` (e.g. D7). Grid convention: 81 = 9 × 9 (A1–I9), 100 = 10 × 10 (A1–J10).
- `UNIQUE (box_barcode_id, grid_position)` prevents two samples in the same cell.
- `capacity` enables an "occupancy per box" KPI.

### 2.8 Unit and preservation method belong to the tissue type
- A tissue type always has one unit (`unit_of_measurement NOT NULL`); `sample.amount` is numeric only. Raw values such as "0,1g" or "900µl" are converted during cleaning.
- If one tissue can be preserved in different ways, each combination is a separate type (e.g. `blood_edta`, `blood_frozen`). The table is therefore effectively a list of *sample types*.
- Amounts are **estimates** in practice, so clean amounts are rounded to realistic steps: 0.05 ml (50 µl) and 50 mg.

### 2.9 Data types and CHECK constraints
Dates are `DATE`, amounts `NUMERIC`, capacity `INTEGER`. Storing these as text would accept impossible values ("2010-13-45", "500 µl", 80.5).

`CHECK` constraints guard fixed value lists and simple rules within one row:

| Constraint | Rule |
|---|---|
| `chk_animal_sex` | `sex IN ('M', 'F', 'U')` |
| `chk_cites_appendix` | `cites_appendix IN ('I', 'II', 'III')`; NULL = not listed (2.5) |
| `chk_mta_type` | `mta_type IN ('general', 'donation', 'loan')` |
| `chk_box_capacity` | `capacity IN (81, 100)` |
| `chk_sample_amount` | `amount > 0` |
| `chk_sample_dates` | `sampling_date <= storage_date` (table-level: it compares two columns) |

A `CHECK` on a NULL value evaluates to "unknown" and does not block the row, so completeness is governed by `NOT NULL`, not by `CHECK`.
A `CHECK` can only see its own row. Rules that need another table (sampling date on or after the animal's birth date) are validation queries.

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

Related derived compliance rule: the view `v_cites_listing` flags samples of species listed in any appendix (I, II or III). It deliberately reports the *listing*, not whether documents are needed: that also depends on e.g. whether a sample crosses a border, which the model does not record (see 2.16).

### 2.14 Animals have a host institute — in the generator only
An animal lives at one institute; transfers between institutes happen, but rarely. In the generator:
- each animal is assigned a **host institute** (a dictionary `animal_id → institute_id` inside the script);
- a shipment's tubes come from animals hosted by that institute and born on or before the arrival date;
- about **1% of tubes** come from an animal of another institute, simulating transfers (`P_TRANSFER = 0.01`);
- if an institute has no eligible animals of its own, any eligible animal is used (fallback).

The host institute is **not stored in the schema**: the holding institute changes over time, and the institute per sample already records where each sample came from.

### 2.15 A staging layer for the raw data
The raw export cannot be loaded into `biobank`: its constraints would refuse it, and `\copy` is all-or-nothing, so the first invalid row stops the whole load and reports only that one problem. The raw data is therefore loaded into a separate schema, `staging`:
- the same table and column names as `biobank`, so every staging table maps one-to-one to its clean counterpart;
- every column `TEXT`, with no constraints, so every row loads. Whether a value is a valid date or number becomes a question for validation, not a reason for the load to fail;
- the error log is loaded as `staging.error_log`, so validation results can be compared with the ground truth in SQL.

`\copy` maps CSV columns **by position**, not by header name (`HEADER true` only skips the first line). The column order in each `CREATE TABLE` must therefore match the CSV exactly. In `staging` a mismatch would not be caught by any type check.

**Architecture principle:** constraints guarantee the clean data; validation queries explain what was wrong with the raw data.


### 2.16 Compliance views on the clean data
Compliance is derived in views on the clean `biobank` schema ([`sql/08_compliance_views.sql`](../sql/08_compliance_views.sql)), never on the raw data: errors in the raw data (an institute variant, a missing species) would silently produce wrong compliance results.

| View | Rule | Design choices |
|---|---|---|
| `v_sample_origin` | non-EU origin = institute in the United Kingdom **and** arrival on or after 2021-01-01 (2.13) | A boolean expression, not a `CASE`: its three-valued logic returns NULL when the answer cannot be decided (UK with unknown date; unknown country from 2021) and FALSE for any other known country. *Assumption:* every other country in the data is an EU member state |
| `v_cites_listing` | species listed in Appendix I, II or III | Named after what it computes: a listing, not a permit requirement |
| `v_mta_coverage` | status per sample: `no_mta`, `valid`, `general_signed_after_arrival`, `general_timing_unknown` | A status instead of a yes/no flag, so that a compliance gap (no MTA, 2.11) is not confused with an invalid MTA. The institute rule is not repeated: the composite foreign key already guarantees it (2.6) |
| `v_animals_multi_institute` | animals with samples from at least two institutes | An analysis, not a check. Not a complete list of transfers: an animal sampled only at its new institute does not appear |

Results for seed 422: 502 samples with non-EU origin; 7,434 samples of CITES-listed species; 1,248 samples without an MTA and none covered retroactively by a general MTA; 52 animals sampled at more than one institute.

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
6. **Every logged error is a real change.** `log_error` raises an error when the original and corrupted values are identical, so a corruption that happens to change nothing can never enter the ground truth (see 4.3).

### 4.2 Error catalogue (observed counts, seed 422)

The last column shows which constraint of the clean `biobank` schema would refuse the error on load. Errors marked "—" pass every constraint and can only be found with a validation query.

| # | Code | Example | Rule broken | Rate (denominator) | Count | Refused by `biobank` |
|---|---|---|---|---|---|---|
| 1 | `tissue_free_text` | `whole blood`, `EDTA Blood`, `MUSCLE` | controlled vocabulary | 15% of samples | 1,197 | FK → `tissue_type` (exact match, case-sensitive) |
| 2 | `amount_unit_format` | `1200 µl`, `0,35g`, `1.2ml`; both `µ` (micro sign) and `μ` (Greek mu) | numeric amount in tissue unit | 10% of samples | 798 | `NUMERIC` data type |
| 3 | `missing_sampling_date` | empty | completeness | 6% of samples | 512 | — (column is nullable) |
| 4 | `missing_species_id` | empty | completeness / NOT NULL | 5% of samples | 416 | `NOT NULL` |
| 5 | `barcode_format` | `tube0123`, `TUBE123`, `TUBE 0123` | ID format | 0.5% of samples | 26 | — |
| 6 | `barcode_duplicate` | another tube's barcode | uniqueness (primary key) | 0.1% of samples | 6 | primary key |
| 7 | `zims_format` | `zms00012`, `ZMS12`, `ZMS 00012`, `0`, `NO ZIMS`, `unknown` | ID format | 3% of animals | 106 | repeated placeholders: `UNIQUE`; format variants: — |
| 8 | `institute_variant` | `lanz`, `Tiergarten Lanzig`, `LAN`, `LANZ ` (trailing space) | foreign key → institute | 3% of shipments | 323 tubes | FK → `institute` |
| 9a | `box_not_found` | `BOX0137` (only 125 boxes) | foreign key → box | 0.2% of samples | 12 | FK → `box` |
| 9b | `position_double_occupied` | another tube's box/position | UNIQUE (box, position) | 0.3% of samples | 26 | `UNIQUE (box_barcode_id, grid_position)` |
| 10a | `sampled_after_storage` | sampling date 1–365 days after storage | sampling ≤ storage | 0.5% of samples with a date | 31 | `chk_sample_dates` |
| 10b | `sampled_before_birth` | 1–365 days before the animal's birth | sampling ≥ birth | 0.5% of samples with a date and an animal | 30 | — (needs another table) |
| 11 | `species_mismatch` | a different species than the animal's | consistency (2.4) | 1% of samples with species and animal | 81 | composite FK `(animal_id, species_id)` |
| 12 | `mta_wrong_institute` | an MTA of another institute | MTA institute = sample institute | 2% of shipments with an MTA | 80 tubes | composite FK `(mta_id, institute_id)` |

Total: 3,644 logged errors.

### 4.3 Verification of the generator
A two-way check confirmed: every logged error is present in the raw data; there is no difference between raw and clean without a log entry; every log row has a record ID; the five unchanged tables are identical in `clean/` and `raw/`.

**Bug found by validation, and fixed.** The format check on tube barcodes found 26 errors where the log listed 39. The 13 missing entries were corruptions that changed nothing: "remove leading zeros" applied to a barcode without leading zeros (e.g. `TUBE1988`) leaves it identical, yet the change was logged. The two-way check above had not caught this, because the logged value *was* present in the raw data; it only failed to differ from the original.
Fixes:
- the barcode injection applies and logs a corruption only if the value actually changes. The corruption function is still called for the same tubes, so the random sequence, and with it every other error, is unchanged;
- `log_error` now refuses any entry where original and corrupted are equal (principle 6). With this guard in place no other error type raised an error, so the problem was limited to barcodes.

### 4.4 Notes for comparing validation results with the log
- One injected error can trigger more than one check (e.g. a ZIMS placeholder breaks format *and* uniqueness; a sampling date after storage may also lie beyond the end date).
- Pair errors (`position_double_occupied`, `barcode_duplicate`): validation finds two tubes; the log names one. A finding matches if either tube is logged.
- **A check on a relationship is only meaningful when both values are valid.** A sample with an institute variant (`LANZ `) does not match its MTA's institute, so a naive MTA check also reports it, although its MTA is correct. Relationship checks therefore only judge records whose keys pass their own checks; records with invalid keys are reported once, by the key check.
- Overlaps across types (e.g. an institute variant and a wrong-institute MTA in the same shipment) make one comparison fail for two reasons; the log keeps them traceable.

### 4.5 Comparison with the log: results
**Counts.** A summary view compares, per error type, the number of findings with the number of log entries, using a `FULL OUTER JOIN` so that an error type missing on either side would also appear. For the two pair errors, findings are counted per position or per barcode, the unit the log uses. All 14 error codes match.

**Per record.** Equal counts do not prove that the same records were found, so findings are also matched to log entries by `(error_type, key)`:
- The log uses clean keys; the raw data may carry a corrupted one. A key map built from the `barcode_format` log entries translates raw keys back (`tube4763` → `TUBE4763`). The map was tested to be unique on the raw key before joining on it.
- Duplicate barcodes are **not** in the key map: both raw rows carry the partner's barcode, so the barcode alone cannot tell them apart. Their physical location (box and position) can, which is also how a lab would resolve it. A technical row ID assigned at load would solve this in a real staging layer; it is out of scope here.

Remaining differences, all explained:

| Error type | Difference | Count | Explanation |
|---|---|---|---|
| `position_double_occupied` | detected, not logged | 26 | the tube already in the position; the log names only the tube moved into it |
| `barcode_duplicate` | detected, not logged | 6 | both raw rows carry the partner's barcode |
| `barcode_duplicate` | logged, not detected | 6 | the clean key of the tube that received the copied barcode no longer exists in the raw data |
| `tissue_free_text` | logged, not detected | 1 | `TUBE6017` received a duplicate barcode (`TUBE1788`), and both tubes have a free-text tissue type. Under one shared barcode the two findings collapse into one, which matches the partner's log entry |

The last row shows that a duplicate barcode contaminates every check on the affected tube, not only the barcode check. The goal of the comparison is therefore not zero differences, but zero unexplained differences.

---

## 5. Data cleaning in pandas

The SQL layer (sections 2.15 and 4) *detects* errors. The pandas pipeline in [`cleaning/`](../cleaning/) *resolves* them where that is safe, and routes the rest to a human. One command runs everything: `python cleaning/run_cleaning.py`.

### 5.1 Four outcomes per value
Every problem ends in exactly one of four outcomes:

| Outcome | Meaning | Examples |
|---|---|---|
| **Fixed** | the correct value is unambiguous | `LIVER` → `liver`; `1400µl` → `1.4` ml; `wizo` → `WIZO` |
| **Inferred** | recovered from another source, but not verifiable | species taken from the linked animal (5.4) |
| **Incomplete** | missing, but the record is still usable | no sampling date |
| **Review or quarantine** | cannot be resolved from the data; a human decides | truncated institute ID, duplicate barcode, sampled before birth |

**Principle: fix what is unambiguous, flag the rest.** A rule that guesses correctly in this dataset can guess wrongly in the next. `RCF` matches one institute today, but a prefix rule would silently pick the wrong one once a second `RCF…` institute exists; a three-digit barcode (`TUBE619`) could be `TUBE0619` or `TUBE6191`. Both go to review.

### 5.2 Traceability: a label per value
Every cleaning step keeps the original column and adds three columns:
- `<column>_clean`: the cleaned value; empty for rows under review, so an unresolved value can never be loaded as if it were correct;
- `<column>_fix`: how the value was handled (`valid`, `reformatted`, `synonym`, `name`, `converted`, `unit_removed`, `from_animal`, `review`). The same kind of change has the same name in every step, so the quality report can count them across columns;
- `<column>_review_reason`: why a value went to review (`unknown_tissue`, `unreadable`, `duplicate`, `placeholder`, `no_animal`, …).

Mechanical fixes (`reformatted`: only case or spacing changed) are kept apart from fixes that involve a decision (`synonym`: `EDTA Blood` → `blood` is a statement about meaning). The report can then show how many values depended on a decision.

### 5.3 Dependencies between steps
- **Order matters, and is enforced inside the functions.** The controlled unit of an amount depends on the tissue type, so `clean_amount` cleans the tissue type itself; the pipeline cannot run them in the wrong order.
- **A later step must not hide that an earlier step failed.** An amount without a unit is only meaningful if the tissue, and so its controlled unit, is known. If the tissue goes to review, the amount does too (`unknown_tissue`), instead of being labelled `valid` with no unit.
- **Relationship checks run after cleaning.** The MTA check compares with the cleaned institute ID; on the raw ID, formatting alone gives 283 mismatches instead of 80 (the same effect as in 4.4).
- **Each script has one job.** `clean_species` fills gaps and never overwrites an existing species; conflicts between sample and animal are flagged by `check_relations`, not resolved.

### 5.4 Inferred is not verified
405 samples without a species are linked to an animal, so the species is taken from the animal record (`from_animal`). This is a reasonable fix, but an assumption: it is only correct if the animal record is correct. No later check can confirm it, because the sample and the animal now share one source. **A check only has power when it compares two independent sources.** The 11 samples without an animal cannot be recovered and go to review. External sources (the ZIMS record of the animal, studbooks) would be realistic recovery routes, but are outside this dataset.

### 5.5 Relationship checks and quarantine
Six checks in [`cleaning/check_relations.py`](../cleaning/check_relations.py) flag problems that formatting cannot fix. Each adds a True/False column where True always means "problem", so they can be combined with `.any(axis=1)`.

| Check | Rows | Decision |
|---|---|---|
| `box_not_found` | 12 | the box does not exist in the box table |
| `position_double_occupied` | 52 (26 positions) | every tube involved is flagged: the data cannot tell which tube is misplaced, only a physical check of the freezer can. An earlier storage date is at most a hint for the reviewer, never grounds for an automatic fix |
| `sampled_after_storage` | 31 | `>`, not `>=`: sampling and storing on the same day is unusual, but possible |
| `sampled_before_birth` | 30 | `<`, not `<=`: sampling on the day of birth is possible, e.g. stillborn and neonatal deaths |
| `species_mismatch` | 81 | named neutrally: it is not known whether the sample or the animal record is wrong |
| `mta_institute_mismatch` | 80 | compared on the cleaned institute ID (5.3) |

**Quarantine what is impossible, not what is improbable.** The criterion for each rule is whether the situation can physically happen, not whether it is common in practice.

**Comparisons with missing values are excluded explicitly.** In pandas, `NaN != x` is True: a plain comparison of sample and animal species flags 729 rows, of which 648 are rows where one of the two species is missing. With both values required to be present, 81 remain, matching the log. For `<` and `>` a missing value gives False, so rows without a date are simply not flagged. **False therefore means "no problem found", not "verified"**: 243 samples without an animal cannot be checked against a birth date, and the quality report must say so.

**A missing sampling date is not a quarantine reason.** 512 samples have no sampling date; they are flagged as incomplete (`sampling_date_missing`), but stay usable for every question that does not depend on time. The date is bounded (after birth, before storage), and in practice it can often be recovered from the MTA or shipping documents, which are not part of this dataset.

**Merges are guarded.** Every check that fetches a value from another table (`merge`, the pandas counterpart of a `LEFT JOIN`) asserts afterwards that the number of rows is unchanged, so a duplicate key in the other table cannot silently multiply samples.

### 5.6 Output
`data/processed/` holds, per table, the full cleaned table and a review file. The generator's ground truth in `data/clean/` is never overwritten. Seed 422:

| | Sample | Animal |
|---|---:|---:|
| Rows | 7,895 | 4,000 |
| Values that could not be fixed (`fix_review`) | 76 | 49 |
| Rows with a failed relationship check (`quarantine`) | 282 | – |
| Rows in the review file (2 rows have both) | 356 | 49 |

### 5.7 Patterns that exist only in synthetic data
Some regularities in the generated data would make cleaning easier, but are artefacts of the generator: the ZIMS number matches the animal number (`ZMS00046` ↔ `AN00046`). **No cleaning rule uses them.** A rule based on a generator artefact would look perfect here and fail on real data.

Intuitions need the same scrutiny. For double-occupied positions, it seems plausible that the tube stored first is the one that belongs there. Checked against the log, the tube that was moved in had the *earlier* storage date in 15 of the 26 pairs: no better than a coin flip. Both tubes therefore stay in quarantine (5.5).

### 5.8 Test against the ground truth
Counts per error type show that the checks find the right *number* of problems; they do not show that the cleaned *values* are right. [`cleaning/compare_truth.py`](../cleaning/compare_truth.py) therefore compares every cleaned value with the generator's true value in `data/clean/`, matched on the cleaned barcode (the raw barcode can itself be corrupted). Each value gets one of four results:

| Result | Meaning |
|---|---|
| `correct` | clean value equals the true value |
| `wrong` | clean value differs from the true value |
| `no_clean_value` | the cleaning deliberately gave no value (review) |
| `not_compared` | no true row found, because the barcode itself went to review |

`not_compared` and `no_clean_value` are kept apart from `wrong`: a row that could not be checked is not an error of the pipeline, and counting it as one would misrepresent the result.

Results for seed 422 (7,895 samples; 14 not compared because their barcode went to review):

| Column | Correct | No clean value | Wrong |
|---|---:|---:|---:|
| tissue type | 7,881 | 0 | 0 |
| amount | 7,881 | 0 | 0 |
| institute | 7,830 | 51 | 0 |
| species | 7,789 | 11 | 81 |

The 81 wrong species are the injected `species_mismatch` errors: a different but well-formed species ID, so the species step labels them `valid`. **All 81 are flagged by the relationship check.** Across all four columns, the number of wrong values that are neither in quarantine nor in review is **0**: no wrong value is labelled as fine without a flag. The format checks and the relationship checks each catch what the other cannot.

Amounts are compared as numbers. Compared as text, `"50.0"` and `"50"` differ, which produces 3,959 false `wrong` results: the same trap as comparing `wizo` with `WIZO`, a difference in representation, not in value.

**Limits of this test.** It covers the four columns that are cleaned to a value. The quarantine flags themselves (box, position, dates, MTA) were tested against the error log in SQL (4.5), not here. And all 405 species recovered from the animal are correct only because the generated animal records are error-free; in real data they remain inferred, not verified (5.4).

### 5.9 Quality report: KPI definitions
[`cleaning/quality_report.py`](../cleaning/quality_report.py) writes [`reports/quality_report.md`](../reports/quality_report.md). Each KPI was defined before it was coded: numerator, denominator, exclusions, handling of missing values, and meaning for the reader.

**Four rules for all KPIs:**
- **A KPI measures; it does not enforce.** "Every sample needs an MTA" is a validation rule; the KPI counts how often it is broken. A missing value is not an error in the KPI, it is what the KPI counts.
- **One KPI, one question.** Whether a sampling date is *present* (completeness) and whether it is *plausible* (validity) lead to different actions: a missing date is looked up in the shipping documents, an implausible date means one of two dates is wrong.
- **One denominator for every KPI: all samples.** Nothing is excluded; samples that could not be checked get their own category (`unverifiable`, `plausible_unchecked`, `unchecked`). Excluding them would make the KPIs incomparable and the percentages look better than the evidence allows.
- **A breakdown, not a single percentage.** Every sample gets exactly one category per KPI. The categories are built like the cleaning labels: each condition excludes the ones before it, and the series starts empty (`pd.NA`), so a sample that falls into no category would show up as missing in the counts. None does.

| KPI | Categories (seed 422) | Notes |
|---|---|---|
| Species trust | verified 7,166 · unverifiable 232 · inferred 405 · conflict 81 · missing 11 | "Correct" cannot be measured without a ground truth; trust can. `inferred` is shown separately from `verified` (5.4) |
| Sampling date | plausible 7,095 · plausible_unchecked 227 · implausible 61 · missing 512 | Completeness (93.5%) follows from the same breakdown: the share that is not `missing` |
| MTA coverage | consistent 6,555 · unchecked 12 · institute_mismatch 80 · no_mta 1,248 | The 12 `unchecked` samples have an MTA but an institute that went to review; without that category they would silently count as consistent |

**Presentation.** Every category is listed with its meaning, in a fixed order from good to bad, including categories with zero samples: "conflict: 0" in another dataset is information, not an absence. Shares are rounded separately, so a column can add up to 99.9%.

**Assumptions and limits, stated in the report itself:**
- The dataset has no arrival date; `storage_date` stands in for it. This follows the rule that an MTA is created when a sample is shipped, not when it is taken, so a general MTA must be signed on or before arrival.
- MTA signing dates are checked in SQL (`v_mta_coverage`, 2.16), not in the report. The report checks presence and institute only.
- "No MTA recorded" is a finding about the data, not proof of non-compliance: an MTA may exist on paper. The data quality issue and the compliance question are kept apart (2.11).
- "Plausible" and "verified" mean "no problem found", not "proven correct".

---

## 6. Status and next steps

| Item | Status |
|---|---|
| Clean schema with PK, FK, `NOT NULL`, `UNIQUE`, `CHECK` and composite FKs; clean data loads without errors | done |
| Staging layer (all `TEXT`, no constraints) with raw data and error log | done |
| Validation queries for all 14 error codes, counts compared with the log | done |
| Each check as a view (`staging.chk_<error_type>`, one row per flagged record) | done |
| Comparison with the log: counts per error type and per record (4.5) | done |
| Compliance views: non-EU origin, CITES listing, MTA coverage incl. general-MTA timing, animals sampled at more than one institute (2.16) | done |
| Data cleaning in pandas: format fixes, species recovery, relationship checks and quarantine, review files (5) | done |
| Comparison of the cleaned data with the ground truth in `data/clean/` (5.8): 0 wrong values without a flag | done |
| Quality report with three KPIs, defined by numerator, denominator, exclusions and meaning (5.9) | done |
| Power BI dashboard on the same KPI definitions | next |
| Loading the cleaned data into a constrained schema, as a test of the cleaning | optional |
| Possible extensions: declared sample list vs tubes received (reconciliation); backup tubes with split amounts (`500ul/400ul`) | optional |

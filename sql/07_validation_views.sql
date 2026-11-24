-- ============================================================
-- 07  Validation views on the staging schema
--
-- One view per error type (staging.chk_<error_type>), each returning
-- one row per flagged record, plus views that compare the findings
-- with the error log (staging.error_log).
--
-- Run after 04 and 05:
--   psql -U postgres -P pager=off -f sql/07_validation_views.sql
--
-- 04 drops the staging schema with CASCADE, which also removes these
-- views. Rerun this script after every rerun of 04 and 05.
--
-- CREATE OR REPLACE VIEW cannot rename, reorder or remove columns of
-- an existing view. After such a change, rerun 04 + 05 + 07, or drop
-- the view first.
-- ============================================================


-- ============================================================
-- 1. REFERENCE / VOCABULARY VALIDATION
-- ============================================================

-- tissue_free_text
-- Tissue type does not exist in the controlled vocabulary.
CREATE OR REPLACE VIEW staging.chk_tissue_free_text AS
SELECT
    s.tube_barcode_id,
    s.tissue_type
FROM staging.sample s
WHERE s.tissue_type IS NOT NULL
  AND NOT EXISTS (
      SELECT 1
      FROM staging.tissue_type tt
      WHERE tt.tissue_type = s.tissue_type
  );


-- institute_variant
-- Institute ID does not exist in the institute table.
CREATE OR REPLACE VIEW staging.chk_institute_variant AS
SELECT
    s.tube_barcode_id,
    s.institute_id
FROM staging.sample s
WHERE s.institute_id IS NOT NULL
  AND NOT EXISTS (
      SELECT 1
      FROM staging.institute i
      WHERE i.institute_id = s.institute_id
  );


-- box_not_found
-- Box barcode does not exist in the box table.
-- Work list: includes the details needed to locate the tube.
CREATE OR REPLACE VIEW staging.chk_box_not_found AS
SELECT
    s.tube_barcode_id,
    s.box_barcode_id,
    s.grid_position,
    s.storage_date,
    s.species_id,
    s.institute_id
FROM staging.sample s
WHERE s.box_barcode_id IS NOT NULL
  AND NOT EXISTS (
      SELECT 1
      FROM staging.box b
      WHERE b.box_barcode_id = s.box_barcode_id
  );


-- ============================================================
-- 2. DUPLICATE VALIDATION
-- Both views return every affected sample, so a data manager
-- sees all tubes of a pair side by side.
-- ============================================================

-- position_double_occupied
-- Every sample sharing a box/grid position with another sample.
CREATE OR REPLACE VIEW staging.chk_position_double_occupied AS
SELECT
    tube_barcode_id,
    box_barcode_id,
    grid_position,
    storage_date,
    species_id,
    institute_id
FROM (
    SELECT
        s.*,
        COUNT(*) OVER (PARTITION BY s.box_barcode_id, s.grid_position) AS position_count
    FROM staging.sample s
    WHERE s.box_barcode_id IS NOT NULL
      AND s.grid_position IS NOT NULL
) counted
WHERE position_count > 1;


-- barcode_duplicate
-- Every sample sharing its tube barcode with another sample.
-- Box and position are included: they are what tells the tubes apart.
CREATE OR REPLACE VIEW staging.chk_barcode_duplicate AS
SELECT
    tube_barcode_id,
    box_barcode_id,
    grid_position,
    storage_date,
    species_id,
    institute_id
FROM (
    SELECT
        s.*,
        COUNT(*) OVER (PARTITION BY s.tube_barcode_id) AS barcode_count
    FROM staging.sample s
) counted
WHERE barcode_count > 1;


-- ============================================================
-- 3. MISSING VALUES
-- ============================================================

-- missing_species_id
-- Sample has no species ID.
-- The animal's species is included as a possible source for
-- recovering the missing value.
CREATE OR REPLACE VIEW staging.chk_missing_species_id AS
SELECT
    s.tube_barcode_id,
    s.animal_id,
    a.species_id AS animal_species_id
FROM staging.sample s
LEFT JOIN staging.animal a
    ON a.animal_id = s.animal_id
WHERE s.species_id IS NULL;


-- missing_sampling_date
-- Sample has no sampling date.
CREATE OR REPLACE VIEW staging.chk_missing_sampling_date AS
SELECT
    s.tube_barcode_id,
    s.animal_id,
    s.storage_date,
    s.institute_id
FROM staging.sample s
WHERE s.sampling_date IS NULL;


-- ============================================================
-- 4. DATE VALIDATION
-- Dates are TEXT in staging and are cast to DATE for comparison.
-- ============================================================

-- sampled_after_storage
-- Sampling date is later than storage date.
CREATE OR REPLACE VIEW staging.chk_sampled_after_storage AS
SELECT
    s.tube_barcode_id,
    s.animal_id,
    s.sampling_date,
    s.storage_date
FROM staging.sample s
WHERE s.sampling_date::DATE > s.storage_date::DATE;


-- sampled_before_birth
-- Sampling date precedes the animal's birth date.
CREATE OR REPLACE VIEW staging.chk_sampled_before_birth AS
SELECT
    s.tube_barcode_id,
    s.animal_id,
    s.sampling_date,
    a.birth_date
FROM staging.sample s
JOIN staging.animal a
    ON a.animal_id = s.animal_id
WHERE s.sampling_date::DATE < a.birth_date::DATE;


-- ============================================================
-- 5. CROSS-TABLE CONSISTENCY
-- ============================================================

-- species_mismatch
-- Sample species differs from the animal's registered species.
CREATE OR REPLACE VIEW staging.chk_species_mismatch AS
SELECT
    s.tube_barcode_id,
    s.animal_id,
    s.species_id AS sample_species,
    a.species_id AS animal_species
FROM staging.sample s
JOIN staging.animal a
    ON a.animal_id = s.animal_id
WHERE s.species_id <> a.species_id;


-- mta_wrong_institute
-- Sample institute differs from the institute of its MTA.
-- Only samples with a valid institute ID are judged; invalid IDs
-- are reported once, by chk_institute_variant.
CREATE OR REPLACE VIEW staging.chk_mta_wrong_institute AS
SELECT
    s.tube_barcode_id,
    s.institute_id AS sample_inst,
    m.institute_id AS mta_inst,
    s.mta_id
FROM staging.sample s
JOIN staging.mta m
    ON m.mta_id = s.mta_id
WHERE EXISTS (
      SELECT 1
      FROM staging.institute i
      WHERE i.institute_id = s.institute_id
  )
  AND s.institute_id <> m.institute_id;


-- ============================================================
-- 6. FORMAT VALIDATION
-- ============================================================

-- barcode_format
-- Tube barcode does not follow TUBE + four digits.
CREATE OR REPLACE VIEW staging.chk_barcode_format AS
SELECT
    s.tube_barcode_id
FROM staging.sample s
WHERE s.tube_barcode_id !~ '^TUBE[0-9]{4}$';


-- zims_format
-- ZIMS ID does not follow ZMS + five digits.
CREATE OR REPLACE VIEW staging.chk_zims_format AS
SELECT
    a.animal_id,
    a.zims_id
FROM staging.animal a
WHERE a.zims_id IS NOT NULL
  AND a.zims_id !~ '^ZMS[0-9]{5}$';


-- amount_unit_format
-- Amount is not a plain number (e.g. contains a unit or a decimal comma).
CREATE OR REPLACE VIEW staging.chk_amount_unit_format AS
SELECT
    s.tube_barcode_id,
    s.amount
FROM staging.sample s
WHERE s.amount IS NOT NULL
  AND s.amount !~ '^[0-9]+(\.[0-9]+)?$';


-- ============================================================
-- 7. COMPARISON WITH THE ERROR LOG: COUNTS
-- One row per error type. FULL OUTER JOIN, so an error type that
-- is logged without a check (or the reverse) also appears.
-- ============================================================

CREATE OR REPLACE VIEW staging.v_validation_summary AS
WITH detected AS (
    SELECT 'tissue_free_text' AS error_type, COUNT(*) AS n_detected
    FROM staging.chk_tissue_free_text
    UNION ALL
    SELECT 'institute_variant', COUNT(*)
    FROM staging.chk_institute_variant
    UNION ALL
    SELECT 'box_not_found', COUNT(*)
    FROM staging.chk_box_not_found
    UNION ALL
    -- Pair error: count positions, the unit the log uses, not samples.
    SELECT 'position_double_occupied', COUNT(DISTINCT (box_barcode_id, grid_position))
    FROM staging.chk_position_double_occupied
    UNION ALL
    -- Pair error: count barcodes, the unit the log uses, not samples.
    SELECT 'barcode_duplicate', COUNT(DISTINCT tube_barcode_id)
    FROM staging.chk_barcode_duplicate
    UNION ALL
    SELECT 'missing_species_id', COUNT(*)
    FROM staging.chk_missing_species_id
    UNION ALL
    SELECT 'missing_sampling_date', COUNT(*)
    FROM staging.chk_missing_sampling_date
    UNION ALL
    SELECT 'sampled_after_storage', COUNT(*)
    FROM staging.chk_sampled_after_storage
    UNION ALL
    SELECT 'sampled_before_birth', COUNT(*)
    FROM staging.chk_sampled_before_birth
    UNION ALL
    SELECT 'species_mismatch', COUNT(*)
    FROM staging.chk_species_mismatch
    UNION ALL
    SELECT 'mta_wrong_institute', COUNT(*)
    FROM staging.chk_mta_wrong_institute
    UNION ALL
    SELECT 'barcode_format', COUNT(*)
    FROM staging.chk_barcode_format
    UNION ALL
    SELECT 'zims_format', COUNT(*)
    FROM staging.chk_zims_format
    UNION ALL
    SELECT 'amount_unit_format', COUNT(*)
    FROM staging.chk_amount_unit_format
),
logged AS (
    SELECT
        error_type,
        COUNT(*) AS n_logged
    FROM staging.error_log
    GROUP BY error_type
)
SELECT
    COALESCE(d.error_type, l.error_type)                 AS error_type,
    COALESCE(d.n_detected, 0)                            AS n_detected,
    COALESCE(l.n_logged, 0)                              AS n_logged,
    COALESCE(d.n_detected, 0) - COALESCE(l.n_logged, 0)  AS difference,
    CASE
        WHEN d.error_type IS NULL         THEN 'missing_validation_view'
        WHEN l.error_type IS NULL         THEN 'missing_log_entry'
        WHEN d.n_detected <> l.n_logged   THEN 'count_mismatch'
        ELSE 'match'
    END                                                  AS status
FROM detected d
FULL OUTER JOIN logged l
    ON l.error_type = d.error_type;


-- ============================================================
-- 8. COMPARISON WITH THE ERROR LOG: PER RECORD
-- ============================================================

-- v_key_map
-- Translates a corrupted raw barcode back to its clean key.
-- Source: barcode_format entries in the error log.
-- Duplicate barcodes are deliberately left out: both raw rows carry
-- the partner's barcode, so the barcode alone cannot tell them apart.
-- Must be unique on raw_id (tested in section 9).
CREATE OR REPLACE VIEW staging.v_key_map AS
SELECT
    corrupted AS raw_id,
    record_id AS clean_id
FROM staging.error_log
WHERE error_type = 'barcode_format'
  AND corrupted IS NOT NULL
  AND record_id IS NOT NULL;


-- v_detected
-- One row per finding, with the raw key and the translated clean key.
CREATE OR REPLACE VIEW staging.v_detected AS
WITH detected_raw AS (
    SELECT 'tissue_free_text' AS error_type, tube_barcode_id AS raw_id
    FROM staging.chk_tissue_free_text
    UNION ALL
    SELECT 'institute_variant', tube_barcode_id
    FROM staging.chk_institute_variant
    UNION ALL
    SELECT 'box_not_found', tube_barcode_id
    FROM staging.chk_box_not_found
    UNION ALL
    SELECT 'position_double_occupied', tube_barcode_id
    FROM staging.chk_position_double_occupied
    UNION ALL
    SELECT 'barcode_duplicate', tube_barcode_id
    FROM staging.chk_barcode_duplicate
    UNION ALL
    SELECT 'missing_species_id', tube_barcode_id
    FROM staging.chk_missing_species_id
    UNION ALL
    SELECT 'missing_sampling_date', tube_barcode_id
    FROM staging.chk_missing_sampling_date
    UNION ALL
    SELECT 'sampled_after_storage', tube_barcode_id
    FROM staging.chk_sampled_after_storage
    UNION ALL
    SELECT 'sampled_before_birth', tube_barcode_id
    FROM staging.chk_sampled_before_birth
    UNION ALL
    SELECT 'species_mismatch', tube_barcode_id
    FROM staging.chk_species_mismatch
    UNION ALL
    SELECT 'mta_wrong_institute', tube_barcode_id
    FROM staging.chk_mta_wrong_institute
    UNION ALL
    SELECT 'barcode_format', tube_barcode_id
    FROM staging.chk_barcode_format
    UNION ALL
    -- Animal IDs are the key here; they are never corrupted.
    SELECT 'zims_format', animal_id
    FROM staging.chk_zims_format
    UNION ALL
    SELECT 'amount_unit_format', tube_barcode_id
    FROM staging.chk_amount_unit_format
)
SELECT
    d.error_type,
    d.raw_id,
    CASE
        -- Defensive: the key map holds tube barcodes only, so animal IDs
        -- are never translated.
        WHEN d.error_type = 'zims_format' THEN d.raw_id
        ELSE COALESCE(k.clean_id, d.raw_id)
    END AS clean_id
FROM detected_raw d
LEFT JOIN staging.v_key_map k
    ON k.raw_id = d.raw_id;


-- v_validation_discrepancies
-- Findings without a log entry, and log entries without a finding,
-- matched on (error_type, clean key).
CREATE OR REPLACE VIEW staging.v_validation_discrepancies AS
WITH detected AS (
    -- DISTINCT: one comparison per error type and clean key, however
    -- many detected rows share that key (e.g. a duplicated barcode).
    SELECT DISTINCT
        error_type,
        clean_id
    FROM staging.v_detected
    WHERE clean_id IS NOT NULL
),
logged AS (
    SELECT DISTINCT
        error_type,
        record_id AS clean_id
    FROM staging.error_log
    WHERE record_id IS NOT NULL
)
SELECT
    COALESCE(d.error_type, l.error_type) AS error_type,
    COALESCE(d.clean_id, l.clean_id)     AS clean_id,
    CASE
        WHEN d.error_type IS NULL THEN 'logged_not_detected'
        WHEN l.error_type IS NULL THEN 'detected_not_logged'
    END                                  AS discrepancy
FROM detected d
FULL OUTER JOIN logged l
    ON  d.error_type = l.error_type
    AND d.clean_id   = l.clean_id
WHERE d.error_type IS NULL
   OR l.error_type IS NULL;


-- ============================================================
-- 9. REPORT
-- ============================================================

-- 9a. Counts per error type. Expected: 14 rows, all 'match'.
SELECT *
FROM staging.v_validation_summary
ORDER BY error_type;

-- 9b. Key map must be unique on raw_id. Expected: 0 rows.
SELECT raw_id, COUNT(*) AS n
FROM staging.v_key_map
GROUP BY raw_id
HAVING COUNT(*) > 1;

-- 9c. Remaining record-level differences. Expected (seed 422):
--   barcode_duplicate         detected_not_logged   6
--   barcode_duplicate         logged_not_detected   6
--   position_double_occupied  detected_not_logged  26
--   tissue_free_text          logged_not_detected   1
-- All explained in docs/design_decisions.md, section 4.5.
SELECT
    error_type,
    discrepancy,
    COUNT(*) AS n
FROM staging.v_validation_discrepancies
GROUP BY error_type, discrepancy
ORDER BY error_type, discrepancy;

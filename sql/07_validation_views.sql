-- Create view for each error type

SET search_path TO staging;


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
-- ============================================================

-- position_double_occupied
-- Multiple samples occupy the same box and grid position.
-- Every affected sample is returned.

CREATE OR REPLACE VIEW staging.chk_position_double_occupied AS
SELECT
    s.tube_barcode_id,
    s.box_barcode_id,
    s.grid_position,
    s.storage_date,
    s.species_id,
    s.institute_id
FROM staging.sample s
WHERE s.box_barcode_id IS NOT NULL
  AND s.grid_position IS NOT NULL
  AND EXISTS (
      SELECT 1
      FROM staging.sample s2
      WHERE s2.box_barcode_id = s.box_barcode_id
        AND s2.grid_position = s.grid_position
      GROUP BY s2.box_barcode_id, s2.grid_position
      HAVING COUNT(*) > 1
  );


-- barcode_duplicate
-- Tube barcode occurs more than once.
-- Every affected row is returned.

CREATE OR REPLACE VIEW staging.chk_barcode_duplicate AS
SELECT
    s.tube_barcode_id
FROM staging.sample s
WHERE EXISTS (
    SELECT 1
    FROM staging.sample s2
    WHERE s2.tube_barcode_id = s.tube_barcode_id
    GROUP BY s2.tube_barcode_id
    HAVING COUNT(*) > 1
);


-- ============================================================
-- 3. MISSING VALUES
-- ============================================================

-- missing_species_id
-- Sample has no species ID.

CREATE OR REPLACE VIEW staging.chk_missing_species_id AS
SELECT
    s.tube_barcode_id,
    s.species_id
FROM staging.sample s
WHERE s.species_id IS NULL;


-- missing_sampling_date
-- Sample has no sampling date.

CREATE OR REPLACE VIEW staging.chk_missing_sampling_date AS
SELECT
    s.tube_barcode_id,
    s.sampling_date
FROM staging.sample s
WHERE s.sampling_date IS NULL;


-- ============================================================
-- 4. DATE VALIDATION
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
-- Sample institute differs from the institute specified in the MTA.
-- Sample institute must exist in the institute reference table.

CREATE OR REPLACE VIEW staging.chk_mta_wrong_institute AS
SELECT
    s.tube_barcode_id,
    s.institute_id AS sample_inst,
    m.institute_id AS mta_inst,
    s.mta_id
FROM staging.sample s
JOIN staging.mta m
    ON s.mta_id = m.mta_id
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
-- Amount does not contain a valid numeric value.

CREATE OR REPLACE VIEW staging.chk_amount_unit_format AS
SELECT
    s.tube_barcode_id,
    s.amount
FROM staging.sample s
WHERE s.amount IS NOT NULL
  AND s.amount !~ '^[0-9]+(\.[0-9]+)?$';


-- ============================================================
-- END OF VALIDATION VIEWS
-- ============================================================

SELECT 'tissue_free_text' AS error_type, COUNT(*) AS n_records
FROM staging.chk_tissue_free_text
UNION ALL
SELECT 'institute_variant', COUNT(*)
FROM staging.chk_institute_variant
UNION ALL
SELECT 'box_not_found', COUNT(*)
FROM staging.chk_box_not_found
UNION ALL
SELECT 'position_double_occupied', COUNT(*)
FROM staging.chk_position_double_occupied
UNION ALL
SELECT 'barcode_duplicate', COUNT(*)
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
FROM staging.chk_amount_unit_format;



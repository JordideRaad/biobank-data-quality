-- Validation checks on the staging schema, one per error type. Run: psql -U postgres -f sql/06_validation_checks.sql

SET search_path TO staging;

-- Check: tissue_free_text
-- Samples whose tissue_type is not in the controlled vocabulary (tissue_type table).
-- NULLs excluded here; reported separately under missing values.
-- Expected (error_log): 1197 | Detected: 1197 ✓
WITH invalid_tissue AS (
    SELECT s.tube_barcode_id, s.tissue_type
    FROM sample s
    WHERE s.tissue_type IS NOT NULL
      AND NOT EXISTS (
          SELECT 1
          FROM tissue_type tt
          WHERE tt.tissue_type = s.tissue_type
      )
)
SELECT '"' || tissue_type || '"' AS tissue_type_shown,
       COUNT(*)                  AS n_samples
FROM invalid_tissue
GROUP BY tissue_type
ORDER BY n_samples DESC;


-- Check: institute_variant 
-- samples whose institute_id doesn’t appear in staging.institute.
-- expected (error_log): 323 | Detected: 323 ✓
WITH invalid_inst AS (
    SELECT s.tube_barcode_id, s.institute_id
    FROM sample s
    WHERE s.institute_id IS NOT NULL
      AND NOT EXISTS (
          SELECT 1
          FROM institute inst
          WHERE inst.institute_id = s.institute_id
      )
)
SELECT '"' || institute_id || '"' AS institute_id_shown,
       COUNT(*)                  AS n_samples
FROM invalid_inst
GROUP BY institute_id
ORDER BY n_samples DESC;


-- Check: box_not_found
-- Samples whose box_barcode_id doesn’t appear in staging.box.
-- expected (error_log): 12 | Detected: 12 ✓
SELECT s.tube_barcode_id, s.box_barcode_id, s.grid_position,
       s.storage_date, s.species_id, s.institute_id
FROM sample s
WHERE s.box_barcode_id IS NOT NULL
  AND NOT EXISTS (SELECT 1 FROM box b WHERE b.box_barcode_id = s.box_barcode_id)
ORDER BY s.box_barcode_id, s.grid_position;


-- Check: position_double_occupied 
-- samples which combination of box and grid appear twice
-- expected (error_log): 26 | Detected: 52 lines (26 positions) ✓
with counted as (
	select s.tube_barcode_id, s.box_barcode_id, s.grid_position,
	       s.storage_date, s.species_id, s.institute_id,
	       count(*) over(partition by s.box_barcode_id, s.grid_position) as record_count
	from sample s
	WHERE s.box_barcode_id IS NOT NULL AND s.grid_position IS NOT NULL
)
select * 
from counted 
where record_count > 1
order by box_barcode_id, grid_position;

-- check: barcode_duplicate
-- expected 6 (12 rows) | detected  6 (12 rows) ✓
with counted as (
	select s.tube_barcode_id,
	       count(*) over(partition by tube_barcode_id) as barcode_count
	from sample s
)
select * 
from counted 
where barcode_count > 1
order by tube_barcode_id;


-- Check: missing_species_id and missing_sampling_date
-- samples without species_id and/or missing sampling_date
-- Expected: species 416, sampling_date 512 | Detected: 416, 512 ✓
SELECT
    COUNT(*)                                     AS n_samples,
    COUNT(*) - COUNT(species_id)                 AS n_missing_species_id,
    ROUND(100.0 * (COUNT(*) - COUNT(species_id)) / COUNT(*), 1)
                                                 AS pct_missing_species_id,
    COUNT(*) - COUNT(sampling_date)              AS n_missing_sampling_date,
    ROUND(100.0 * (COUNT(*) - COUNT(sampling_date)) / COUNT(*), 1)
                                                 AS pct_missing_sampling_date
FROM sample;

-- Check: sampled_after_storage
-- samples with sampling date after storage date
-- expected (error_log): 31 | Detected: 31 ✓
select 
	s.tube_barcode_id, s.animal_id,
	s.sampling_date::DATE as samp_date,
	s.storage_date::DATE as store_date
from sample s
where s.sampling_date::DATE > s.storage_date::DATE
;

-- Check: sampled_before_birth
-- Expected (error_log): 30 | Detected: 30 ✓
SELECT s.tube_barcode_id, s.animal_id,
       s.sampling_date::DATE AS sampling_date,
       a.birth_date::DATE    AS birth_date
FROM sample s
JOIN animal a ON a.animal_id = s.animal_id
WHERE s.sampling_date::DATE < a.birth_date::DATE;


-- Check: species_mismatch
-- Expected (error_log): 81 | Detected: 81 ✓
SELECT s.tube_barcode_id, s.animal_id,
       s.species_id AS sample_species,
       a.species_id
AS animal_species
FROM sample s
JOIN animal a ON a.animal_id = s.animal_id
WHERE s.species_id <> a.species_id;



-- barcode_format
-- expected 26 | detected 26 ✓

select tube_barcode_id
from sample
where tube_barcode_id !~ '^TUBE[0-9]{4}$'
order by tube_barcode_id
;

-- zims_format
-- expected 106 | detected 106 ✓
select animal_id, zims_id
from animal
where zims_id is not null and zims_id !~ '^ZMS[0-9]{5}$'
order by zims_id
;

-- amount_unit_format
-- expected 798 | detected 798 ✓
select tube_barcode_id, amount
from sample
where amount is not null and amount !~ '^[0-9]+(\.[0-9]+)?$'
order by amount
;

-- Check: mta_wrong_institute
-- expected 80 | detected 80 ✓ (1 tube also has a barcode_format error, see below)

SELECT
    s.tube_barcode_id,
    s.institute_id AS sample_inst,
    m.institute_id AS mta_inst,
    s.mta_id
FROM sample s
JOIN mta m
    ON s.mta_id = m.mta_id
WHERE EXISTS (
    SELECT 1
    FROM institute i
    WHERE i.institute_id = s.institute_id
)
AND s.institute_id != m.institute_id;



-- -- Reconciliation (3e preview): detected but not logged. 1 row: tube4763 = TUBE4763 with a barcode_format error; the log uses clean keys. Not a false positive.
SELECT s.tube_barcode_id
FROM sample s
JOIN mta m ON s.mta_id = m.mta_id
WHERE EXISTS (SELECT 1 FROM institute i WHERE i.institute_id = s.institute_id)
  AND s.institute_id <> m.institute_id
  AND NOT EXISTS (SELECT 1 FROM error_log e
                  WHERE e.error_type = 'mta_wrong_institute'
                    AND e.record_id = s.tube_barcode_id);





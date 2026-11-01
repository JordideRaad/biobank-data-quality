-- validation queries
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

-- Check: missing_species_id and missing_sampling_date
-- samples without species_id and/or missing sampling_date
SELECT
    COUNT(*)                                     AS n_samples,
    COUNT(*) - COUNT(species_id)                 AS n_missing_species_id,
    ROUND(100.0 * (COUNT(*) - COUNT(species_id)) / COUNT(*), 1)
                                                 AS pct_missing_species_id,
    COUNT(*) - COUNT(sampling_date)              AS n_missing_sampling_date,
    ROUND(100.0 * (COUNT(*) - COUNT(sampling_date)) / COUNT(*), 1)
                                                 AS pct_missing_sampling_date
FROM staging.sample;

-- Check: sampled_after_storage
-- samples with sampling date after storage date
-- expected (error_log): 31 | Detected: 31 ✓
with dates as (
	select *,
		sampling_date::DATE as samp_date,
		storage_date::DATE as store_date
	from sample
)
select * 
from dates 
where samp_date > store_date
;

-- Check: sampled_before_birth
-- Expected (error_log): 30 | Detected: 30 ✓
SELECT s.tube_barcode_id, s.animal_id,
       s.sampling_date::DATE AS sampling_date,
       a.birth_date::DATE    AS birth_date
FROM staging.sample s
JOIN staging.animal a ON a.animal_id = s.animal_id
WHERE s.sampling_date::DATE < a.birth_date::DATE;

-- Check: species_mismatch
-- Expected (error_log): 81 | Detected: 81 ✓
SELECT s.tube_barcode_id, s.animal_id,
       s.species_id AS sample_species,
       a.species_id AS animal_species
FROM staging.sample s
JOIN staging.animal a ON a.animal_id = s.animal_id
WHERE s.species_id <> a.species_id;



-- ============================================================================
-- 08  Compliance views on the clean biobank schema
--
-- Derived compliance information, worked out from the clean data. These are
-- not data-quality checks: compliance is evaluated only on validated data,
-- because errors in the raw data (e.g. an institute ID with a trailing space)
-- would silently give wrong compliance results.
--
-- Run after 01 and 03:
--   psql -U postgres -P pager=off -f sql/08_compliance_views.sql
--
-- 01 drops the biobank schema with CASCADE, which also removes these views.
-- Rerun this script after every rerun of 01 and 03.
-- ============================================================================


-- ============================================================================
-- 1. SAMPLE ORIGIN
-- ============================================================================
-- Screening rule: a sample from an institute in the United Kingdom that
-- arrived (storage_date) on or after 2021-01-01 has non-EU origin. EU rules
-- applied to the UK until the end of the transition period, 2020-12-31.
--
-- Assumption: every other country in the data is an EU member state. An
-- institute in e.g. Switzerland or Norway would wrongly get FALSE; such a
-- country would need its own rule.
--
-- NULL handling (three-valued logic of the boolean expression):
--   UK, date unknown              -> NULL (cannot be decided)
--   country unknown, from 2021    -> NULL (cannot be decided)
--   any other known country       -> FALSE
-- LEFT JOIN: sample.institute_id is nullable; such samples are kept, with
-- an unknown country.

CREATE OR REPLACE VIEW biobank.v_sample_origin AS
SELECT
    s.tube_barcode_id,
    s.institute_id,
    i.institute_country,
    s.storage_date,
    (
        i.institute_country = 'United Kingdom'
        AND s.storage_date >= DATE '2021-01-01'
    ) AS non_eu_origin
FROM biobank.sample s
LEFT JOIN biobank.institute i
    ON i.institute_id = s.institute_id;


-- ============================================================================
-- 2. CITES LISTING
-- ============================================================================
-- Flags samples of species listed in CITES Appendix I, II or III.
-- cites_appendix NULL = not listed (CHECK constraint allows only I/II/III).
--
-- The flag says that the species is listed, not that a permit is required:
-- whether documents are needed also depends on e.g. whether the sample
-- crosses a border. Hence the name cites_listed.
--
-- Plain JOIN: sample.species_id is NOT NULL with a foreign key, so every
-- sample has exactly one species.

CREATE OR REPLACE VIEW biobank.v_cites_listing AS
SELECT
    sa.tube_barcode_id,
    sa.animal_id,
    sa.species_id,
    sp.latin_name,
    sp.cites_appendix,
    (sp.cites_appendix IS NOT NULL) AS cites_listed
FROM biobank.sample sa
JOIN biobank.species sp
    ON sp.species_id = sa.species_id;


-- ============================================================================
-- 3. MTA COVERAGE
-- ============================================================================
-- Status per sample:
--   no_mta                        no MTA received: a compliance gap, not a
--                                 data error (design decisions 2.11)
--   general_timing_unknown        general MTA, but a date is missing
--   general_signed_after_arrival  general MTA signed after the sample
--                                 arrived: it does not cover the sample
--   valid                         donation or loan MTA, or a general MTA
--                                 signed on or before arrival
--
-- Not checked here: that the MTA belongs to the sample's institute. The
-- composite foreign key (mta_id, institute_id) in 01 already guarantees it.
-- Every non-NULL mta_id has a matching MTA (foreign key), and mta_type is
-- NOT NULL, so the CASE needs no fallback for an unknown type.

CREATE OR REPLACE VIEW biobank.v_mta_coverage AS
SELECT
    s.tube_barcode_id,
    s.mta_id,
    m.mta_type,
    m.date_signed,
    s.storage_date,
    CASE
        WHEN s.mta_id IS NULL
            THEN 'no_mta'
        WHEN m.mta_type = 'general'
             AND (m.date_signed IS NULL OR s.storage_date IS NULL)
            THEN 'general_timing_unknown'
        WHEN m.mta_type = 'general'
             AND m.date_signed > s.storage_date
            THEN 'general_signed_after_arrival'
        ELSE 'valid'
    END AS mta_status
FROM biobank.sample s
LEFT JOIN biobank.mta m
    ON m.mta_id = s.mta_id;


-- ============================================================================
-- 4. ANIMALS SAMPLED AT MORE THAN ONE INSTITUTE (analysis, not a check)
-- ============================================================================
-- Lists animals with samples from at least two institutes: evidence of a
-- transfer between institutes.
--
-- This is not a complete list of transfers: an animal that moved and was
-- sampled only at its new institute does not appear.

CREATE OR REPLACE VIEW biobank.v_animals_multi_institute AS
SELECT
    s.animal_id,
    COUNT(DISTINCT s.institute_id)                                AS n_institutes,
    STRING_AGG(DISTINCT s.institute_id, ', ' ORDER BY s.institute_id) AS institutes
FROM biobank.sample s
WHERE s.animal_id IS NOT NULL
GROUP BY s.animal_id
HAVING COUNT(DISTINCT s.institute_id) > 1;


-- ============================================================================
-- 5. REPORT
-- Expected results below are for seed 422.
-- ============================================================================

-- 5a. Origin per country.
-- Expected: TRUE only for the United Kingdom (502 samples); no NULL rows.
SELECT
    institute_country,
    non_eu_origin,
    COUNT(*) AS n_samples
FROM biobank.v_sample_origin
GROUP BY institute_country, non_eu_origin
ORDER BY institute_country, non_eu_origin;

-- 5b. CITES listing.
-- Expected: I 5,874 | II 1,560 | not listed 461.
SELECT
    cites_appendix,
    cites_listed,
    COUNT(*) AS n_samples
FROM biobank.v_cites_listing
GROUP BY cites_appendix, cites_listed
ORDER BY cites_appendix, cites_listed;

-- 5c. MTA coverage.
-- Expected: donation valid 5,709 | general valid 938 | no_mta 1,248;
-- no general_signed_after_arrival (the generator never applies a general
-- MTA retroactively).
SELECT
    mta_type,
    mta_status,
    COUNT(*) AS n_samples
FROM biobank.v_mta_coverage
GROUP BY mta_type, mta_status
ORDER BY mta_type, mta_status;

-- 5d. Animals sampled at more than one institute.
-- Expected: 52.
SELECT COUNT(*) AS n_animals
FROM biobank.v_animals_multi_institute;

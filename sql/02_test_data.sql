
-- ============================================================
-- sql/02_test_data.sql
-- Invented test data for the biobank schema
-- ============================================================

SET search_path TO biobank;

-- ------------------------------------------------------------
-- PART A: VALID DATA
-- Insert parent/reference tables before dependent tables
-- ------------------------------------------------------------

-- 1. Species: one with a CITES appendix, one without
INSERT INTO species (
    species_id, latin_name, common_name, cites_appendix,
    taxon_order, genus, family
)
VALUES
    ('SP001', 'Panthera tigris', 'Tiger', 'I',
     'Carnivora', 'Panthera', 'Felidae'),
    ('SP002', 'Vulpes vulpes', 'Red fox', NULL,
     'Carnivora', 'Vulpes', 'Canidae');

-- 2. Institutes
INSERT INTO institute (
    institute_id, institute_name, institute_country, eaza
)
VALUES
    ('INS001', 'Northbridge Wildlife Centre', 'Belgium', TRUE),
    ('INS002', 'Silverleaf Conservation Lab', 'Netherlands', FALSE);

-- 3. Tissue types
INSERT INTO tissue_type (
    tissue_type, unit_of_measurement, preservation_method
)
VALUES
    ('blood', 'ml', 'Frozen at -80C'),
    ('skin', 'mg', 'Stored in ethanol');

-- 4. Box
INSERT INTO box (
    box_barcode_id, capacity, shelf_id, drawer_id,
    rack_id, freezer_id
)
VALUES
    ('BOX001', 100, 'SH01', 'DR01', 'RK01', 'FZ01');

-- 5. Animals: three animals across the two species
INSERT INTO animal (
    animal_id, species_id, zims_id, birth_date, sex
)
VALUES
    ('AN001', 'SP001', 'ZIMS-TEST-1001', '2018-04-12', 'F'),
    ('AN002', 'SP001', 'ZIMS-TEST-1002', '2020-09-03', 'M'),
    ('AN003', 'SP002', 'ZIMS-TEST-2001', '2021-02-17', 'F');

-- 6. MTAs: one donation and one general
INSERT INTO mta (
    mta_id, mta_type, institute_id, date_signed, valid_until
)
VALUES
    ('MTA001', 'donation', 'INS001', '2024-01-15', NULL),
    ('MTA002', 'general',  'INS002', '2025-06-01', '2030-06-01');

-- 7. Samples: five samples, including one unknown individual
INSERT INTO sample (
    tube_barcode_id, box_barcode_id, grid_position,
    storage_date, animal_id, species_id, tissue_type,
    amount, sampling_date, institute_id, mta_id, comments
)
VALUES
    ('TUBE001', 'BOX001', 'A01', '2024-02-10',
     'AN001', 'SP001', 'blood', 2.5, '2024-02-08',
     'INS001', 'MTA001', 'Invented sample 1'),
    ('TUBE002', 'BOX001', 'A02', '2024-02-10',
     'AN001', 'SP001', 'skin', 150, '2024-02-08',
     'INS001', 'MTA001', 'Invented sample 2'),
    ('TUBE003', 'BOX001', 'A03', '2024-03-20',
     'AN002', 'SP001', 'blood', 1.8, '2024-03-18',
     'INS002', 'MTA002', 'Invented sample 3'),
    ('TUBE004', 'BOX001', 'A04', '2024-04-05',
     'AN003', 'SP002', 'skin', 120, '2024-04-02',
     'INS002', 'MTA002', 'Invented sample 4'),
    ('TUBE005', 'BOX001', 'A05', '2024-05-12',
     NULL, 'SP002', 'blood', 3.0, '2024-05-10',
     'INS001', 'MTA001', 'Individual unknown');


-- ------------------------------------------------------------
-- PART B: INTENTIONAL FAILURES
-- Predict the error before running each statement.
-- Run these statements individually.
-- ------------------------------------------------------------

-- FAILURE 1: Duplicate box position.
-- Expected: unique constraint violation on
-- uq_sample_box_position.

INSERT INTO sample (
    tube_barcode_id, box_barcode_id, grid_position,
    animal_id, species_id, tissue_type
)
VALUES (
    'TUBE006', 'BOX001', 'A01',
    'AN001', 'SP001', 'blood'
);


-- FAILURE 2: Box does not exist.
-- Expected: foreign key violation on box_barcode_id.

INSERT INTO sample (
    tube_barcode_id, box_barcode_id, grid_position,
    animal_id, species_id, tissue_type
)
VALUES (
    'TUBE007', 'BOX999', 'B01',
    'AN001', 'SP001', 'blood'
);


-- FAILURE 3: Species is missing (NULL).
-- Expected: NOT NULL constraint violation on species_id.

INSERT INTO sample (
    tube_barcode_id, box_barcode_id, grid_position,
    animal_id, species_id, tissue_type
)
VALUES (
    'TUBE008', 'BOX001', 'B01',
    'AN001', NULL, 'blood'
);


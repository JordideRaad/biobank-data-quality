-- Reference schema + synthetic test data for the model exercise (PostgreSQL)
-- Run the whole script with Alt+X. Safe to re-run.


-- 1. Create schema
DROP SCHEMA IF EXISTS biobank CASCADE;
CREATE SCHEMA biobank;
SET search_path TO biobank;

-- 2. Reference tables without dependencies

CREATE TABLE species (
    species_id       TEXT PRIMARY KEY,
    latin_name       TEXT NOT NULL UNIQUE,
    common_name      TEXT,
    cites_appendix   TEXT 
    	CONSTRAINT chk_cites_appendix
        CHECK (cites_appendix IN ('I', 'II', 'III')), 
    taxon_order      TEXT,
    genus            TEXT,
    family           TEXT
);

CREATE TABLE institute (
    institute_id       TEXT PRIMARY KEY,
    institute_name     TEXT NOT NULL UNIQUE,
    institute_country  TEXT,
    eaza               BOOLEAN
);

CREATE TABLE tissue_type (
    tissue_type           TEXT PRIMARY KEY,
    unit_of_measurement   TEXT NOT NULL,
    preservation_method   TEXT
);

-- 3. Tables depending on reference tables

CREATE TABLE animal (
    animal_id    TEXT PRIMARY KEY,
    species_id   TEXT NOT NULL REFERENCES species(species_id),
    zims_id      TEXT UNIQUE,
    birth_date   DATE,
    sex          TEXT CONSTRAINT chk_animal_sex CHECK (sex IN ('M', 'F', 'U'))
);

CREATE TABLE box (
    box_barcode_id  TEXT PRIMARY KEY,
    capacity        INTEGER CONSTRAINT chk_box_capacity CHECK (capacity IN (81, 100)),
    shelf_id        TEXT NOT NULL,
    drawer_id       TEXT NOT NULL,
    rack_id         TEXT NOT NULL,
    freezer_id      TEXT NOT NULL
);

CREATE TABLE mta (
    mta_id        TEXT PRIMARY KEY,
    mta_type      TEXT NOT NULL CONSTRAINT chk_mta_type CHECK (mta_type IN ('general', 'donation', 'loan')),
    institute_id  TEXT NOT NULL REFERENCES institute(institute_id),
    date_signed   DATE,
    valid_until   DATE
);

-- 4. Sample table: depends on box, animal, species,
--    tissue_type, institute, and mta

CREATE TABLE sample (
    tube_barcode_id  TEXT PRIMARY KEY,
    box_barcode_id   TEXT NOT NULL REFERENCES box(box_barcode_id),
    grid_position    TEXT NOT NULL,
    storage_date     DATE,
    animal_id        TEXT REFERENCES animal(animal_id),
    species_id       TEXT NOT NULL REFERENCES species(species_id),
    tissue_type      TEXT NOT NULL REFERENCES tissue_type(tissue_type),
    amount           NUMERIC CONSTRAINT chk_sample_amount CHECK (amount > 0),
    sampling_date    DATE,
    institute_id     TEXT REFERENCES institute(institute_id),
    mta_id           TEXT REFERENCES mta(mta_id),
    comments         TEXT,

    CONSTRAINT uq_sample_box_position UNIQUE (box_barcode_id, grid_position),
    CONSTRAINT chk_sample_dates CHECK (sampling_date <= storage_date)
);
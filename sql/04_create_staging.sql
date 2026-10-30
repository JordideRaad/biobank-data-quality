-- Staging: raw data as delivered. All TEXT, no constraints, so every row loads

DROP SCHEMA IF EXISTS staging CASCADE;
CREATE SCHEMA staging;
SET search_path TO staging;

CREATE TABLE species (
    species_id       TEXT,
    latin_name       TEXT,
    common_name      TEXT,
    cites_appendix   TEXT, 
    taxon_order      TEXT,
    genus            TEXT,
    family           TEXT
);

CREATE TABLE institute (
    institute_id       TEXT,
    institute_name     TEXT,
    institute_country  TEXT,
    eaza               TEXT
);

CREATE TABLE tissue_type (
    tissue_type           TEXT,
    unit_of_measurement   TEXT,
    preservation_method   TEXT
);

CREATE TABLE animal (
    animal_id    TEXT,
    species_id   TEXT,
    zims_id      TEXT,
    birth_date   TEXT,
    sex          TEXT
);

CREATE TABLE box (
    box_barcode_id  TEXT,
    capacity        TEXT,
    shelf_id        TEXT,
    drawer_id       TEXT,
    rack_id         TEXT,
    freezer_id      TEXT  
);

CREATE TABLE mta (
    mta_id        TEXT,
    mta_type      TEXT,
    institute_id  TEXT,
    date_signed   TEXT,
    valid_until   TEXT
);

CREATE TABLE sample (
    tube_barcode_id  TEXT,
    box_barcode_id   TEXT,
    grid_position    TEXT,
    storage_date     TEXT,
    animal_id        TEXT,
    species_id       TEXT,
    tissue_type      TEXT,
    amount           TEXT,
    sampling_date    TEXT,
    institute_id     TEXT,
    mta_id           TEXT,
    comments         TEXT
);

CREATE TABLE error_log (
    table_name   TEXT,
    record_id    TEXT,
    column_name  TEXT,
    error_type   TEXT,
    original     TEXT,
    corrupted    TEXT
);
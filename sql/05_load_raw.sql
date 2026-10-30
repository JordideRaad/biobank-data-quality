SET search_path TO staging;

\copy species FROM 'data/raw/species.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\copy institute FROM 'data/raw/institute.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\copy tissue_type FROM 'data/raw/tissue_type.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\copy animal FROM 'data/raw/animal.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\copy box FROM 'data/raw/box.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\copy mta FROM 'data/raw/mta.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\copy sample FROM 'data/raw/sample.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\copy error_log FROM 'data/logs/error_log.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')

SELECT 'species' AS table_name, COUNT(*) AS n_rows FROM species
UNION ALL
SELECT 'institute', COUNT(*) FROM institute
UNION ALL
SELECT 'tissue_type', COUNT(*) FROM tissue_type
UNION ALL
SELECT 'animal', COUNT(*) FROM animal
UNION ALL
SELECT 'box', COUNT(*) FROM box
UNION ALL
SELECT 'mta', COUNT(*) FROM mta
UNION ALL
SELECT 'sample', COUNT(*) FROM sample
UNION ALL
SELECT 'error_log', COUNT(*) FROM error_log;

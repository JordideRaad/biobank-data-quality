-- importing simulated biobank data into the biobank scheme created via "01_create_schema.sql"
SET search_path TO biobank;

\copy species FROM 'data/clean/species.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\copy institute FROM 'data/clean/institute.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\copy tissue_type FROM 'data/clean/tissue_type.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\copy animal FROM 'data/clean/animal.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\copy box FROM 'data/clean/box.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\copy mta FROM 'data/clean/mta.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\copy sample FROM 'data/clean/sample.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')

-- check whether each table contains the expected number of rows from the python generator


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
SELECT 'sample', COUNT(*) FROM sample;




-- importing simulated biobank data into the biobank scheme created via "01_create_schema.sql"

\copy biobank.species FROM 'data/clean/species.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\copy biobank.institute FROM 'data/clean/institute.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\copy biobank.tissue_type FROM 'data/clean/tissue_type.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\copy biobank.animal FROM 'data/clean/animal.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\copy biobank.box FROM 'data/clean/box.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\copy biobank.mta FROM 'data/clean/mta.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\copy biobank.sample FROM 'data/clean/sample.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')


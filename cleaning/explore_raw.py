import pandas as pd
from pathlib import Path
DATA_DIR = Path(__file__).resolve().parent.parent / "data"


# 1. Read the file: every column as text, like staging
samples = pd.read_csv(DATA_DIR / "raw" / "sample.csv", dtype=str)

# 2. Look at it
print(samples.shape)            # (number of rows, number of columns)
print(samples.head())           # first 5 rows

# 3. Missing values per column, like COUNT(*) - COUNT(col) in SQL
print(samples.isna().sum())

# 4. Frequency of tissue types, like GROUP BY + COUNT
print(samples["tissue_type"].value_counts())

# 5. Filter, like WHERE
blood = samples[samples["tissue_type"] == "blood"]





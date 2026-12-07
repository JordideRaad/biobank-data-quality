import pandas as pd
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# Free-text synonyms -> controlled term. Applied after lowercasing and stripping.
# 'edta blood' maps to 'blood': the controlled term 'blood' already implies EDTA preservation.
TISSUE_SYNONYMS = {
    "whole blood": "blood",
    "edta blood": "blood",
}

samples = pd.read_csv(DATA_DIR / "raw" / "sample.csv", dtype=str)
tissue_types = pd.read_csv(DATA_DIR / "raw" / "tissue_type.csv", dtype=str)
valid_terms = set(tissue_types["tissue_type"])

# Clean: case and spaces first, then synonyms
samples["tissue_type_clean"] = (
    samples["tissue_type"]
    .str.lower()
    .str.strip()
    .replace(TISSUE_SYNONYMS)
)

# What changed (missing values are not counted as changes)
changed = samples["tissue_type"].ne(samples["tissue_type_clean"]) & samples["tissue_type"].notna()
print(f"Changed: {changed.sum()}")

# What is still not in the controlled vocabulary: inspect, don't guess
invalid = samples["tissue_type_clean"].notna() & ~samples["tissue_type_clean"].isin(valid_terms)
print(f"Invalid after cleaning: {invalid.sum()}")
if invalid.any():
    print(samples.loc[invalid, "tissue_type_clean"].value_counts())

import pandas as pd
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# 1. Read both files as text
samples = pd.read_csv(DATA_DIR / "raw" / "sample.csv", dtype=str)
institute = pd.read_csv(DATA_DIR / "raw" / "institute.csv", dtype=str)

# 2. Find institute IDs in samples that don't exist in institute.csv
invalid = (
    samples["institute_id"].notna()
    & ~samples["institute_id"].isin(institute["institute_id"])
)

# 3. Print invalid IDs with delimiters and their frequencies
print("Invalid institute IDs:")

print(
    ("'" + samples.loc[invalid, "institute_id"] + "'")
    .value_counts()
)

# 4. Print the complete institute table
print("\nInstitute reference table:")
print(institute.to_string(index=False))

# 5. Build institute name + institute ID lookup dictionary
name_to_id = dict(
    zip(
        institute["institute_name"].str.strip().str.lower(),
        institute["institute_id"].str.strip().str.upper()
    )
)

# 6. first two error groups
normalized = (
    samples["institute_id"]
    .str.strip()
    .str.upper()
)

# 7. Check which normalized values are valid institute IDs
valid_ids = normalized.isin(institute["institute_id"])

# 8. Look up original values in the institute name + institute ID lookup dictionary
name_lookup = (
    samples["institute_id"]
    .str.strip()
    .str.lower()
    .map(name_to_id)
)

# 9. Create cleaned institute ID
samples["institute_id_clean"] = normalized.where(
    valid_ids,
    name_lookup
)

# 10. Assign a fix category
original = samples["institute_id"]

samples["institute_fix"] = "review"   # default: anything not matched below
samples.loc[valid_ids & (normalized == original), "institute_fix"] = "valid"
samples.loc[valid_ids & (normalized != original), "institute_fix"] = "case/space"
samples.loc[~valid_ids & name_lookup.notna(), "institute_fix"] = "name"

# 11. Print cleaning summary
print("\nCleaning summary:")
print(samples["institute_fix"].value_counts())

# 12. Print values requiring manual review
print("\nInstitute IDs requiring review:")
print(
    samples.loc[
        samples["institute_fix"] == "review",
        "institute_id"
    ].value_counts()
)

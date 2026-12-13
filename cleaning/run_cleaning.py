"""
Run all cleaning steps and relationship checks in order, and save the result.

1. Cleaning (fixes what is unambiguous, labels every value):
       sample: tissue type and amount (clean_amount, which cleans the tissue
               type itself because it needs the controlled unit), institute ID,
               tube barcode, species (recovered from the animal where missing)
       animal: ZIMS ID
2. Relationship checks on the cleaned sample table (check_relations): flags
   problems that cleaning cannot fix. They run after cleaning, because the
   MTA check compares against the cleaned institute ID.

Every table gets two summary columns:
    fix_review  at least one value could not be fixed (a *_fix column is 'review')
    quarantine  at least one relationship check failed (a flag is True)

A missing sampling date is reported for completeness, but is neither a fix
nor a quarantine reason: the sample is still usable.

Output, per table, in data/processed/:
    <table>_cleaned.csv  the full table: original, clean, fix, reason and flag
                         columns, so every value can be traced
    <table>_review.csv   only the rows with fix_review or quarantine: the list
                         a human must look at

Run from the repository root:
    python cleaning/run_cleaning.py
"""

from pathlib import Path

import pandas as pd

from check_relations import QUARANTINE_FLAGS, check_relations
from clean_amount import clean_amount
from clean_barcode import clean_barcode
from clean_institute import clean_institute
from clean_species import clean_species
from clean_zims import clean_zims_id

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# Per table: columns with a fix label, and True/False quarantine flags
FIX_COLUMNS = {
    "sample": ["tissue_fix", "amount_fix", "institute_fix", "barcode_fix", "species_fix"],
    "animal": ["zims_fix"],
}
QUARANTINE_COLUMNS = {
    "sample": QUARANTINE_FLAGS,
    "animal": [],
}


def main():
    raw = DATA_DIR / "raw"
    samples = pd.read_csv(raw / "sample.csv", dtype=str)
    tissue_types = pd.read_csv(raw / "tissue_type.csv", dtype=str)
    institutes = pd.read_csv(raw / "institute.csv", dtype=str)
    animal = pd.read_csv(raw / "animal.csv", dtype=str)
    box = pd.read_csv(raw / "box.csv", dtype=str)
    mta = pd.read_csv(raw / "mta.csv", dtype=str)

    # 1. Cleaning: each step adds its columns to a new copy
    samples = clean_amount(samples, tissue_types)   # includes clean_tissue
    samples = clean_institute(samples, institutes)
    samples = clean_barcode(samples)
    samples = clean_species(samples, animal)
    animal = clean_zims_id(animal)

    # 2. Relationship checks, on the cleaned sample table
    samples = check_relations(samples, box, animal, mta)

    tables = {"sample": samples, "animal": animal}

    processed = DATA_DIR / "processed"
    processed.mkdir(parents=True, exist_ok=True)
    rows_written = {}

    print("Cleaning and check summary")
    for table_name, table in tables.items():
        fix_columns = FIX_COLUMNS[table_name]
        quarantine_columns = QUARANTINE_COLUMNS[table_name]

        # Counts per fix column
        for column in fix_columns:
            print(f"\n{table_name}.{column} ({len(table)} rows):")
            print(table[column].value_counts().to_string())

        # Two reasons for review: a value that could not be fixed,
        # or a relationship that does not hold
        table["fix_review"] = (table[fix_columns] == "review").any(axis=1)
        table["quarantine"] = table[quarantine_columns].any(axis=1)
        review = table[table["fix_review"] | table["quarantine"]]

        if quarantine_columns:
            print(f"\n{table_name} quarantine flags (rows flagged):")
            print(table[quarantine_columns].sum().to_string())

        print(f"\n{table_name}: {table['fix_review'].sum()} fix review, "
              f"{table['quarantine'].sum()} quarantine, {len(review)} rows to review")

        outputs = {f"{table_name}_cleaned.csv": table, f"{table_name}_review.csv": review}
        for file_name, df in outputs.items():
            df.to_csv(processed / file_name, index=False)
            rows_written[file_name] = len(df)

    print(f"\nSamples without a sampling date (completeness only): "
          f"{samples['sampling_date_missing'].sum()}")

    print(f"\nRows written to {processed}:")
    for file_name, n_rows in rows_written.items():
        print(f"  {file_name:<20} {n_rows:>5}")


if __name__ == "__main__":
    main()

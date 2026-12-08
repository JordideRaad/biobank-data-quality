"""
Run all cleaning steps in order and print one summary.

The sample table passes through the steps one after another; each step
returns a new copy with its own columns added, which goes into the next step.
clean_amount cleans the tissue type itself (it needs the controlled unit),
so clean_tissue is not called separately. The animal table is cleaned with
clean_zims_id.

Output, per table, in data/processed/:
    <table>_cleaned.csv  the full table: original, clean, fix and reason
                         columns, so every value can be traced
    <table>_review.csv   only the rows with at least one fix column set to
                         'review': the list a human must look at

Run from the repository root:
    python cleaning/run_cleaning.py
"""

from pathlib import Path

import pandas as pd

from clean_amount import clean_amount
from clean_barcode import clean_barcode
from clean_institute import clean_institute
from clean_zims import clean_zims_id

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# Fix columns to summarise, per table
FIX_COLUMNS = {
    "sample": ["tissue_fix", "amount_fix", "institute_fix", "barcode_fix"],
    "animal": ["zims_fix"],
}


def main():
    raw = DATA_DIR / "raw"
    samples = pd.read_csv(raw / "sample.csv", dtype=str)
    tissue_types = pd.read_csv(raw / "tissue_type.csv", dtype=str)
    institutes = pd.read_csv(raw / "institute.csv", dtype=str)
    animal = pd.read_csv(raw / "animal.csv", dtype=str)

    # Sample table: each step adds its columns to a new copy
    samples = clean_amount(samples, tissue_types)   # includes clean_tissue
    samples = clean_institute(samples, institutes)
    samples = clean_barcode(samples)

    # Animal table
    animal = clean_zims_id(animal)

    tables = {"sample": samples, "animal": animal}

    processed = DATA_DIR / "processed"
    processed.mkdir(parents=True, exist_ok=True)
    rows_written = {}

    print("Cleaning summary")
    for table_name, columns in FIX_COLUMNS.items():
        table = tables[table_name]
        for column in columns:
            print(f"\n{table_name}.{column} ({len(table)} rows):")
            print(table[column].value_counts().to_string())

        # Full table for traceability; review rows (any fix column) as quarantine list
        review = table[(table[columns] == "review").any(axis=1)]
        outputs = {f"{table_name}_cleaned.csv": table, f"{table_name}_review.csv": review}
        for file_name, df in outputs.items():
            df.to_csv(processed / file_name, index=False)
            rows_written[file_name] = len(df)

    print(f"\nRows written to {processed}:")
    for file_name, n_rows in rows_written.items():
        print(f"  {file_name:<20} {n_rows:>5}")


if __name__ == "__main__":
    main()

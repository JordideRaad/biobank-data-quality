"""
Clean the institute_id column of the raw sample table.

Raw institute IDs mix notations ('lanz', 'LANZ ', 'Tiergarten Lanzig', 'LAN').
This script rewrites every value to an ID from institute.csv, and records how
each value was handled in the column institute_fix:

    valid        already a known institute ID
    reformatted  case or spacing fixed (e.g. 'lanz' -> LANZ)
    name         full institute name looked up in institute.csv
                 (e.g. 'Tiergarten Lanzig' -> LANZ)
    review       no clean value is given; the reason is stored in
                 institute_review_reason:
                     unknown_institute  not a known ID or name, also after
                                        fixing case and spacing (e.g. 'LAN':
                                        a truncated ID is not completed, as
                                        it could match more than one institute)

Run from the repository root:
    python cleaning/clean_institute.py
"""

from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def clean_institute(samples, institutes):
    """Return a copy of samples with institute_id_clean, institute_fix and
    institute_review_reason added."""
    df = samples.copy()
    valid_ids = set(institutes["institute_id"])

    # Lookup table: institute name (lowercase, stripped) -> institute ID
    name_to_id = dict(zip(institutes["institute_name"].str.lower().str.strip(),
                          institutes["institute_id"]))

    # Two ways to recover an ID: fix case and spaces, or look up the full name
    reformatted = df["institute_id"].str.upper().str.strip()
    from_name = df["institute_id"].str.lower().str.strip().map(name_to_id)

    is_valid = df["institute_id"].isin(valid_ids)
    is_reformatted = ~is_valid & reformatted.isin(valid_ids)
    is_name = ~is_valid & ~is_reformatted & from_name.notna()

    # Label each row; the conditions do not overlap, everything else stays 'review'
    df["institute_fix"] = "review"
    df.loc[is_valid, "institute_fix"] = "valid"
    df.loc[is_reformatted, "institute_fix"] = "reformatted"
    df.loc[is_name, "institute_fix"] = "name"

    # Reason for review; empty for rows that were cleaned
    review = df["institute_fix"] == "review"
    df["institute_review_reason"] = pd.NA
    df.loc[review, "institute_review_reason"] = "unknown_institute"

    # Clean value: known institute ID; none for rows under review
    df["institute_id_clean"] = reformatted.where(~is_name, from_name).where(~review)
    return df


def main():
    samples = pd.read_csv(DATA_DIR / "raw" / "sample.csv", dtype=str)
    institutes = pd.read_csv(DATA_DIR / "raw" / "institute.csv", dtype=str)

    cleaned = clean_institute(samples, institutes)

    print("Institute cleaning summary:")
    print(cleaned["institute_fix"].value_counts().to_string())

    print("\nChanges made:")
    changed = cleaned["institute_fix"].isin(["reformatted", "name"])
    print(("'" + cleaned.loc[changed, "institute_id"] + "'")
          .to_frame()
          .join(cleaned[["institute_id_clean", "institute_fix"]])
          .groupby(["institute_id", "institute_id_clean", "institute_fix"])
          .size()
          .to_string())

    review = cleaned["institute_fix"] == "review"
    if review.any():
        print("\nInstitute IDs requiring review:")
        print(cleaned.loc[review, "institute_id"].value_counts(dropna=False).to_string())


if __name__ == "__main__":
    main()

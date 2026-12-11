"""
Clean the tissue_type column of the raw sample table.

Raw tissue types mix case and free-text synonyms ('Liver', 'SERUM',
'Whole blood', 'EDTA Blood'). This script rewrites every value to a term from
the controlled vocabulary in tissue_type.csv, and records how each value was
handled in the column tissue_fix:

    valid        already a controlled term
    reformatted  case or spacing fixed (e.g. 'LIVER' -> liver)
    synonym      mapped to a controlled term via TISSUE_SYNONYMS
                 (e.g. 'Whole blood' -> blood)
    review       no clean value is given; the reason is stored in
                 tissue_review_reason:
                     not_in_vocabulary  not a controlled term, also after
                                        fixing case, spacing and synonyms

Run from the repository root:
    python cleaning/clean_tissue.py
"""

from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

print(f"clean_tissue.py: __name__ is {__name__}")

# Free-text synonyms -> controlled term. Applied after lowercasing and stripping.
# 'edta blood' maps to 'blood': the controlled term 'blood' already implies EDTA preservation.
TISSUE_SYNONYMS = {
    "whole blood": "blood",
    "edta blood": "blood",
}


def clean_tissue(samples, tissue_types):
    """Return a copy of samples with tissue_type_clean, tissue_fix and
    tissue_review_reason added."""
    df = samples.copy()
    valid_terms = set(tissue_types["tissue_type"])

    # Clean in two steps: case and spaces first, then synonyms
    reformatted = df["tissue_type"].str.lower().str.strip()
    mapped = reformatted.replace(TISSUE_SYNONYMS)

    is_valid = df["tissue_type"].isin(valid_terms)
    in_vocabulary = mapped.isin(valid_terms)
    is_synonym = reformatted.isin(TISSUE_SYNONYMS.keys())

    # Label each row; the conditions do not overlap, everything else stays 'review'
    df["tissue_fix"] = "review"
    df.loc[is_valid, "tissue_fix"] = "valid"
    df.loc[~is_valid & in_vocabulary & ~is_synonym, "tissue_fix"] = "reformatted"
    df.loc[in_vocabulary & is_synonym, "tissue_fix"] = "synonym"

    # Reason for review; empty for rows that were cleaned
    df["tissue_review_reason"] = pd.NA
    df.loc[~in_vocabulary, "tissue_review_reason"] = "not_in_vocabulary"

    # Clean value: controlled term; none for rows under review
    df["tissue_type_clean"] = mapped.where(df["tissue_fix"] != "review")
    return df


def main():
    samples = pd.read_csv(DATA_DIR / "raw" / "sample.csv", dtype=str)
    tissue_types = pd.read_csv(DATA_DIR / "raw" / "tissue_type.csv", dtype=str)

    cleaned = clean_tissue(samples, tissue_types)

    print("Tissue type cleaning summary:")
    print(cleaned["tissue_fix"].value_counts().to_string())

    print("\nChanges made:")
    changed = cleaned["tissue_fix"].isin(["reformatted", "synonym"])
    print(cleaned.loc[changed]
          .groupby(["tissue_type", "tissue_type_clean", "tissue_fix"])
          .size()
          .to_string())

    review = cleaned["tissue_fix"] == "review"
    if review.any():
        print("\nTissue types requiring review:")
        print(cleaned.loc[review, "tissue_type"].value_counts(dropna=False).to_string())


if __name__ == "__main__":
    main()

"""
Compare the cleaned sample table with the true values from the generator.

The cleaned table (data/processed/sample_cleaned.csv) is matched to the true
table (data/clean/sample.csv) on the cleaned barcode. Per column, each row gets
a result label:

    not_compared    no truth row found (the barcode had no clean value)
    no_clean_value  the cleaning deliberately gave no value (review)
    correct         clean value equals the true value
    wrong           clean value differs from the true value

Run from the repository root, after run_cleaning.py:
    python cleaning/compare_truth.py
"""

from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# The truth table's barcode after the merge; missing when no truth row was found
TRUTH_KEY = "tube_barcode_id_true"


def compare(merged, column):
    #Return a result label per row, comparing <column>_clean with <column>_true
    clean = merged[f"{column}_clean"]
    true = merged[f"{column}_true"]
    has_truth = merged[TRUTH_KEY].notna()

    # Label each row; the last label set wins
    result = pd.Series("wrong", index=merged.index)
    result.loc[clean.isna()] = "no_clean_value"
    result.loc[clean == true] = "correct"
    # Set last, so it overrules: without a truth row there is nothing to compare
    result.loc[~has_truth] = "not_compared"
    return result


def main():
    truth = pd.read_csv(DATA_DIR / "clean" / "sample.csv", dtype=str)
    processed = pd.read_csv(DATA_DIR / "processed" / "sample_cleaned.csv", dtype=str)

    merged = processed.merge(truth, left_on="tube_barcode_id_clean",
                             right_on="tube_barcode_id", how="left",
                             suffixes=("", "_true"))

    for col in ["amount_clean", "amount_true"]:
        merged[col] = pd.to_numeric(merged[col])

    merged["tissue_result"] = compare(merged, "tissue_type")
    merged["amount_result"] = compare(merged, "amount")
    merged["species_result"] = compare(merged, "species_id")
    merged["institute_result"] = compare(merged, "institute_id")

    print("Tissue type:")
    print(pd.crosstab(merged["tissue_fix"], merged["tissue_result"]))
    print("Amount:")
    print(pd.crosstab(merged["amount_fix"], merged["amount_result"]))
    print("\nSpecies:")
    print(pd.crosstab(merged["species_fix"], merged["species_result"]))
    print("\nInstitute:")
    print(pd.crosstab(merged["institute_fix"], merged["institute_result"]))

    wrong = (merged[["tissue_result", "species_result", "institute_result", "amount_result"]] == "wrong").any(axis=1)
    if wrong.any():
        print("\nRows with a wrong clean value:")
        print(merged.loc[wrong, ["tube_barcode_id_clean",
                                 "tissue_type_clean", "tissue_type_true",
                                 "amount_clean", "amount_true",
                                 "species_id_clean", "species_id_true",
                                 "institute_id_clean", "institute_id_true"]]
              .to_string(index=False))

    in_quarantine = merged["quarantine"] == "True"
    in_fix_review = merged["fix_review"] == "True"
    missed = wrong & ~in_quarantine & ~in_fix_review
    print(f"\nWrong and not caught (not in quarantine, not in fix_review): {missed.sum()}")


if __name__ == "__main__":
    main()

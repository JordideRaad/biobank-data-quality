"""
Clean the amount column of the raw sample table.

Raw amounts mix notations ('1,7 g', '1400µl', '350 mg'). This script converts
every amount to a plain number in the controlled unit of its tissue type
(ml for blood and serum, mg for muscle and liver), and records how each
value was handled in the column amount_fix:

    valid         no unit; already a plain number in the controlled unit
    unit_removed  unit equals the controlled unit (e.g. '350 mg' on liver)
    converted     unit converted to the controlled unit (e.g. '1400µl' -> 1.4 ml)
    review        no clean value is given; the reason is stored in
                  amount_review_reason (checked in this order, one per row):
                      unknown_tissue  tissue went to review, so there is no
                                      controlled unit to compare against
                      unreadable      the amount does not parse as a number
                      unknown_unit    the unit is not in UNIT_CONVERSION
                      wrong_family    unit from the wrong family
                                      (e.g. a mass on a blood sample)

Run from the repository root:
    python cleaning/clean_amount.py
"""

from pathlib import Path

import pandas as pd

from clean_tissue import clean_tissue

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# Unit -> family and factor to the controlled unit of that family
# (ml for volume, mg for mass). Both µ (micro sign) and μ (Greek mu) occur.
UNIT_CONVERSION = {
    "ml": {"factor": 1,     "family": "volume"},
    "ul": {"factor": 0.001, "family": "volume"},
    "µl": {"factor": 0.001, "family": "volume"},
    "μl": {"factor": 0.001, "family": "volume"},
    "l":  {"factor": 1000,  "family": "volume"},
    "mg": {"factor": 1,     "family": "mass"},
    "g":  {"factor": 1000,  "family": "mass"},
    "gr": {"factor": 1000,  "family": "mass"},
}

# Number (digits, dots, commas), optional spaces, optional unit.
# A comma is read as a decimal separator (European notation).
AMOUNT_PATTERN = r"^\s*([\d.,]+)\s*([^\d\s.,]*)\s*$"


def split_amount(amount):
    """Split a raw amount into a number and a unit ('' when there is no unit).

    Values that do not match the pattern get a missing number and unit.
    """
    parts = amount.str.extract(AMOUNT_PATTERN)
    number = pd.to_numeric(parts[0].str.replace(",", ".", regex=False), errors="coerce")
    return number, parts[1]


def clean_amount(samples, tissue_types):
    """Return a copy of samples with amount_clean, amount_fix and
    amount_review_reason added."""
    # The controlled unit depends on the tissue type, so tissue is cleaned first.
    # clean_tissue returns a copy with tissue_type_clean added.
    df = clean_tissue(samples, tissue_types)

    # Lookup tables, derived from the conversion table and the tissue reference table
    unit_factor = {unit: info["factor"] for unit, info in UNIT_CONVERSION.items()}
    unit_family = {unit: info["family"] for unit, info in UNIT_CONVERSION.items()}
    tissue_to_unit = dict(zip(tissue_types["tissue_type"], tissue_types["unit_of_measurement"]))

    df["tissue_unit"] = df["tissue_type_clean"].map(tissue_to_unit)
    df["tissue_family"] = df["tissue_unit"].map(unit_family)

    df["amount_number"], df["amount_unit"] = split_amount(df["amount"])

    # No unit: the amount is already in the controlled unit (factor 1, tissue's family)
    no_unit = df["amount_unit"] == ""
    df["amount_factor"] = df["amount_unit"].map(unit_factor).where(~no_unit, 1)
    df["amount_family"] = df["amount_unit"].map(unit_family).where(~no_unit, df["tissue_family"])

    # Conditions a row must meet before it can be cleaned
    tissue_known = df["tissue_unit"].notna()
    readable = df["amount_number"].notna()
    unit_known = no_unit | df["amount_unit"].isin(UNIT_CONVERSION.keys())
    same_family = df["amount_family"] == df["tissue_family"]
    cleanable = tissue_known & readable & unit_known & same_family

    # Label each row; the conditions do not overlap, everything else stays 'review'
    df["amount_fix"] = "review"
    df.loc[cleanable & no_unit, "amount_fix"] = "valid"
    df.loc[cleanable & ~no_unit & (df["amount_factor"] == 1), "amount_fix"] = "unit_removed"
    df.loc[cleanable & ~no_unit & (df["amount_factor"] != 1), "amount_fix"] = "converted"

    # Reason for review; empty for rows that were cleaned. Each reason only applies
    # when the checks before it passed, so every review row gets exactly one reason.
    # Tissue comes first: without a controlled unit, the other checks mean nothing.
    df["amount_review_reason"] = pd.NA
    df.loc[~tissue_known, "amount_review_reason"] = "unknown_tissue"
    df.loc[tissue_known & ~readable, "amount_review_reason"] = "unreadable"
    df.loc[tissue_known & readable & ~unit_known, "amount_review_reason"] = "unknown_unit"
    df.loc[tissue_known & readable & unit_known & ~same_family,
           "amount_review_reason"] = "wrong_family"

    # Clean value: number x factor; none for rows under review
    df["amount_clean"] = (
        (df["amount_number"] * df["amount_factor"])
        .round(4)
        .where(df["amount_fix"] != "review")
    )
    return df


def main():
    samples = pd.read_csv(DATA_DIR / "raw" / "sample.csv", dtype=str)
    tissue_types = pd.read_csv(DATA_DIR / "raw" / "tissue_type.csv", dtype=str)

    cleaned = clean_amount(samples, tissue_types)

    print("Amount cleaning summary:")
    print(cleaned["amount_fix"].value_counts().to_string())

    print("\nExamples of converted amounts:")
    examples = cleaned.loc[cleaned["amount_fix"] == "converted",
                           ["amount", "amount_clean", "tissue_unit"]]
    print(examples.head(8).to_string(index=False))

    review = cleaned["amount_fix"] == "review"
    if review.any():
        print("\nAmounts requiring review:")
        print(cleaned.loc[review, ["tube_barcode_id", "amount", "tissue_type_clean", "amount_review_reason"]]
              .to_string(index=False))


if __name__ == "__main__":
    main()

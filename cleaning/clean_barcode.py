"""
Clean the tube_barcode_id column of the raw sample table.

Raw barcodes mix notations ('tube0123', 'TUBE 0194', 'TUBE619'). This script
rewrites every barcode to the controlled format TUBE + four digits
(e.g. TUBE0123), and records how each value was handled in the column
barcode_fix:

    valid        already in the controlled format
    reformatted  case or spacing fixed (e.g. 'TUBE 0194' -> TUBE0194)
    review       no clean value is given; the reason is stored in
                 barcode_review_reason:
                     unreadable  not TUBE + four digits, also after fixing case
                                 and spacing (e.g. 'TUBE619': a missing digit
                                 cannot be filled in safely, it may be TUBE0619
                                 or TUBE6191)
                     duplicate   the barcode occurs more than once after
                                 cleaning; the data does not show which tube
                                 owns it

Run from the repository root:
    python cleaning/clean_barcode.py
"""

from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# Controlled format: TUBE followed by exactly four digits.
VALID_PATTERN = r"TUBE\d{4}"

# TUBE in any case, optional spaces, then exactly four digits.
BARCODE_PATTERN = r"^\s*TUBE\s*(\d{4})\s*$"


def normalise_barcode(barcode):
    """Rewrite a raw barcode to the controlled format.

    Values that do not match the pattern get a missing result.
    """
    digits = barcode.str.upper().str.extract(BARCODE_PATTERN)[0]
    return "TUBE" + digits


def clean_barcode(samples):
    """Return a copy of samples with tube_barcode_id_clean, barcode_fix and
    barcode_review_reason added."""
    df = samples.copy()

    is_valid = df["tube_barcode_id"].str.fullmatch(VALID_PATTERN, na=False)
    normalised = normalise_barcode(df["tube_barcode_id"])
    readable = normalised.notna()

    # Duplicates are checked after normalising, so 'tube0123' and 'TUBE0123' collide.
    # Every occurrence goes to review: the data does not show which tube owns the barcode.
    duplicate = normalised.duplicated(keep=False) & readable

    # Label each row; the conditions do not overlap, everything else stays 'review'
    df["barcode_fix"] = "review"
    df.loc[is_valid & ~duplicate, "barcode_fix"] = "valid"
    df.loc[~is_valid & readable & ~duplicate, "barcode_fix"] = "reformatted"

    # Reason for review; empty for rows that were cleaned
    df["barcode_review_reason"] = pd.NA
    df.loc[~readable, "barcode_review_reason"] = "unreadable"
    df.loc[duplicate, "barcode_review_reason"] = "duplicate"

    # Clean value: normalised barcode; none for rows under review
    df["tube_barcode_id_clean"] = normalised.where(df["barcode_fix"] != "review")
    return df


def main():
    samples = pd.read_csv(DATA_DIR / "raw" / "sample.csv", dtype=str)

    cleaned = clean_barcode(samples)

    print("Barcode cleaning summary:")
    print(cleaned["barcode_fix"].value_counts().to_string())

    print("\nExamples of reformatted barcodes:")
    examples = cleaned.loc[cleaned["barcode_fix"] == "reformatted",
                           ["tube_barcode_id", "tube_barcode_id_clean"]]
    print(("'" + examples["tube_barcode_id"] + "' -> " + examples["tube_barcode_id_clean"])
          .head(8).to_string(index=False))

    review = cleaned["barcode_fix"] == "review"
    if review.any():
        print("\nBarcodes requiring review:")
        print(cleaned.loc[review, ["tube_barcode_id", "box_barcode_id", "grid_position",
                                   "barcode_review_reason"]]
              .sort_values(["barcode_review_reason", "tube_barcode_id"])
              .to_string(index=False))


if __name__ == "__main__":
    main()

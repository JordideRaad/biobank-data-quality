"""
Clean the zims_id column of the raw animal table.

Correction of raw zims_id notations ("zms00012", "ZMS 00012", "ZMS12").
This script rewrites every zims_id to the controlled format "ZMS" + five digits
(e.g. ZMS00012), and records how each value was handled in the column
zims_fix:

    valid        already in the controlled format
    reformatted  case or spacing fixed (e.g. 'ZMS 00012' -> ZMS00012)
    review       no clean value is given; the reason is stored in
                 zims_review_reason:
                     unreadable  not ZMS + five digits, also after fixing case
                                 and spacing (e.g. 'ZMS12': a missing digit
                                 cannot be filled in safely, it may be ZMS00012
                                 or ZMS12000)
                     duplicate   the zims_id occurs more than once after
                                 cleaning; the data does not show which animal
                                 owns it
                     placeholder the zms id has a placeholder which can't be retraced
                                 (e.g. 0, NO ZIMS, unknown can be either not filled in
                                  or not existing)

Run from the repository root:
    python cleaning/clean_zims.py
"""

from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# Controlled format: ZMS followed by exactly five digits.
VALID_PATTERN = r"ZMS\d{5}"

# ZMS in any case, optional spaces, then exactly five digits.
ZIMS_PATTERN = r"^\s*ZMS\s*(\d{5})\s*$"

# Values that mean "no ZIMS ID", compared after stripping and uppercasing.
# Review, not missing: they may mean 'no ZIMS record' or 'not filled in'.
ZIMS_PLACEHOLDERS = {"0", "NO ZIMS", "UNKNOWN"}


def normalise_zims_id(zims_id):
    """Rewrite a raw zms_id to the controlled format.

    Values that do not match the pattern get a missing result.
    """
    digits = zims_id.str.upper().str.extract(ZIMS_PATTERN)[0]
    return "ZMS" + digits

def clean_zims_id(animal):
    """Return a copy of animal with zims_id_clean, zims_fix and
    zims_review_reason added."""
    df = animal.copy()

    is_valid = df["zims_id"].str.fullmatch(VALID_PATTERN, na=False)
    normalised = normalise_zims_id(df["zims_id"])
    readable = normalised.notna()

    # Duplicates are checked after normalising, so 'zms00012' and 'ZMS00012' collide.
    # Every occurrence goes to review: the data does not show which animal owns the zims_id.
    duplicate = normalised.duplicated(keep=False) & readable

    # Placeholders
    placeholder = df["zims_id"].str.strip().str.upper().isin(ZIMS_PLACEHOLDERS)

    # Label each row; the conditions do not overlap, everything else stays 'review'
    df["zims_fix"] = "review"
    df.loc[is_valid & ~duplicate, "zims_fix"] = "valid"
    df.loc[~is_valid & readable & ~duplicate, "zims_fix"] = "reformatted"

    # Reason for review; empty for rows that were cleaned
    df["zims_review_reason"] = pd.NA
    df.loc[~readable & ~placeholder, "zims_review_reason"] = "unreadable"
    df.loc[placeholder, "zims_review_reason"] = "placeholder"
    df.loc[duplicate, "zims_review_reason"] = "duplicate"

    # Clean value: normalised zims_id; none for rows under review
    df["zims_id_clean"] = normalised.where(df["zims_fix"] != "review")
    return df


def main():
    animal = pd.read_csv(DATA_DIR / "raw" / "animal.csv", dtype=str)

    cleaned = clean_zims_id(animal)

    print("zims_id cleaning summary:")
    print(cleaned["zims_fix"].value_counts().to_string())

    print("\nExamples of reformatted zims_id:")
    examples = cleaned.loc[cleaned["zims_fix"] == "reformatted",
                           ["zims_id", "zims_id_clean"]]
    print(("'" + examples["zims_id"] + "' -> " + examples["zims_id_clean"])
          .head(8).to_string(index=False))

    review = cleaned["zims_fix"] == "review"
    if review.any():
        print("\nzims_id requiring review:")
        print(cleaned.loc[review, ["zims_id", "animal_id",
                                   "zims_review_reason"]]
              .sort_values(["zims_review_reason", "zims_id"])
              .to_string(index=False))


if __name__ == "__main__":
    main()

"""
Check relationships and logic in the sample table that cleaning cannot fix.

Each check adds one True/False column, where True always means "problem":

    box_not_found             the tube's box does not exist in box.csv
    position_double_occupied  two or more tubes share a box and grid position;
                              every tube involved is flagged, because only a
                              physical check of the freezer shows which one
                              is misplaced
    sampled_after_storage     sampling date after the storage date
                              (same day is accepted: unusual, but possible)
    sampled_before_birth      sampling date before the animal's birth date
                              (birth day is accepted: e.g. stillborn or
                              neonatal deaths are sampled on the day itself)
    species_mismatch          the sample's species differs from its animal's
                              species; it is not known which record is wrong
    mta_institute_mismatch    the MTA belongs to a different institute than
                              the sample (compared on the cleaned institute ID)

check_dates also adds sampling_date_missing. That is a completeness flag, not
a quarantine reason: a sample without a sampling date is still usable.

Comparisons with a missing value give False, so a row that cannot be checked
(for example, no animal linked) is not flagged. False therefore means
"no problem found", not "verified".

check_relations runs all checks in order. It must run after the cleaning
steps: check_mta needs institute_id_clean from clean_institute.

Run from the repository root (normally via run_cleaning.py):
    python cleaning/check_relations.py
"""

from pathlib import Path

import pandas as pd

from clean_institute import clean_institute

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

DATE_FORMAT = "%Y-%m-%d"

QUARANTINE_FLAGS = [
    "box_not_found",
    "position_double_occupied",
    "sampled_after_storage",
    "sampled_before_birth",
    "species_mismatch",
    "mta_institute_mismatch",
]


def to_date(column):
    """Convert a text column to dates; unreadable values become NaT."""
    return pd.to_datetime(column, format=DATE_FORMAT, errors="coerce")


def check_box_exists(samples, box):
    """Flag samples stored in a box that does not exist."""
    df = samples.copy()
    box_exists = df["box_barcode_id"].isin(box["box_barcode_id"])
    df["box_not_found"] = ~box_exists
    return df


def check_double_position(samples):
    """Flag every sample that shares its box and grid position with another."""
    df = samples.copy()
    df["position_double_occupied"] = df.duplicated(
        subset=["box_barcode_id", "grid_position"], keep=False
    )
    return df


def check_dates(samples):
    """Flag samples taken after storage, and samples without a sampling date."""
    df = samples.copy()
    df["sampled_after_storage"] = to_date(df["sampling_date"]) > to_date(df["storage_date"])
    df["sampling_date_missing"] = df["sampling_date"].isna()
    return df


def check_birth(samples, animal):
    """Flag samples taken before the animal's birth date (adds birth_date)."""
    df = samples.merge(animal[["animal_id", "birth_date"]], on="animal_id", how="left")
    assert len(df) == len(samples), "merge changed the number of rows"

    df["sampled_before_birth"] = to_date(df["sampling_date"]) < to_date(df["birth_date"])
    return df


def check_species(samples, animal):
    """Flag samples whose species differs from their animal's species
    (adds animal_species_id). Only rows where both are known are compared:
    with a missing value, != would give True and raise false alarms."""
    animal_species = animal[["animal_id", "species_id"]].rename(
        columns={"species_id": "animal_species_id"}
    )
    df = samples.merge(animal_species, on="animal_id", how="left")
    assert len(df) == len(samples), "merge changed the number of rows"

    df["species_mismatch"] = (
        df["species_id"].notna()
        & df["animal_species_id"].notna()
        & (df["species_id"] != df["animal_species_id"])
    )
    return df


def check_mta(samples, mta):
    """Flag samples whose MTA belongs to another institute
    (adds mta_institute_id). Uses the cleaned institute ID."""
    mta_institute = mta[["mta_id", "institute_id"]].rename(
        columns={"institute_id": "mta_institute_id"}
    )
    df = samples.merge(mta_institute, on="mta_id", how="left")
    assert len(df) == len(samples), "merge changed the number of rows"

    df["mta_institute_mismatch"] = (
        df["institute_id_clean"].notna()
        & df["mta_institute_id"].notna()
        & (df["institute_id_clean"] != df["mta_institute_id"])
    )
    return df


def check_relations(samples, box, animal, mta):
    """Run all checks in order; return a copy with every flag added."""
    df = check_box_exists(samples, box)
    df = check_double_position(df)
    df = check_dates(df)
    df = check_birth(df, animal)
    df = check_species(df, animal)
    df = check_mta(df, mta)
    return df


def main():
    raw = DATA_DIR / "raw"
    samples = pd.read_csv(raw / "sample.csv", dtype=str)
    institutes = pd.read_csv(raw / "institute.csv", dtype=str)
    animal = pd.read_csv(raw / "animal.csv", dtype=str)
    box = pd.read_csv(raw / "box.csv", dtype=str)
    mta = pd.read_csv(raw / "mta.csv", dtype=str)

    # check_mta needs the cleaned institute ID; the other checks use raw columns
    samples = clean_institute(samples, institutes)
    checked = check_relations(samples, box, animal, mta)

    print("Relationship checks (rows flagged):")
    print(checked[QUARANTINE_FLAGS].sum().to_string())
    print(f"\nRows with at least one flag: {checked[QUARANTINE_FLAGS].any(axis=1).sum()}")
    print(f"Samples without a sampling date (completeness only): "
          f"{checked['sampling_date_missing'].sum()}")

    double = checked["position_double_occupied"]
    print("\nDouble-occupied positions:")
    print(checked.loc[double, ["tube_barcode_id", "box_barcode_id", "grid_position"]]
          .sort_values(["box_barcode_id", "grid_position"])
          .to_string(index=False))


if __name__ == "__main__":
    main()

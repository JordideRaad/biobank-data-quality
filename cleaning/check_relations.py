"""
Check inconsistencies in the sample database:

- check_box_exists: identify samples with non-existing storage locations
- check_double_position: identify samples that occupy the same space 
  (can only be validated by physically inspecting the storage location)
- check_dates: identify samples with a storage date before sampling date
- check_birth: identify samples with a storage date before birth_date
- check_species: identify samples with incorrect species label
- check_mta : identify samples with a different institute id compared to the linked mta

Run from the repository root:
    python cleaning/check_relations.py
"""

from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

def check_box_exists(samples, box):
    df = samples.copy()

    df["box_not_found"] = ~df["box_barcode_id"].isin(box["box_barcode_id"])

    return df

def check_double_position(samples):
    df = samples.copy()

    df["position_double_occupied"] = df.duplicated(
        subset=["box_barcode_id", "grid_position"],keep=False
    )

    return df

def check_dates(samples):
    df = samples.copy()

    sampling_date = pd.to_datetime(df["sampling_date"], format="%Y-%m-%d", errors="coerce")
    storage_date  = pd.to_datetime(df["storage_date"],  format="%Y-%m-%d", errors="coerce")
    
    df["sampled_after_storage"] = sampling_date > storage_date
    df["sampling_date_missing"] = df["sampling_date"].isna()

    return df

def check_birth(samples, animal):
    df = samples.merge(animal[["animal_id", "birth_date"]], on="animal_id", how="left")
    assert len(df) == len(samples), "merge changed the number of rows"

    sampling_date = pd.to_datetime(df["sampling_date"], format="%Y-%m-%d", errors="coerce")
    birth_date  = pd.to_datetime(df["birth_date"],  format="%Y-%m-%d", errors="coerce")
    
    df["sampled_before_birth"] = birth_date > sampling_date

    return df

def check_species(samples, animal):
    animal_species = animal[["animal_id", "species_id"]].rename(
        columns={"species_id": "animal_species_id"})

    df = samples.merge(animal_species, on="animal_id", how="left")
    assert len(df) == len(samples), "merge changed the number of rows"

    df["species_mismatch"] = (df["species_id"].notna() & 
                               df["animal_species_id"].notna() & 
                               (df["species_id"] != df["animal_species_id"]))
    
    return df

def check_mta(samples, mta):
    mta_institute = mta[["mta_id", "institute_id"]].rename(
        columns={"institute_id": "mta_institute_id"})

    df = samples.merge(mta_institute, on="mta_id", how="left")
    assert len(df) == len(samples), "merge changed the number of rows"

    df["mta_institute_mismatch"] = (df["institute_id_clean"].notna() & 
                               df["mta_institute_id"].notna() & 
                               (df["mta_institute_id"] != df["institute_id_clean"]))
    
    return df




def main():
    processed = DATA_DIR / "processed"
    raw = DATA_DIR / "raw"
    samples = pd.read_csv(processed / "sample_cleaned.csv", dtype=str)
    animal = pd.read_csv(processed / "animal_cleaned.csv", dtype=str)
    box = pd.read_csv(raw / "box.csv", dtype=str)
    mta = pd.read_csv(raw / "mta.csv", dtype=str)

    samples = check_box_exists(samples, box)

    print("Check box exist:")
    print(samples["box_not_found"].value_counts().to_string())
    
    review = samples["box_not_found"]
    if review.any():
        print("\nBoxes requiring review:")
        print(samples.loc[review, ["tube_barcode_id", "box_barcode_id"]]
              .to_string(index=False))

    samples = check_double_position(samples)
    print("Number of duplicate positions:")
    print(samples["position_double_occupied"].sum())
    print(samples.loc[
        samples["position_double_occupied"], 
        ["tube_barcode_id", "box_barcode_id", "grid_position"]
        ].sort_values(["box_barcode_id", "grid_position"]).to_string(index=False))

    samples = check_dates(samples)
    print("Number of samples stored before sampling date:")
    print(samples["sampled_after_storage"].sum())
    print("Number of samples without sampling date:")
    print(samples["sampling_date_missing"].sum())


    samples = check_birth(samples, animal)
    print("Number of samples sampled before birth date:")
    print(samples["sampled_before_birth"].sum())

    samples = check_species(samples, animal)
    print("Number of samples with non-matching species label:")
    print(samples["species_mismatch"].sum())

    samples = check_mta(samples, mta)
    print("Number of samples with mismatch between mta id and institute id:")
    print(samples["mta_institute_mismatch"].sum())

if __name__ == "__main__":
    main()

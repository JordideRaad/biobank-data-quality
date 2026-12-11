"""
Recover missing species IDs in the raw sample table from the animal table.

A sample without a species_id is still usable if it is linked to an animal:
the animal record holds the species. This script fills in those gaps and
records how each value was handled in the column species_fix:

    valid        species_id already present in the sample record
    from_animal  species_id missing; taken from the linked animal record
                 (inferred, not verified: correct only if the animal record
                 is correct, and no later check can confirm it, because the
                 sample and the animal now share one source)
    review       no clean value is given; the reason is stored in
                 species_review_reason:
                     no_animal  species_id and animal_id are both missing,
                                so there is nothing to recover from

Existing species IDs are never overwritten, even when they disagree with the
animal record: such disagreements are flagged by check_relations.py
(species_mismatch), not resolved here.

Run from the repository root:
    python cleaning/clean_species.py
"""

from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def clean_species(samples, animal):
    """Return a copy of samples with species_id_clean, species_fix and
    species_review_reason added."""
    # Species per animal, under its own name to avoid a clash with the
    # sample's species_id
    animal_species = animal[["animal_id", "species_id"]].rename(
        columns={"species_id": "animal_species_id"}
    )

    df = samples.merge(animal_species, on="animal_id", how="left")
    assert len(df) == len(samples), "merge changed the number of rows"

    # Keep the sample's own species; fill only the gaps from the animal
    df["species_id_clean"] = df["species_id"].fillna(df["animal_species_id"])

    has_own_species = df["species_id"].notna()
    recovered = ~has_own_species & df["species_id_clean"].notna()

    # Label each row; the conditions do not overlap, everything else stays 'review'
    df["species_fix"] = "review"
    df.loc[has_own_species, "species_fix"] = "valid"
    df.loc[recovered, "species_fix"] = "from_animal"

    # Reason for review; empty for rows that were cleaned
    df["species_review_reason"] = pd.NA
    df.loc[df["species_fix"] == "review", "species_review_reason"] = "no_animal"

    # The helper column has served its purpose: for recovered rows it equals
    # species_id_clean, for review rows it is empty. Dropping it also keeps
    # the name free for the species_mismatch check later in the pipeline.
    return df.drop(columns="animal_species_id")


def main():
    raw = DATA_DIR / "raw"
    samples = pd.read_csv(raw / "sample.csv", dtype=str)
    animal = pd.read_csv(raw / "animal.csv", dtype=str)

    cleaned = clean_species(samples, animal)

    print("Species cleaning summary:")
    print(cleaned["species_fix"].value_counts().to_string())

    review = cleaned["species_fix"] == "review"
    if review.any():
        print("\nSpecies requiring review:")
        print(cleaned.loc[review, ["tube_barcode_id", "animal_id", "species_id",
                                   "species_review_reason"]]
              .to_string(index=False))


if __name__ == "__main__":
    main()

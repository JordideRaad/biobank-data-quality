"""
Quality report on the cleaned sample table.

Three KPIs, each a category per sample:

    species trust    how far each sample's species can be trusted
    sampling date    how far each sample's sampling date can be trusted
    MTA coverage     whether each sample has an MTA of its own institute

The categories and their meanings are defined once, in SPECIES_MEANINGS,
DATE_MEANINGS and MTA_MEANINGS below, and printed in the report.

Limit of MTA coverage: it checks whether an MTA is present and whether its
institute matches, not when it was signed. The timing rule (a general MTA
signed on or before the shipment's arrival) is checked in the SQL view
v_mta_coverage (sql/08_compliance_views.sql), not here.

Two outputs, built from the same KPI columns:
    reports/quality_report.md      Markdown report with one table per KPI and
                                   a section on assumptions and limits
    data/processed/sample_kpi.csv  the cleaned sample table plus the columns
                                   species_trust, date_status and mta_status,
                                   one category per sample (e.g. for a dashboard)

Run from the repository root, after run_cleaning.py:
    python cleaning/quality_report.py
"""

from datetime import date
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# Category -> meaning, as shown in the report. The order is the row order in
# the report, from good to bad.
SPECIES_MEANINGS = {
    "verified":     "species confirmed by the linked animal",
    "unverifiable": "species recorded, but no linked animal to confirm it",
    "inferred":     "species missing, taken from the linked animal",
    "conflict":     "species differs from the linked animal's species",
    "missing":      "no species, and no linked animal to take it from",
}

DATE_MEANINGS = {
    "plausible":           "date recorded, after the animal's birth and before storage",
    "plausible_unchecked": "date recorded and before storage, but no linked animal "
                           "to check the birth date",
    "implausible":         "date before the animal's birth, or after storage",
    "missing":             "no sampling date recorded",
}

MTA_MEANINGS = {
    "consistent":         "MTA recorded, and it belongs to the sample's institute",
    "unchecked":          "MTA recorded, but the institute could not be compared "
                          "(sample's institute unknown after cleaning)",
    "institute_mismatch": "MTA recorded, but it belongs to a different institute",
    "no_mta":             "no MTA recorded",
}


def species_trust(samples):
    """Return a species trust category per sample."""
    has_species = samples["species_id"].notna()
    has_animal_species = samples["animal_species_id"].notna()
    mismatch = samples["species_mismatch"] == "True"
    inferred = samples["species_fix"] == "from_animal"
    missing = samples["species_fix"] == "review"

    decided = missing | inferred
    trust = pd.Series(pd.NA, index=samples.index, dtype="object")
    trust.loc[missing] = "missing"
    trust.loc[inferred] = "inferred"
    trust.loc[~decided & mismatch] = "conflict"
    trust.loc[~decided & ~mismatch & has_species & has_animal_species] = "verified"
    trust.loc[~decided & ~mismatch & has_species & ~has_animal_species] = "unverifiable"
    return trust


def date_status(samples):
    """Return a sampling date status per sample."""
    has_date = samples["sampling_date"].notna()
    has_birth_date = samples["birth_date"].notna()
    # Both flags hold the text "True"/"False"
    implausible = ((samples["sampled_before_birth"] == "True")
                   | (samples["sampled_after_storage"] == "True"))

    # Each condition excludes the ones before it, so every row gets one category.
    # 'missing' goes first: without a date, the plausibility checks mean nothing.
    status = pd.Series(pd.NA, index=samples.index, dtype="object")
    status.loc[~has_date] = "missing"
    status.loc[has_date & implausible] = "implausible"
    status.loc[has_date & ~implausible & ~has_birth_date] = "plausible_unchecked"
    status.loc[has_date & ~implausible & has_birth_date] = "plausible"
    return status


def mta_status(samples):
    """Return an MTA status per sample."""
    has_mta = samples["mta_id"].notna()
    both_known = samples["institute_id_clean"].notna() & samples["mta_institute_id"].notna()
    mismatch = samples["mta_institute_mismatch"] == "True"

    status = pd.Series(pd.NA, index=samples.index, dtype="object")
    status.loc[~has_mta] = "no_mta"
    status.loc[has_mta & ~both_known] = "unchecked"
    status.loc[has_mta & both_known & mismatch] = "institute_mismatch"
    status.loc[has_mta & both_known & ~mismatch] = "consistent"
    return status


def breakdown_table(status, meanings):
    """Return a Markdown table with the meaning, count and share of each
    category, in the order of meanings."""
    counts = status.value_counts(dropna=False)
    # Every category in the data needs a meaning, or it would silently be left out
    assert set(counts.index) <= set(meanings), "category without a meaning"

    rows = ["| Category | Meaning | Samples | Share |", "|---|---|---:|---:|"]
    for category, meaning in meanings.items():
        n = counts.get(category, 0)   # 0 when the category does not occur
        rows.append(f"| {category} | {meaning} | {n:,} | {n / len(status):.1%} |")
    return "\n".join(rows)


def main():
    samples = pd.read_csv(DATA_DIR / "processed" / "sample_cleaned.csv", dtype=str)

    # One KPI category per sample, used by both the report and the KPI table
    samples["species_trust"] = species_trust(samples)
    samples["date_status"] = date_status(samples)
    samples["mta_status"] = mta_status(samples)

    completeness = (samples["date_status"] != "missing").mean()

    # Markdown needs an empty line before and after each table
    lines = [
        "# Data quality report: synthetic biobank",
        "",
        f"Generated on {date.today():%Y-%m-%d}.",
        "",
        "Synthetic data, generated for a portfolio project. Source: "
        f"data/processed/sample_cleaned.csv ({len(samples):,} samples).",
        "",
        "## Species trust",
        "How far each sample's species label can be trusted.",
        "",
        breakdown_table(samples["species_trust"], SPECIES_MEANINGS),
        "",
        "## Sampling date",
        f"Completeness: {completeness:.1%} of samples have a sampling date.",
        "",
        breakdown_table(samples["date_status"], DATE_MEANINGS),
        "",
        "## MTA coverage",
        "Whether each sample has an MTA recorded for its own institute.",
        "",
        breakdown_table(samples["mta_status"], MTA_MEANINGS),
        "",
        "## Assumptions and limits",
        "- storage_date is used as the arrival date (MTAs are created at shipping).",
        "- MTA signing dates are checked in SQL (v_mta_coverage), not in this report.",
        '- "Plausible" and "verified" mean "no problem found": samples without a '
        "linked animal cannot be checked against a birth date or the animal's "
        "species, and are reported separately.",
        '- "Inferred" species are taken from the animal record, and are only as '
        "reliable as that record.",
        "",
    ]

    report = DATA_DIR.parent / "reports" / "quality_report.md"
    report.parent.mkdir(exist_ok=True)
    report.write_text("\n".join(lines), encoding="utf-8")
    print(f"Report written to {report}")

    kpi_file = DATA_DIR / "processed" / "sample_kpi.csv"
    samples.to_csv(kpi_file, index=False)
    print(f"KPI table written to {kpi_file}: {len(samples):,} rows")


if __name__ == "__main__":
    main()

### Random generator script ###

import random
import csv
from pathlib import Path

#set seed. Without this seed, every run of the script gives a different output. With setting the seed, the randomness give always the same output
random.seed(42)

#define path directory where data will be stored
SCRIPT_DIR = Path(__file__).resolve().parent   # the folder this script is in
DATA_DIR = SCRIPT_DIR.parent / "data"           # one level up, then into data/
DATA_DIR.mkdir(exist_ok=True)                   # create data/ if it doesn't exist

#define function: write lists dictionaries as csv file
def write_csv(filename, rows, fieldnames):
    with open(DATA_DIR / filename, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

# define the barcode function
def make_barcode(n):
    return f"TUBE{n:04d}"

#define species list
species = [
    {
        "species_id": "SP001",
        "latin_name": "Okapia johnstoni",
        "common_name": "Okapi",
        "cites_appendix": "I",
        "taxon_order": "Artiodactyla",
        "genus": "Okapia",
        "family": "Giraffidae"
    },
    {
        "species_id": "SP002",
        "latin_name": "Lophura edwardsi",
        "common_name": "Edwards' pheasant",
        "cites_appendix": "I",
        "taxon_order": "Galliformes",
        "genus": "Lophura",
        "family": "Phasianidae"
    },
    {
        "species_id": "SP003",
        "latin_name": "Giraffa camelopardalis",
        "common_name": "Northern giraffe",
        "cites_appendix": "II",
        "taxon_order": "Artiodactyla",
        "genus": "Giraffa",
        "family": "Giraffidae"
    },
    {
        "species_id": "SP004",
        "latin_name": "Panthera tigris",
        "common_name": "Tiger",
        "cites_appendix": "I",
        "taxon_order": "Carnivora",
        "genus": "Panthera",
        "family": "Felidae"
    },
    {
        "species_id": "SP005",
        "latin_name": "Ceratotherium simum",
        "common_name": "White rhinoceros",
        "cites_appendix": "I",
        "taxon_order": "Perissodactyla",
        "genus": "Ceratotherium",
        "family": "Rhinocerotidae"
    },
    {
        "species_id": "SP006",
        "latin_name": "Vulpes vulpes",
        "common_name": "Red fox",
        "cites_appendix": None,
        "taxon_order": "Carnivora",
        "genus": "Vulpes",
        "family": "Canidae"
    },
]

#define institute list
institute = [
    {
        "institute_id": "NORTH",
        "institute_name": "Northfellowkeep Zoo",
        "institute_country": "Ireland",
        "eaza": False,
    },
    {
        "institute_id": "ASTRL",
        "institute_name": "Dierentuin Astrala",
        "institute_country": "Netherlands",
        "eaza": True,
    },    {
        "institute_id": "LANZ",
        "institute_name": "Tiergarten Lanzig",
        "institute_country": "Germany",
        "eaza": True,
    },
    {
        "institute_id": "ZNHN",
        "institute_name": "National Zoo of Natural History",
        "institute_country": "France",
        "eaza": True,
    },
]

#define tissue type list
tissue_type = [
    {
        "tissue_type": "blood",
        "unit_of_measurement": "ml",
        "preservation_method": "edta",
    },
    {
        "tissue_type": "muscle",
        "unit_of_measurement": "mg",
        "preservation_method": "ethanol 70%",
    },
    {
        "tissue_type": "liver",
        "unit_of_measurement": "mg",
        "preservation_method": "ethanol 70%",
    },
    {
        "tissue_type": "serum",
        "unit_of_measurement": "ml",
        "preservation_method": None,
    },
]

#Write the dictionaries to file
write_csv("species.csv",species,species[0].keys())
write_csv("institute.csv",institute,institute[0].keys())
write_csv("tissue_type.csv",tissue_type,tissue_type[0].keys())




# 1. Build 5 samples like before, but pick the species with random.choice(species) instead of cycling. Print the list.
# 2. Add a key "amount" with a random whole number between 100 and 1000.
# 3. Your first injected error. With a 20% chance, set the species to None. 
# That’s Python’s “empty”, which becomes an empty cell in the CSV. Hint: use an if with random.random() inside the loop.


# samples = []

# for i in range(5):
#     sample = {
#         "barcode": make_barcode(i+1),
#         "species": random.choice(species),
#         "amount": random.randint(100, 1000),
#     }
#     if random.random() < 0.2:
#         sample["species"] = None
#     samples.append(sample)

# with open(DATA_DIR / "samples_test.csv", "w", newline="") as f:
#     writer = csv.DictWriter(f, fieldnames=["barcode", "species", "amount"])
#     writer.writeheader()      # first line: the column names
#     writer.writerows(samples) # one line per dictionary



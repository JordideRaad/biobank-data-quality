### RANDOM GENERATOR SCRIPT ###

### IMPORTS ###
import random
import csv
from pathlib import Path
from datetime import date, timedelta


### SETTINGS ###
random.seed(42)

#define path directory where data will be stored
SCRIPT_DIR = Path(__file__).resolve().parent   # the folder this script is in
DATA_DIR = SCRIPT_DIR.parent / "data"           # one level up, then into data/
DATA_DIR.mkdir(exist_ok=True)                   # create data/ if it doesn't exist

N_ANIMALS = 20                      # Number of animals to generate. final: ~4000
N_BOXES = 5                         # Number of storage boxes to generate. final: ~110
N_SAMPLES = 40                      # final: ~8000
P_UNKNOWN_INDIVIDUAL = 0.03         # share of samples without a known animal
START_DATE = date(2005, 1, 1)
END_DATE = date(2025, 12, 31)

#capacity of storage boxes
capacity = (81,100)

#freezers/drawers/shelfs/racks
freezers = ("-80C freezer","-20C freezer")
shelf = ("shelf 1", "shelf 2")
racks = ("rack A", "rack B", "rack C", "rack D")
drawers = ("drawer 1", "drawer 2","drawer 3")

#Sex
sex = ("M","F","U")

#Specify the range of amounts for tissue types
AMOUNT_RANGES = {"ml": (0.5, 5.0), "mg": (10, 500)}

### FUNCTIONS ###
# define function: write lists dictionaries as csv file
def write_csv(filename, rows, fieldnames):
    with open(DATA_DIR / filename, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

# define function: generate tube barcodes
def tube_barcode(n):
    return f"TUBE{n:04d}"

# define function: generate box barcodes
def box_barcode(n):
    return f"BOX{n:04d}"

#define function: storage positions
def grid_positions(capacity):
    positions = []
    if capacity == 81:
        for row in "ABCDEFGHI":
            for col in range(1, 10):
                positions.append(f"{row}{col}")
    elif capacity == 100:
        for row in "ABCDEFGHIJ":
            for col in range(1, 11):
                positions.append(f"{row}{col}")
    else: raise ValueError(f"Invalid capacity: {capacity}")
    return positions

# define function: generate animal ids
def animal_identifier(n):
    return f"AN{n:05d}"

#define function: generate ZIMS ids
def zims_identifier(n):
    return f"ZMS{n:05d}"

###REFERENCE TABLES###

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

### GENERATORS ###
#Generator for creating storage boxes
box = []
for i in range(N_BOXES):
    b = {
        "box_barcode_id": box_barcode(i+1),
        "capacity": random.choice(capacity),
        "shelf_id": random.choice(shelf),
        "drawer_id": random.choice(drawers),
        "rack_id": random.choice(racks),
        "freezer_id": random.choice(freezers)
    }
    box.append(b)

# generate animals table
animals = []
for i in range(N_ANIMALS):
    a = {
        "animal_id": animal_identifier(i+1),
        "species_id": random.choice(species)["species_id"],
        "zims_id": zims_identifier(i+1),
        "birth_date": (START_DATE + timedelta(days=random.randint(0, 6000))),
        "sex": random.choices(sex, weights=[45, 45, 10])[0],
    }
    animals.append(a)

#generate samples
samples = []
for i in range(N_SAMPLES):
    animal = random.choice(animals)
    selected_tissue = random.choice(tissue_type)
    unit = selected_tissue["unit_of_measurement"]
    min_amount, max_amount = AMOUNT_RANGES[unit]
    amount = round(random.uniform(min_amount, max_amount), 1)
    s = {
        "tube_barcode_id": tube_barcode(i+1),
        "box_barcode_id": None,
        "grid_position": None,
        "storage_date": None,
        "animal_id": animal["animal_id"],
        "species_id": animal["species_id"],
        "tissue_type": selected_tissue["tissue_type"],
        "amount": amount,
        "sampling_date" : animal["birth_date"] + timedelta(days=random.randint(0, (END_DATE - animal["birth_date"]).days)),
        "institute_id": random.choice(institute)["institute_id"],
        "mta_id": None,
        "comments" : None
    }
    if random.random() < P_UNKNOWN_INDIVIDUAL:
            s["animal_id"] = None
    s["storage_date"] = s["sampling_date"] + timedelta(days=random.randint(0, (END_DATE - s["sampling_date"]).days))
    samples.append(s)

#add storage locations to samples
#Build the slot list across all generated boxes
slots = []
for b in box:
    for pos in grid_positions(b["capacity"]):
        slots.append((b["box_barcode_id"], pos))

#check whether enough boxes are created
if len(slots) < N_SAMPLES:
    raise ValueError(f"Not enough storage: {len(slots)} slots for {N_SAMPLES} samples")

# Assign the slots sequentially to each sample
for i in range(len(samples)):
    box_id, pos = slots[i]                 # unpack the pair: which box, which position
    samples[i]["box_barcode_id"] = box_id     # put the box in this sample's dictionary
    samples[i]["grid_position"] = pos      # put the position in this sample's dictionary



### FILE CREATION ###
write_csv("species.csv",species,species[0].keys())
write_csv("institute.csv",institute,institute[0].keys())
write_csv("tissue_type.csv",tissue_type,tissue_type[0].keys())
write_csv("box.csv", box, box[0].keys())
write_csv("animal.csv", animals, animals[0].keys())
write_csv("sample.csv", samples, samples[0].keys())



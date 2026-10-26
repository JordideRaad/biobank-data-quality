### RANDOM GENERATOR SCRIPT ###

### IMPORTS ###
import random
import csv
from pathlib import Path
from datetime import date, timedelta


### SETTINGS ###
random.seed(422)
N_ANIMALS = 4000                        # number of animals to generate. final: ~4000
N_BOXES = 125                           # number of storage boxes to generate. final: ~110
P_UNKNOWN_INDIVIDUAL = 0.03             # proportion of samples without a known animal
N_SHIPMENTS = 250                       # final: ~250
TUBES_PER_SHIPMENT = (5, 60)            # min and max tubes in one shipment
P_NO_MTA = 0.2                          # share of shipments NOT covered by a general MTA that arrive without a mta donation form
N_GENERAL_MTAS = 2                      # institutes with a general MTA
START_DATE = date(2005, 1, 1)           # start date
END_DATE = date(2025, 12, 31)           # end date
FIRST_SHIPMENT_DATE = date(2010, 1, 1)  # parameter needed for realistic MTA design
P_TRANSFER = 0.01                       # share of tubes from an animal of another institute

#capacity of storage boxes
CAPACITY = (81,100)

#freezers/drawers/shelfs/racks
FREEZERS = ("-80C freezer","-20C freezer")
SHELF = ("shelf 1", "shelf 2")
RACKS = ("rack A", "rack B", "rack C", "rack D")
DRAWERS = ("drawer 1", "drawer 2","drawer 3")

#MTA options
MTA_TYPES = ("general", "donation", "loan")

#Sex
SEX = ("M","F","U")

#Specify the range of amounts for tissue types
AMOUNT_RANGES = {"ml": (0.5, 2.0), "mg": (10, 2000)}


#define path directory where data will be stored
SCRIPT_DIR = Path(__file__).resolve().parent    # the folder this script is in
DATA_DIR = SCRIPT_DIR.parent / "data"           # one level up, then into data/
DATA_DIR.mkdir(exist_ok=True)                   # create data/ if it doesn't exist


### FUNCTIONS ###
# define function: write lists dictionaries as csv file
def write_csv(filename, rows, fieldnames):
    with open(DATA_DIR / filename, "w", newline="", encoding="utf-8") as f:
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

#define mta identifier
def make_mta_id(n):
    return f"MTA{n:04d}"

#define shipment id
def make_shipment_id(n):
    return f"SHP{n:03d}"

#sort the shipmets chronologically to simulate mtas/sample_ids chronolocally
def by_arrival(ship):                   
    return ship["arrival_date"]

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
    {
        "species_id": "SP007",
        "latin_name": "Elephas maximus",
        "common_name": "Asian elephant",
        "cites_appendix": "I",
        "taxon_order": "Proboscidea",
        "genus": "Elephas",
        "family": "Elephantidae"
    },
    {
        "species_id": "SP008",
        "latin_name": "Hippopotamus amphibius",
        "common_name": "Common hippopotamus",
        "cites_appendix": "II",
        "taxon_order": "Artiodactyla",
        "genus": "Hippopotamus",
        "family": "Hippopotamidae"
    },
    {
        "species_id": "SP009",
        "latin_name": "Ursus maritimus",
        "common_name": "Polar bear",
        "cites_appendix": "II",
        "taxon_order": "Carnivora",
        "genus": "Ursus",
        "family": "Ursidae"
    },
    {
        "species_id": "SP010",
        "latin_name": "Ailuropoda melanoleuca",
        "common_name": "Giant panda",
        "cites_appendix": "I",
        "taxon_order": "Carnivora",
        "genus": "Ailuropoda",
        "family": "Ursidae"
    },
    {
        "species_id": "SP011",
        "latin_name": "Gorilla gorilla",
        "common_name": "Western gorilla",
        "cites_appendix": "I",
        "taxon_order": "Primates",
        "genus": "Gorilla",
        "family": "Hominidae"
    },
    {
        "species_id": "SP012",
        "latin_name": "Pongo pygmaeus",
        "common_name": "Bornean orangutan",
        "cites_appendix": "I",
        "taxon_order": "Primates",
        "genus": "Pongo",
        "family": "Hominidae"
    },
    {
        "species_id": "SP013",
        "latin_name": "Diceros bicornis",
        "common_name": "Black rhinoceros",
        "cites_appendix": "I",
        "taxon_order": "Perissodactyla",
        "genus": "Diceros",
        "family": "Rhinocerotidae"
    },
    {
        "species_id": "SP014",
        "latin_name": "Tapirus terrestris",
        "common_name": "South American tapir",
        "cites_appendix": "II",
        "taxon_order": "Perissodactyla",
        "genus": "Tapirus",
        "family": "Tapiridae"
    },
    {
        "species_id": "SP015",
        "latin_name": "Manis javanica",
        "common_name": "Sunda pangolin",
        "cites_appendix": "I",
        "taxon_order": "Pholidota",
        "genus": "Manis",
        "family": "Manidae"
    },
    {
        "species_id": "SP016",
        "latin_name": "Psittacus erithacus",
        "common_name": "African grey parrot",
        "cites_appendix": "I",
        "taxon_order": "Psittaciformes",
        "genus": "Psittacus",
        "family": "Psittacidae"
    },
    {
        "species_id": "SP017",
        "latin_name": "Ara macao",
        "common_name": "Scarlet macaw",
        "cites_appendix": "I",
        "taxon_order": "Psittaciformes",
        "genus": "Ara",
        "family": "Psittacidae"
    },
    {
        "species_id": "SP018",
        "latin_name": "Chelonia mydas",
        "common_name": "Green sea turtle",
        "cites_appendix": "I",
        "taxon_order": "Testudines",
        "genus": "Chelonia",
        "family": "Cheloniidae"
    },
    {
        "species_id": "SP019",
        "latin_name": "Equus grevyi",
        "common_name": "Grevy's zebra",
        "cites_appendix": "I",
        "taxon_order": "Perissodactyla",
        "genus": "Equus",
        "family": "Equidae"
    },
    {
        "species_id": "SP020",
        "latin_name": "Aonyx cinereus",
        "common_name": "Asian small-clawed otter",
        "cites_appendix": "I",
        "taxon_order": "Carnivora",
        "genus": "Aonyx",
        "family": "Mustelidae"
    },
]

#define institute list
institute = [
    {
        "institute_id": "NORTH",
        "institute_name": "Northfellowkeep Zoo",
        "institute_country": "United Kingdom",
        "eaza": False,
    },
    {
        "institute_id": "ASTRL",
        "institute_name": "Dierentuin Astrala",
        "institute_country": "Netherlands",
        "eaza": True,
    },
    {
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
    {
        "institute_id": "AMIG",
        "institute_name": "Amigo Zoo",
        "institute_country": "Spain",
        "eaza": True,
    },
    {
        "institute_id": "RCFN",
        "institute_name": "Rescue Center for Nature",
        "institute_country": "Germany",
        "eaza": False,
    },
    {
        "institute_id": "WIZO",
        "institute_name": "Wildlife Zoo",
        "institute_country": "Belgium",
        "eaza": True,
    },
    {
        "institute_id": "ZZSS",
        "institute_name": "Zoologická zahrada sluneční svit",
        "institute_country": "Czechia",
        "eaza": True,
    },
    {
        "institute_id": "ILGZ",
        "institute_name": "Il giardino zoologico",
        "institute_country": "Italy",
        "eaza": True,
    },
    {
        "institute_id": "RZEE",
        "institute_name": "Royal Zoological Enterprise of England",
        "institute_country": "United Kingdom",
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
        "capacity": random.choice(CAPACITY),
        "shelf_id": random.choice(SHELF),
        "drawer_id": random.choice(DRAWERS),
        "rack_id": random.choice(RACKS),
        "freezer_id": random.choice(FREEZERS)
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
        "sex": random.choices(SEX, weights=[45, 45, 10])[0],
    }
    animals.append(a)

host_institute = {}                                                                 # build a dictionary to link animals to institute
for a in animals:
    host_institute[a["animal_id"]] = random.choice(institute)["institute_id"]       # key: animal_id, value: its host institute

# generate shipments
shipments = []
min_tubes, max_tubes = TUBES_PER_SHIPMENT
for i in range(N_SHIPMENTS):
    shp = {
        "shipment_id": make_shipment_id(i+1),
        "institute_id": random.choice(institute)["institute_id"],
        "arrival_date": FIRST_SHIPMENT_DATE + timedelta(days=random.randint(0, (END_DATE - FIRST_SHIPMENT_DATE).days)),
        "n_tubes": random.randint(min_tubes, max_tubes),
        "mta_id": None,
    }
    shipments.append(shp)

shipments.sort(key=by_arrival)

#list institutes that have shipments
inst_with_shipments = []
for ship in shipments:
    if ship["institute_id"] not in inst_with_shipments:
        inst_with_shipments.append(ship["institute_id"])

#generate general mtas
mtas = []
general_inst = random.sample(inst_with_shipments, N_GENERAL_MTAS)
for inst in general_inst:
    own = []
    for ship in shipments:
        if ship["institute_id"] == inst:
            own.append(ship)
    ref = random.choice(own)
    m = {
            "mta_id": make_mta_id(len(mtas) + 1),
            "mta_type": "general",
            "institute_id": ref["institute_id"],
            "date_signed": ref["arrival_date"] + timedelta(days=random.randint(0, (END_DATE - ref["arrival_date"]).days)),
            "valid_until": None,
        }
    mtas.append(m)

#generate mta donations
general_by_inst = {}                            # start with building a dictionary for the general mtas
for m in mtas:
    general_by_inst[m["institute_id"]] = m      # key: institute, value: its general MTA
    
for ship in shipments:
    gen = general_by_inst.get(ship["institute_id"])

    if gen is not None and ship["arrival_date"] >= gen["date_signed"]:
        ship["mta_id"] = gen["mta_id"] 
    elif random.random() < P_NO_MTA:
        ship["mta_id"] = None
    else: 
        new_id = make_mta_id(len(mtas) + 1) 
        mtas.append({
            "mta_id": new_id,
            "mta_type": "donation",
            "institute_id": ship["institute_id"],
            "date_signed": ship["arrival_date"],
            "valid_until": None,
        })
        ship["mta_id"] = new_id

#generate samples
samples = []
for ship in shipments:
    eligible_any = []                                       #select any animal with birthdate on or before shipment arrival
    for an in animals:
        if an["birth_date"] <= ship["arrival_date"]:
            eligible_any.append(an)
    eligible_host = []                                      #select any animal with birthdate < arrival date AND has the same host institute as in the shipment
    for an in animals:
        if an["birth_date"] <= ship["arrival_date"] and ship["institute_id"] == host_institute[an["animal_id"]]:
            eligible_host.append(an)
    for i in range(ship["n_tubes"]):
        if eligible_host and random.random() >= P_TRANSFER:                 # for all animals that came from another instutute, sleect with chance of P_TRANSFER to simulate transfer of individuals between zoos
            animal = random.choice(eligible_host)
        else:
            animal = random.choice(eligible_any)
        selected_tissue = random.choice(tissue_type)
        unit = selected_tissue["unit_of_measurement"]
        min_amount, max_amount = AMOUNT_RANGES[unit]
        amount = round(random.uniform(min_amount, max_amount), 1)
        s = {
            "tube_barcode_id": tube_barcode(len(samples)+1),
            "box_barcode_id": None,
            "grid_position": None,
            "storage_date": ship["arrival_date"],
            "animal_id": animal["animal_id"],
            "species_id": animal["species_id"],
            "tissue_type": selected_tissue["tissue_type"],
            "amount": amount,
            "sampling_date" : animal["birth_date"] + timedelta(days=random.randint(0, (ship["arrival_date"] - animal["birth_date"]).days)),
            "institute_id": ship["institute_id"],
            "mta_id": ship["mta_id"],
            "comments" : None
        }
        if random.random() < P_UNKNOWN_INDIVIDUAL:
                s["animal_id"] = None
        samples.append(s)

#add storage locations to samples
#Build the slot list across all generated boxes
slots = []
for b in box:
    for pos in grid_positions(b["capacity"]):
        slots.append((b["box_barcode_id"], pos))

#check whether enough boxes are created
if len(slots) < len(samples):
    raise ValueError(f"Not enough storage: {len(slots)} slots for {len(samples)} samples")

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
write_csv("mta.csv", mtas, ("mta_id","mta_type","institute_id","date_signed","valid_until"))


### SUMMARY STATISTICS###
ship_no_mta = 0
for ship in shipments:
    if ship["mta_id"] is None:
        ship_no_mta += 1
pct_ship_no_mta = 100 * ship_no_mta / len(shipments)
sample_no_mta = 0
no_animal_id = 0
for sample in samples:    
    if sample["mta_id"] is None:
        sample_no_mta += 1
    if sample["animal_id"] is None:
        no_animal_id += 1
pct_sample_no_mta = 100 * sample_no_mta / len(samples)
pct_no_animal_id = 100 * no_animal_id / len(samples)
print(f"Samples: {len(samples)}")
print(f"Storage boxes: {len(box)}")
print(f"MTAs: {len(mtas)}")
print(f"Shipments without MTA: {ship_no_mta} of {len(shipments)} ({pct_ship_no_mta:.1f}%)")
print(f"Samples without MTA: {sample_no_mta} of {len(samples)} ({pct_sample_no_mta:.1f}%)")
print(f"Samples from unknown individuals: {no_animal_id} of {len(samples)} ({pct_no_animal_id:.1f}%)")


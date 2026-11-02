###############################
### RANDOM GENERATOR SCRIPT ###
###############################

###############
### IMPORTS ###
###############

import random
import csv
from pathlib import Path
from datetime import date, timedelta

################
### SETTINGS ###
################

# -- Random seed and sizes --        
random.seed(422)
N_ANIMALS = 4000                                    # number of animals to generate
N_SHIPMENTS = 250                                   # number of sample shipments to generate
N_BOXES = 125                                       # number of storage boxes to generate
N_GENERAL_MTAS = 2                                  # number of institutes with a general MTA

# -- Dates --                        
START_DATE = date(2005, 1, 1)                       # start date
END_DATE = date(2025, 12, 31)                       # end date
FIRST_SHIPMENT_DATE = date(2010, 1, 1)              # first shipment date

# -- Option lists --                 
CAPACITY = (81,100)                                 # capacity of storage boxes
FREEZERS = ("-80C freezer","-20C freezer")          # available freezers
SHELF = ("shelf 1", "shelf 2")                      # shelf in freezer
RACKS = ("rack A", "rack B", "rack C", "rack D")    # racks in shelf
DRAWERS = ("drawer 1", "drawer 2","drawer 3")       # drawers in racks
TUBES_PER_SHIPMENT = (5, 60)                        # min and max tubes in one shipment
MTA_TYPES = ("general", "donation")                 # mta options
SEX = ("M","F","U")                                 # sex options with "U" as unknown
ZIMS_PLACEHOLDERS = ("0","NO ZIMS","unknown")       # alternative zims id options 

# -- Clean-data rates --             
P_UNKNOWN_INDIVIDUAL = 0.03                         # rate of unknown animal id
P_NO_MTA = 0.2                                      # rate of shipments with missing mtas and not coered by general mta
P_TRANSFER = 0.01                                   # rate of transfered animals
AMOUNT_RANGES = {                                   # Specify the range of amounts needed for tissue types
    "ml": (0.1, 2.0),
    "mg": (50, 2000)}    
AMOUNT_STEPS = {                                    # the accuracy of the unit amounts
    "ml": 0.05,
    "mg": 50}   

# -- Error injection --              
P_TISSUE_FREETEXT = 0.15                            # probability of inconsistent text
P_MISSING_SAMPLING_DATE = 0.06                      # probability of missing sampling date for sample
P_MISSING_SPECIES = 0.05                            # probability of missing species info for sample
P_AMOUNT_FORMAT = 0.10                              # probability of errors in the sample units (e.g. ml-l or mg-g)
P_ZIMS_FORMAT = 0.03                                # probability of errors in ZIMS ID
P_BOX_NOT_FOUND = 0.002                             # probability of sample stored in an not existing box
P_DOUBLE_OCCUPIED = 0.003                           # probability of a sample having an already occupied storage location
P_INSTITUTE_VARIANT = 0.03                          # probability of institute syntax error based on shipment
P_SAMPLED_AFTER_STORAGE = 0.005                     # probability of sampling date error (after storage date)
P_SAMPLED_BEFORE_BIRTH = 0.005                      # probability of sampling error (before birth date)
P_SPECIES_MISMATCH = 0.01                           # probability of wrong species assignment
P_MTA_WRONG_INSTITUTE = 0.02                        # probability of wrong mta assignment to shipments with an mta
P_CORRUPT_BARCODE = 0.005                           # probability of corrupted barcode syntax
P_DUPLICATE_BARCODE = 0.001                         # probability of duplicated barcode 

# -- variants for error injection --
TISSUE_VARIANTS = {                                 # alternative tissue syntax for error injection
    "blood": ["BLOOD", "Blood", "whole blood", "WHOLE BLOOD", "Whole blood","EDTA Blood", "edta blood"],
    "muscle": ["MUSCLE", "Muscle"],
    "liver": ["LIVER", "Liver"],
    "serum": ["SERUM", "Serum"],
}
UNIT_VARIANTS = {                                   # alternative unit of measurement syntax for error injection
    "ml": [("ml", 1), ("µl", 1000), ("μl", 1000), ("ul", 1000)],
    "mg": [("mg", 1), ("g", 0.001), ("gr", 0.001)],
}

# -- Paths --                        
SCRIPT_DIR = Path(__file__).resolve().parent        # the folder this script is in
DATA_DIR = SCRIPT_DIR.parent / "data"               # one level up, then into data/
DATA_DIR.mkdir(exist_ok=True)                       # create data/ if it doesn't exist
(DATA_DIR / "clean").mkdir(exist_ok=True)           # create data/clean if it doesn't exist
(DATA_DIR / "raw").mkdir(exist_ok=True)             # create data/raw if it doesn't exist
(DATA_DIR / "logs").mkdir(exist_ok=True)            # create data/logs if it doesn't exist

#################
### FUNCTIONS ###         
#################

def log_error(table, record_id, column, error_type, original, corrupted):
    if original == corrupted:
        raise ValueError(f"No-op error logged: {error_type} on {record_id} ({original!r})")
    error_log.append({
        "table": table,
        "record_id": record_id,
        "column": column, 
        "error_type": error_type, 
        "original": original, 
        "corrupted":corrupted
        })

def write_csv(folder, filename, rows, fieldnames):  # write lists dictionaries as csv file
    if folder not in ("clean", "raw","logs"):
        raise ValueError(f"Invalid folder: {folder}. Use 'clean', 'raw' or 'logs'.")
    with open(DATA_DIR / folder / filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

def tube_barcode(n):                                # generate tube barcodes
    return f"TUBE{n:04d}"

def box_barcode(n):                                 # generate box barcodes
    return f"BOX{n:04d}"

def grid_positions(capacity):                       # storage positions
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

def animal_identifier(n):                           # generate animal ids
    return f"AN{n:05d}"

def zims_identifier(n):                             # generate ZIMS ids
    return f"ZMS{n:05d}"

def make_mta_id(n):                                 # generate mta identifier
    return f"MTA{n:04d}"

def make_shipment_id(n):                            # generate shipment id
    return f"SHP{n:03d}"

def by_arrival(ship):                               # sort shipments chronologically 
    return ship["arrival_date"]

def corrupt_zims(zims_id):                          # generate incorrect zims syntax
    zims = random.choice([
        zims_id.lower(),
        f"{zims_id[:3]}{int(zims_id[3:])}", 
        f"{zims_id[:3]} {zims_id[3:]}", 
        random.choice(ZIMS_PLACEHOLDERS),
        ])
    return zims

def corrupt_barcode(barcode):
    bar = random.choice([
        barcode.lower(),
        f"{barcode[:4]}{int(barcode[4:])}", 
        f"{barcode[:4]} {barcode[4:]}",
    ])
    return bar

def format_amount(value, unit):                     # generate incorrect sample amount syntax 
    unit_text, factor = random.choice(UNIT_VARIANTS[unit])
    number = round(value * factor, 4)
    number = f"{number:g}"
    if random.random() < 0.3:
        number = number.replace(".", ",")
    if random.random() < 0.5:
        return f"{number} {unit_text}"
    else: 
        return f"{number}{unit_text}"

def corrupt_institute(institute_id):                # generate incorrect institute syntax
    inst = random.choice([
        institute_id.lower(),
        INSTITUTE_NAMES[institute_id],
        institute_id[:3], 
        f"{institute_id} ", 
        ])
    return inst


##################################
### REFERENCE TABLES (curated) ###   
##################################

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

########################
### CLEAN GENERATION ###             
########################

# -- storage boxes table --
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

# -- animals table --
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
host_institute = {}                                 # build a dictionary to link animals to institute                                                         
for a in animals:
    host_institute[a["animal_id"]] = random.choice(institute)["institute_id"]       # key: animal_id, value: its host institute

# -- generate shipments --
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

# -- list institutes that have shipments --
inst_with_shipments = []
for ship in shipments:
    if ship["institute_id"] not in inst_with_shipments:
        inst_with_shipments.append(ship["institute_id"])

# -- generate general mtas --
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

# -- generate mta donations --
general_by_inst = {}                                # start with building a dictionary for the general mtas
for m in mtas:
    general_by_inst[m["institute_id"]] = m      # key: institute, value: its general MTA
    
for ship in shipments:                              # create donations for shipments that are not covered by a general mta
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

# -- generate samples --
samples = []
sample_shipment = []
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
        if eligible_host and random.random() >= P_TRANSFER:                 # for all animals that came from another instutute, sleect with probability of P_TRANSFER to simulate transfer of individuals between zoos
            animal = random.choice(eligible_host)
        else:
            animal = random.choice(eligible_any)
        selected_tissue = random.choice(tissue_type)
        unit = selected_tissue["unit_of_measurement"]
        min_amount, max_amount = AMOUNT_RANGES[unit]
        raw_amount = random.uniform(min_amount, max_amount)
        step = AMOUNT_STEPS[unit]
        amount = round(round(raw_amount / step) * step, 2)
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
        sample_shipment.append(ship["shipment_id"])

# -- add storage locations to samples --
slots = []
for b in box:
    for pos in grid_positions(b["capacity"]):
        slots.append((b["box_barcode_id"], pos))
if len(slots) < len(samples):                       # check whether enough boxes are created
    raise ValueError(f"Not enough storage: {len(slots)} slots for {len(samples)} samples")
for i in range(len(samples)):                       # Assign the slots sequentially to each sample
    box_id, pos = slots[i]                 
    samples[i]["box_barcode_id"] = box_id     
    samples[i]["grid_position"] = pos      

#######################
### ERROR INJECTION ###
#######################
error_log = []                                      # define error log
# -- copy the cleaned datasets --
raw_samples = [dict(s) for s in samples]
raw_animals = [dict(a) for a in animals]

# -- generate free text error --
for s in raw_samples:
    if random.random() < P_TISSUE_FREETEXT:
        original = s["tissue_type"]               
        options = TISSUE_VARIANTS[original]       
        corrupted = random.choice(options) 
        s["tissue_type"] = corrupted
        log_error("sample", s["tube_barcode_id"], "tissue_type", "tissue_free_text", original, corrupted)

# -- generate missing sampling date error and missing species info error --
for s in raw_samples:
    if random.random() < P_MISSING_SAMPLING_DATE:
        original = s["sampling_date"]               
        corrupted = None
        s["sampling_date"] = corrupted
        log_error("sample", s["tube_barcode_id"], "sampling_date", "missing_sampling_date", original, corrupted)
    if random.random() < P_MISSING_SPECIES:
        original = s["species_id"]               
        corrupted = None
        s["species_id"] = corrupted
        log_error("sample", s["tube_barcode_id"], "species_id", "missing_species_id", original, corrupted)

# -- generate amount unit error --
TISSUE_UNITS = {}
for t in tissue_type:
    TISSUE_UNITS[t["tissue_type"]] = t["unit_of_measurement"]
for i in range(len(raw_samples)):
    if random.random() < P_AMOUNT_FORMAT:
        clean_tissue = samples[i]["tissue_type"]     
        unit = TISSUE_UNITS[clean_tissue]           
        original = samples[i]["amount"]              
        corrupted = format_amount(original, unit)    
        raw_samples[i]["amount"] = corrupted
        log_error("sample", samples[i]["tube_barcode_id"], "amount", "amount_unit_format", original, corrupted)

# -- generate non-existing box error or occupied space error --
for i in range(len(raw_samples)):
    if random.random() < P_BOX_NOT_FOUND:           
        original = f"{samples[i]['box_barcode_id']}/{samples[i]['grid_position']}"
        new_box = box_barcode(N_BOXES + random.randint(1, 50))
        raw_samples[i]["box_barcode_id"] = new_box
        corrupted = f"{raw_samples[i]['box_barcode_id']}/{raw_samples[i]['grid_position']}"
        log_error("sample", samples[i]["tube_barcode_id"], "storage_position", "box_not_found", original, corrupted)
    elif random.random() < P_DOUBLE_OCCUPIED:         
        j = random.randrange(len(samples))      
        while j == i:                           # by chance the same sample? pick again
            j = random.randrange(len(samples))
        original = f"{samples[i]['box_barcode_id']}/{samples[i]['grid_position']}"
        corrupted = f"{samples[j]['box_barcode_id']}/{samples[j]['grid_position']}"
        raw_samples[i]["box_barcode_id"] = samples[j]["box_barcode_id"]
        raw_samples[i]["grid_position"] = samples[j]["grid_position"]
        log_error("sample", samples[i]["tube_barcode_id"], "storage_position", "position_double_occupied", original, corrupted)

# -- generate institute error --
INSTITUTE_NAMES = {}
for inst in institute:
    INSTITUTE_NAMES[inst["institute_id"]] = inst["institute_name"]
shipment_variant = {}                               # decide per SHIPMENT which ones get an institute variant                      
for ship in shipments:
    if random.random() < P_INSTITUTE_VARIANT:
        shipment_variant[ship["shipment_id"]] = corrupt_institute(ship["institute_id"])
for i in range(len(raw_samples)):                   # apply it to every TUBE of those shipments
    shp_id = sample_shipment[i]                     # which shipment this tube came from
    if shp_id in shipment_variant:                  # was that shipment chosen?
        original = samples[i]["institute_id"]
        corrupted = shipment_variant[shp_id]
        raw_samples[i]["institute_id"] = corrupted
        log_error("sample", samples[i]["tube_barcode_id"], "institute_id", "institute_variant", original, corrupted)

# -- generate sampled_after_storage or sampled_before_birth error --
ANIMAL_BIRTH = {}
for an in animals:
    ANIMAL_BIRTH[an["animal_id"]] = an["birth_date"]
for i in range(len(raw_samples)):
    if raw_samples[i]["sampling_date"] is not None and random.random() < P_SAMPLED_AFTER_STORAGE:
        storage_date = raw_samples[i]["storage_date"]
        original = raw_samples[i]["sampling_date"]
        corrupted = storage_date + timedelta(days=random.randint(1,365))
        raw_samples[i]["sampling_date"] = corrupted
        log_error("sample", samples[i]["tube_barcode_id"], "sampling_date", "sampled_after_storage", original, corrupted)
    elif raw_samples[i]["sampling_date"] is not None and samples[i]["animal_id"] is not None and random.random() < P_SAMPLED_BEFORE_BIRTH:
        birth_date = ANIMAL_BIRTH[raw_samples[i]["animal_id"]]
        original = raw_samples[i]["sampling_date"]
        corrupted = birth_date - timedelta(days=random.randint(1,365))
        raw_samples[i]["sampling_date"] = corrupted
        log_error("sample", samples[i]["tube_barcode_id"], "sampling_date", "sampled_before_birth", original, corrupted)

# -- generate species_mismatch error --
species_list = []
for i in species:
    species_list.append(i["species_id"])
for i in range(len(raw_samples)):
    if raw_samples[i]["species_id"] is not None and samples[i]["animal_id"] is not None and random.random() < P_SPECIES_MISMATCH:
        j = random.choice(species_list)      
        while j == raw_samples[i]["species_id"]:
            j = random.choice(species_list)
        original = raw_samples[i]["species_id"]
        corrupted = j
        raw_samples[i]["species_id"] = j
        log_error("sample", samples[i]["tube_barcode_id"], "species_id", "species_mismatch", original, corrupted)

# -- generate mta_wrong_institute error --
wrong_mta_by_shipment = {}
for ship in shipments:
    if ship["mta_id"] is not None and random.random() < P_MTA_WRONG_INSTITUTE:
        other_mtas = []
        for m in mtas:
            if m["institute_id"] != ship["institute_id"]:
                other_mtas.append(m)
        wrong_mta = random.choice(other_mtas)
        wrong_mta_by_shipment[ship["shipment_id"]] = wrong_mta["mta_id"]
for i in range(len(raw_samples)):                   # apply it to every TUBE of those shipments
    shp_id = sample_shipment[i]                     # which shipment this tube came from
    if shp_id in wrong_mta_by_shipment:                         # was that shipment chosen?
        original = samples[i]["mta_id"]
        corrupted = wrong_mta_by_shipment[shp_id]
        raw_samples[i]["mta_id"] = corrupted
        log_error("sample", samples[i]["tube_barcode_id"], "mta_id", "mta_wrong_institute", original, corrupted)

# -- generate barcode_format errors --
for i in range(len(raw_samples)):
    if random.random() < P_CORRUPT_BARCODE :
        original = samples[i]["tube_barcode_id"]                        
        corrupted = corrupt_barcode(original)
        if original != corrupted:    
            raw_samples[i]["tube_barcode_id"] = corrupted
            log_error("sample", samples[i]["tube_barcode_id"], "tube_barcode_id", "barcode_format", original, corrupted)
    
#-- generate barcode_duplicate errors --
locked = []                                         # tubes that are part of a duplicate pair
for i in range(len(raw_samples)):
    unchanged = raw_samples[i]["tube_barcode_id"] == samples[i]["tube_barcode_id"]
    if unchanged and i not in locked and random.random() < P_DUPLICATE_BARCODE:
        j = random.randrange(len(samples))
        while (j == i or j in locked
               or raw_samples[j]["tube_barcode_id"] != samples[j]["tube_barcode_id"]):
            j = random.randrange(len(samples))
        original = raw_samples[i]["tube_barcode_id"]
        corrupted = raw_samples[j]["tube_barcode_id"]
        raw_samples[i]["tube_barcode_id"] = corrupted
        log_error("sample", samples[i]["tube_barcode_id"], "tube_barcode_id", "barcode_duplicate", original, corrupted)
        locked.append(i)
        locked.append(j)

# -- generate ZIMS error --
for i in range(len(raw_animals)):
    if random.random() < P_ZIMS_FORMAT:
        original = animals[i]["zims_id"]                        
        corrupted = corrupt_zims(original)    
        raw_animals[i]["zims_id"] = corrupted
        log_error("animal", animals[i]["animal_id"], "zims_id", "zims_format", original, corrupted)

#####################
### FILE CREATION ###
#####################

#clean data
write_csv("clean", "species.csv",species,species[0].keys())
write_csv("clean", "institute.csv",institute,institute[0].keys())
write_csv("clean", "tissue_type.csv",tissue_type,tissue_type[0].keys())
write_csv("clean", "box.csv", box, box[0].keys())
write_csv("clean", "animal.csv", animals, animals[0].keys())
write_csv("clean", "sample.csv", samples, samples[0].keys())
write_csv("clean", "mta.csv", mtas, ("mta_id","mta_type","institute_id","date_signed","valid_until"))

#raw data
write_csv("raw", "animal.csv", raw_animals, raw_animals[0].keys())
write_csv("raw", "sample.csv", raw_samples, raw_samples[0].keys())
write_csv("raw", "species.csv",species,species[0].keys())
write_csv("raw", "institute.csv",institute,institute[0].keys())
write_csv("raw", "tissue_type.csv",tissue_type,tissue_type[0].keys())
write_csv("raw", "box.csv", box, box[0].keys())
write_csv("raw", "mta.csv", mtas, ("mta_id","mta_type","institute_id","date_signed","valid_until"))
write_csv("logs", "error_log.csv", error_log, error_log[0].keys())

#########################
### SUMMARY STATISTICS###
#########################

#clean
print("SUMMARY STATISTICS OF CLEAN DATA:")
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
print(f"Number of samples: {len(samples)}")
print(f"Number of storage boxes: {len(box)}")
print(f"Number of MTAs: {len(mtas)}")
print(f"Shipments without MTA: {ship_no_mta} of {len(shipments)} ({pct_ship_no_mta:.1f}%)")
print(f"Samples without MTA: {sample_no_mta} of {len(samples)} ({pct_sample_no_mta:.1f}%)")
print(f"Samples from unknown individuals: {no_animal_id} of {len(samples)} ({pct_no_animal_id:.1f}%)")

#errors
error_counts = {}
for e in error_log:
    t = e["error_type"]
    error_counts[t] = error_counts.get(t, 0) + 1
print("NUMBER OF ERROR INJECTIONS PER ERROR TYPE:")
for error_type, count in error_counts.items():
    print(f"{error_type}: {count}")


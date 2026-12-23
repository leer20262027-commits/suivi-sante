#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Génère sql/02_donnees.sql : jeu de données de démonstration pour SuiviSante.

Le jeu est déterministe (graine fixée) : relancer le script reproduit
exactement le même fichier. Les référentiels géographiques sont les
régions et départements réels du Sénégal, les codes maladies sont de
vrais codes CIM-10, les noms de personnes sont fictifs.

Usage :  python scripts/generer_donnees.py
"""
import random
import datetime as dt
from pathlib import Path

try:
    from werkzeug.security import generate_password_hash
except ImportError:  # pragma: no cover
    generate_password_hash = None

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "sql" / "02_donnees.sql"

ALEA = random.Random(20262027)

# ---------------------------------------------------------------- 1. geo
REGIONS = [
    ("01", "Dakar"), ("02", "Diourbel"), ("03", "Fatick"), ("04", "Kaffrine"),
    ("05", "Kaolack"), ("06", "Kedougou"), ("07", "Kolda"), ("08", "Louga"),
    ("09", "Matam"), ("10", "Saint-Louis"), ("11", "Sedhiou"),
    ("12", "Tambacounda"), ("13", "Thiès"), ("14", "Ziguinchor"),
]

DEPARTEMENTS = [
    ("0101", "Dakar", "01"), ("0102", "Guediawaye", "01"), ("0103", "Keur Massar", "01"),
    ("0104", "Pikine", "01"), ("0105", "Rufisque", "01"),
    ("0201", "Bambey", "02"), ("0202", "Diourbel", "02"), ("0203", "Mbacke", "02"),
    ("0301", "Fatick", "03"), ("0302", "Foundiougne", "03"), ("0303", "Gossas", "03"),
    ("0401", "Birkelane", "04"), ("0402", "Kaffrine", "04"), ("0403", "Koungheul", "04"),
    ("0404", "Malem Hodar", "04"),
    ("0501", "Guinguineo", "05"), ("0502", "Kaolack", "05"), ("0503", "Nioro du Rip", "05"),
    ("0601", "Kedougou", "06"), ("0602", "Salemata", "06"), ("0603", "Saraya", "06"),
    ("0701", "Kolda", "07"), ("0702", "Médina Yoro Foulah", "07"), ("0703", "Velingara", "07"),
    ("0801", "Kebemer", "08"), ("0802", "Linguere", "08"), ("0803", "Louga", "08"),
    ("0901", "Kanel", "09"), ("0902", "Matam", "09"), ("0903", "Ranerou", "09"),
    ("1001", "Dagana", "10"), ("1002", "Podor", "10"), ("1003", "Saint-Louis", "10"),
    ("1101", "Bounkiling", "11"), ("1102", "Goudomp", "11"), ("1103", "Sedhiou", "11"),
    ("1201", "Bakel", "12"), ("1202", "Goudiry", "12"), ("1203", "Koumpentoum", "12"),
    ("1204", "Tambacounda", "12"),
    ("1301", "Mbour", "13"), ("1302", "Thiès", "13"), ("1303", "Tivaouane", "13"),
    ("1401", "Bignona", "14"), ("1402", "Oussouye", "14"), ("1403", "Ziguinchor", "14"),
]

TYPES_STRUCTURE = [
    ("EP3", "Établissement public de santé niveau 3", 3),
    ("EP2", "Établissement public de santé niveau 2", 3),
    ("EP1", "Établissement public de santé niveau 1", 2),
    ("CDS", "Centre de santé", 2),
    ("PDS", "Poste de santé", 1),
    ("CAS", "Case de santé", 1),
]

# codeStructure, nom, adresse, tel, statut, dateOuverture, lat, lon, dept, type, reference
STRUCTURES = [
    ("STR001", "Hôpital Principal de Dakar", "Avenue Nelson Mandela, Dakar", "338392050",
     "PUBLIC", "1880-01-01", 14.664400, -17.429100, "0101", "EP3", None),
    ("STR002", "Centre hospitalier national de Pikine", "Route de Thiaroye, Pikine", "338340203",
     "PUBLIC", "1976-05-12", 14.754700, -17.390200, "0104", "EP2", "STR001"),
    ("STR003", "Centre de santé de Pikine", "Cite Lobatt Fall, Pikine", "338342211",
     "PUBLIC", "1984-09-01", 14.757100, -17.396300, "0104", "CDS", "STR002"),
    ("STR004", "Poste de santé de Guinaw Rails", "Guinaw Rails Nord, Pikine", "338347788",
     "PUBLIC", "1998-03-15", 14.763200, -17.381400, "0104", "PDS", "STR003"),
    ("STR005", "Poste de santé de Keur Massar Nord", "Unité 5, Keur Massar", "338360144",
     "PUBLIC", "2004-11-02", 14.782500, -17.316700, "0103", "PDS", "STR003"),
    ("STR006", "Hôpital régional de Thiès", "Avenue Léopold Sedar Senghor, Thiès", "339511203",
     "PUBLIC", "1954-02-01", 14.790300, -16.926100, "1302", "EP2", "STR001"),
    ("STR007", "Centre de santé de Mbour", "Quartier Tefess, Mbour", "339571012",
     "PUBLIC", "1979-07-19", 14.421300, -16.962200, "1301", "CDS", "STR006"),
    ("STR008", "Poste de santé de Tivaouane", "Quartier Keur Mame El Hadji", "339551188",
     "PUBLIC", "1991-01-10", 14.950100, -16.815600, "1303", "PDS", "STR006"),
    ("STR009", "Hôpital régional de Ziguinchor", "Boulevard du 54e RIAOM", "339911533",
     "PUBLIC", "1960-04-04", 12.566700, -16.273300, "1403", "EP2", "STR001"),
    ("STR010", "Centre de santé de Bignona", "Quartier Sindian, Bignona", "339941077",
     "PUBLIC", "1982-10-21", 12.810400, -16.226800, "1401", "CDS", "STR009"),
    ("STR011", "Hôpital régional de Saint-Louis", "Quartier Nord, Saint-Louis", "339611099",
     "PUBLIC", "1822-06-01", 16.030500, -16.489900, "1003", "EP2", "STR001"),
    ("STR012", "Centre de santé de Kaolack", "Avenue Valdiodio Ndiaye", "339411266",
     "PUBLIC", "1975-12-08", 14.151400, -16.072600, "0502", "CDS", "STR001"),
    ("STR013", "Centre de santé de Tambacounda", "Quartier Abattoirs", "339811355",
     "PUBLIC", "1981-02-14", 13.771500, -13.667300, "1204", "CDS", "STR001"),
    ("STR014", "Clinique de la Madeleine", "Rue Carnot, Dakar Plateau", "338216688",
     "PRIVE", "1996-08-30", 14.673900, -17.441200, "0101", "EP1", None),
]

SERVICES_TYPES = [
    ("S01", "Médecine générale", 25),
    ("S02", "Pédiatrie", 18),
    ("S03", "Maternité", 20),
    ("S04", "Laboratoire d'analyses", 8),
    ("S05", "Urgences", 15),
    ("S06", "Consultations externes", 30),
]
# quels services existent selon le type de structure
SERVICES_PAR_TYPE = {
    "EP3": ["S01", "S02", "S03", "S04", "S05", "S06"],
    "EP2": ["S01", "S02", "S03", "S04", "S05"],
    "EP1": ["S01", "S04", "S06"],
    "CDS": ["S01", "S02", "S03", "S04"],
    "PDS": ["S01", "S02"],
    "CAS": ["S01"],
}

SPECIALITES = [
    ("SP01", "Médecine générale"), ("SP02", "Pédiatrie"), ("SP03", "Gynécologie-obstétrique"),
    ("SP04", "Maladies infectieuses"), ("SP05", "Cardiologie"), ("SP06", "Biologie médicale"),
    ("SP07", "Santé publique"), ("SP08", "Nutrition"),
]

# -------------------------------------------------------- 2. referentiels
MALADIES = [
    ("B50.9", "Paludisme à Plasmodium falciparum, sans précision", "Maladies infectieuses et parasitaires", 1),
    ("B54",   "Paludisme, sans précision", "Maladies infectieuses et parasitaires", 1),
    ("A09",   "Diarrhée et gastro-entérite d'origine infectieuse présumée", "Maladies infectieuses et parasitaires", 0),
    ("A01.0", "Fièvre typhoïde", "Maladies infectieuses et parasitaires", 1),
    ("A15.0", "Tuberculose pulmonaire confirmée", "Maladies infectieuses et parasitaires", 1),
    ("B20",   "Maladie due au VIH avec maladies infectieuses", "Maladies infectieuses et parasitaires", 1),
    ("J06.9", "Infection aiguë des voies respiratoires supérieures", "Maladies de l'appareil respiratoire", 0),
    ("J18.9", "Pneumonie, sans précision", "Maladies de l'appareil respiratoire", 0),
    ("J45.9", "Asthme, sans précision", "Maladies de l'appareil respiratoire", 0),
    ("I10",   "Hypertension essentielle (primitive)", "Maladies de l'appareil circulatoire", 0),
    ("I50.9", "Insuffisance cardiaque, sans précision", "Maladies de l'appareil circulatoire", 0),
    ("E11.9", "Diabète sucre de type 2 sans complication", "Maladies endocriniennes et métaboliques", 0),
    ("E44.0", "Malnutrition proteino-energetique modérée", "Maladies endocriniennes et métaboliques", 0),
    ("D50.9", "Anémie par carence en fer, sans précision", "Maladies du sang", 0),
    ("N39.0", "Infection des voies urinaires, siège non précise", "Maladies de l'appareil genito-urinaire", 0),
    ("K29.7", "Gastrite, sans précision", "Maladies de l'appareil digestif", 0),
    ("L03.9", "Cellulite, sans précision", "Maladies de la peau", 0),
    ("M54.5", "Lombalgie basse", "Maladies du système osteo-articulaire", 0),
    ("O23.4", "Infection urinaire au cours de la grossesse", "Grossesse, accouchement et puerpéralité", 0),
    ("Z34.0", "Surveillance d'une première grossesse normale", "Facteurs influant sur l'état de santé", 0),
    ("Z00.1", "Examen de routine de l'enfant", "Facteurs influant sur l'état de santé", 0),
    ("H66.9", "Otite moyenne, sans précision", "Maladies de l'oreille", 0),
    ("B82.9", "Parasitose intestinale, sans précision", "Maladies infectieuses et parasitaires", 0),
    ("R50.9", "Fièvre, sans précision", "Symptômes et résultats anormaux", 0),
]

MEDICAMENTS = [
    ("MED0001", "Artemether + lumefantrine", "Coartem", "COMPRIME", "20 mg / 120 mg", "Antipaludéen", 1),
    ("MED0002", "Artesunate", "Artesun", "INJECTABLE", "60 mg", "Antipaludéen", 1),
    ("MED0003", "Paracétamol", "Doliprane", "COMPRIME", "500 mg", "Antalgique - antipyrétique", 1),
    ("MED0004", "Paracétamol", "Efferalgan pédiatrique", "SIROP", "120 mg / 5 ml", "Antalgique - antipyrétique", 1),
    ("MED0005", "Amoxicilline", "Clamoxyl", "GELULE", "500 mg", "Antibiotique", 1),
    ("MED0006", "Amoxicilline + acide clavulanique", "Augmentin", "COMPRIME", "1 g", "Antibiotique", 1),
    ("MED0007", "Ciprofloxacine", "Ciflox", "COMPRIME", "500 mg", "Antibiotique", 1),
    ("MED0008", "Métronidazole", "Flagyl", "COMPRIME", "500 mg", "Antiparasitaire", 1),
    ("MED0009", "Ceftriaxone", "Rocephine", "INJECTABLE", "1 g", "Antibiotique", 1),
    ("MED0010", "Sels de réhydratation orale", "SRO", "SACHET", "20.5 g", "Réhydratation", 1),
    ("MED0011", "Sulfate de zinc", "Zincfant", "COMPRIME", "20 mg", "Réhydratation", 1),
    ("MED0012", "Fer + acide folique", "Fefol", "COMPRIME", "200 mg / 0,4 mg", "Antianemique", 1),
    ("MED0013", "Albendazole", "Zentel", "COMPRIME", "400 mg", "Antiparasitaire", 1),
    ("MED0014", "Amlodipine", "Amlor", "COMPRIME", "5 mg", "Antihypertenseur", 1),
    ("MED0015", "Enalapril", "Renitec", "COMPRIME", "10 mg", "Antihypertenseur", 1),
    ("MED0016", "Metformine", "Glucophage", "COMPRIME", "850 mg", "Antidiabétique", 1),
    ("MED0017", "Salbutamol", "Ventoline", "GOUTTE", "100 µg / dose", "Bronchodilatateur", 1),
    ("MED0018", "Omeprazole", "Mopral", "GELULE", "20 mg", "Antiulcereux", 1),
    ("MED0019", "Ibuprofène", "Advil", "COMPRIME", "400 mg", "Anti-inflammatoire", 0),
    ("MED0020", "Diclofenac", "Voltarene", "POMMADE", "1 %", "Anti-inflammatoire", 0),
    ("MED0021", "Vitamine A", "Rétinol", "GELULE", "200 000 UI", "Vitamine", 1),
    ("MED0022", "Cotrimoxazole", "Bactrim", "COMPRIME", "800 mg / 160 mg", "Antibiotique", 1),
]

TYPES_EXAMEN = [
    ("EXA001", "Test de diagnostic rapide du paludisme", "BIOLOGIE", None, 1000),
    ("EXA002", "Goutte épaisse", "BIOLOGIE", "parasites/µl", 2000),
    ("EXA003", "Numération formule sanguine", "BIOLOGIE", "g/dl", 5000),
    ("EXA004", "Glycémie à jeun", "BIOLOGIE", "g/l", 2500),
    ("EXA005", "Creatininemie", "BIOLOGIE", "mg/l", 3500),
    ("EXA006", "Examen cytobactériologique des urines", "BIOLOGIE", "UFC/ml", 6000),
    ("EXA007", "Sérologie VIH", "BIOLOGIE", None, 3000),
    ("EXA008", "Test de grossesse", "BIOLOGIE", None, 1500),
    ("EXA009", "Radiographie du thorax", "IMAGERIE", None, 10000),
    ("EXA010", "Échographie obstétricale", "IMAGERIE", "semaines", 15000),
    ("EXA011", "Électrocardiogramme", "FONCTIONNEL", "bpm", 8000),
    ("EXA012", "Recherche de bacilles acido-alcoolo-resistants", "BIOLOGIE", None, 4000),
]

PROFILS = [
    ("ADMI", "Administrateur", "Gère les référentiels, les structures, les praticiens et les comptes utilisateurs."),
    ("ACCU", "Agent d'accueil", "Enregistre les patients et consulte leur fiche administrative, sans accès médical."),
    ("PRAT", "Praticien", "Réalisé les consultations, pose les diagnostics, prescrit et demande les examens."),
    ("LABO", "Technicien de laboratoire", "Saisit les résultats des examens demandes dans sa structure."),
    ("RESP", "Responsable sanitaire", "Consulte les statistiques agrégées, sans accès nominatif aux dossiers."),
]

# ------------------------------------------------------------- 3. noms
NOMS = ["Diop", "Ndiaye", "Fall", "Sow", "Ba", "Gueye", "Sarr", "Faye", "Diouf",
        "Mbaye", "Seck", "Cisse", "Toure", "Kane", "Diallo", "Sy", "Thiam",
        "Niang", "Camara", "Badji", "Sagna", "Mane", "Coly", "Diedhiou", "Sane",
        "Balde", "Barry", "Dieng", "Ndoye", "Samb", "Wade", "Lo", "Gaye",
        "Tall", "Dramé", "Keita", "Sylla", "Diatta", "Goudiaby", "Senghor"]

PRENOMS_M = ["Moussa", "Mamadou", "Ibrahima", "Ousmane", "Abdoulaye", "Cheikh",
             "Modou", "Alioune", "Babacar", "Serigne", "Pape", "Omar", "Lamine",
             "Souleymane", "Assane", "Malick", "Birame", "Idrissa", "Saliou",
             "Daouda", "Abdou", "El Hadji", "Boubacar", "Samba", "Insa"]

PRENOMS_F = ["Aminata", "Fatou", "Awa", "Mariama", "Khady", "Astou", "Ndeye",
             "Sokhna", "Adama", "Bineta", "Coumba", "Dieynaba", "Rokhaya",
             "Mame Diarra", "Seynabou", "Oumou", "Aissatou", "Maimouna",
             "Fatoumata", "Penda", "Nafissatou", "Yacine", "Marieme", "Soda"]

MOTIFS = [
    "Fièvre depuis trois jours", "Cephalees et courbatures", "Toux persistante",
    "Diarrhée aqueuse", "Douleurs abdominales", "Vomissements répétés",
    "Contrôle de tension artérielle", "Suivi de grossesse",
    "Vaccination et pesée de l'enfant", "Fatigue générale", "Douleurs lombaires",
    "Brûlures mictionnelles", "Difficulté respiratoire", "Plaie infectée au pied",
    "Douleur à l'oreille", "Perte d'appétit chez l'enfant",
    "Contrôle de glycémie", "Vertiges et palpitations",
    "Démangeaisons cutanées", "Suivi de traitement antipaludéen",
]

POSOLOGIES = [
    "1 comprime matin et soir", "1 comprime 3 fois par jour",
    "2 comprimes par jour après le repas", "1 sachet après chaque selle liquide",
    "1 cuillère à café 3 fois par jour", "1 injection par jour",
    "1 comprime le matin a jeun", "2 bouffées matin et soir",
    "1 comprime unique", "1 comprime au coucher",
]


# ------------------------------------------------------------ utilitaires
def q(valeur):
    """Littéral SQL : NULL, nombre ou chaîne échappée."""
    if valeur is None:
        return "NULL"
    if isinstance(valeur, bool):
        return "1" if valeur else "0"
    if isinstance(valeur, (int, float)):
        return str(valeur)
    return "'" + str(valeur).replace("\\", "\\\\").replace("'", "''") + "'"


def insert(table, colonnes, lignes, par_paquet=60):
    """Génère des INSERT multi-lignes, découpes en paquets lisibles."""
    if not lignes:
        return ""
    morceaux = []
    for debut in range(0, len(lignes), par_paquet):
        paquet = lignes[debut:debut + par_paquet]
        corps = ",\n".join(
            "  (" + ", ".join(q(v) for v in ligne) + ")" for ligne in paquet)
        morceaux.append(
            f"INSERT INTO {table} ({', '.join(colonnes)}) VALUES\n{corps};")
    return "\n".join(morceaux) + "\n"


def hacher(mot_de_passe):
    if generate_password_hash is None:
        raise SystemExit("werkzeug est requis : pip install werkzeug")
    return generate_password_hash(mot_de_passe, method="pbkdf2:sha256:260000")


def date_alea(debut, fin):
    delta = (fin - debut).days
    if delta <= 0:
        return debut
    return debut + dt.timedelta(days=ALEA.randrange(delta + 1))


# =====================================================================
#  Construction du jeu de donnees
# =====================================================================
AUJOURDHUI = dt.date(2026, 12, 15)

# --- services
services = []
for s in STRUCTURES:
    for code_srv in SERVICES_PAR_TYPE[s[9]]:
        libelle, capacite = next((l, c) for cs, l, c in SERVICES_TYPES if cs == code_srv)
        if s[9] in ("PDS", "CAS"):
            capacite = max(4, capacite // 3)
        services.append((s[0], code_srv, libelle, capacite))

services_par_structure = {}
for cs, code_srv, _, _ in services:
    services_par_structure.setdefault(cs, []).append(code_srv)

# --- praticiens
praticiens = []
detenir = []
affectations = []
CATEGORIES = ["MEDECIN", "MEDECIN", "MEDECIN", "SAGE_FEMME", "INFIRMIER",
              "INFIRMIER", "TECHNICIEN_LABO"]
compteur_mat = 10000
emails_vus = set()

for structure in STRUCTURES:
    cs = structure[0]
    nb = {"EP3": 9, "EP2": 7, "EP1": 4, "CDS": 5, "PDS": 3, "CAS": 2}[structure[9]]
    for _ in range(nb):
        compteur_mat += 1
        matricule = f"MAT{compteur_mat}"
        sexe = ALEA.choice("MF")
        prenom = ALEA.choice(PRENOMS_M if sexe == "M" else PRENOMS_F)
        nom = ALEA.choice(NOMS)
        categorie = ALEA.choice(CATEGORIES)
        if categorie == "SAGE_FEMME":
            sexe = "F"
        naissance = date_alea(dt.date(1962, 1, 1), dt.date(1998, 12, 31))
        recrutement = date_alea(
            max(naissance + dt.timedelta(days=365 * 24), dt.date(1990, 1, 1)),
            dt.date(2025, 6, 30))
        base_mail = f"{prenom.split()[0].lower()}.{nom.lower()}".replace(" ", "")
        email = f"{base_mail}@sante.gouv.sn"
        if email in emails_vus:
            email = f"{base_mail}{compteur_mat}@sante.gouv.sn"
        emails_vus.add(email)
        praticiens.append((matricule, nom, prenom, sexe, naissance.isoformat(),
                           categorie, f"77{ALEA.randrange(1000000, 9999999)}",
                           email, recrutement.isoformat()))

        # specialites
        if categorie == "MEDECIN":
            choix = ALEA.sample(["SP01", "SP02", "SP04", "SP05", "SP07"],
                                k=ALEA.choice([1, 1, 2]))
        elif categorie == "SAGE_FEMME":
            choix = ["SP03"]
        elif categorie == "TECHNICIEN_LABO":
            choix = ["SP06"]
        else:
            choix = ALEA.sample(["SP01", "SP08"], k=1) if ALEA.random() < 0.6 else []
        for sp in choix:
            detenir.append((matricule, sp,
                            date_alea(recrutement - dt.timedelta(days=900),
                                      recrutement).isoformat()))

        # affectations : une ancienne close puis une courante
        srvs = services_par_structure[cs]
        if categorie == "TECHNICIEN_LABO" and "S04" in srvs:
            service_courant = "S04"
        elif categorie == "SAGE_FEMME" and "S03" in srvs:
            service_courant = "S03"
        else:
            service_courant = ALEA.choice([s for s in srvs if s != "S04"] or srvs)
        debut_courant = date_alea(max(recrutement, dt.date(2022, 1, 1)),
                                  dt.date(2025, 12, 31))
        marge = (debut_courant - recrutement).days
        if ALEA.random() < 0.35 and len(srvs) > 1 and marge > 220:
            ancien = ALEA.choice([s for s in srvs if s != service_courant])
            debut_ancien = date_alea(recrutement, debut_courant - dt.timedelta(days=200))
            affectations.append((matricule, cs, ancien, debut_ancien.isoformat(),
                                 (debut_courant - dt.timedelta(days=1)).isoformat()))
        affectations.append((matricule, cs, service_courant,
                             debut_courant.isoformat(), None))

# index : praticiens affectes a un service, par (structure, service)
praticiens_du_service = {}
for matricule, cs, srv, debut, fin in affectations:
    if fin is None:
        praticiens_du_service.setdefault((cs, srv), []).append((matricule, debut))

categorie_de = {p[0]: p[5] for p in praticiens}

# --- patients
patients = []
# poids demographique : plus de patients la ou il y a de grosses structures
poids_dept = {}
for s in STRUCTURES:
    poids_dept[s[8]] = poids_dept.get(s[8], 0) + {"EP3": 6, "EP2": 5, "EP1": 2,
                                                  "CDS": 3, "PDS": 2, "CAS": 1}[s[9]]
depts_tirage = []
for code, _, _ in DEPARTEMENTS:
    depts_tirage += [code] * (poids_dept.get(code, 0) + 1)

NB_PATIENTS = 520
for i in range(1, NB_PATIENTS + 1):
    sexe = ALEA.choice("MFF") if ALEA.random() < 0.9 else ALEA.choice("MF")
    prenom = ALEA.choice(PRENOMS_M if sexe == "M" else PRENOMS_F)
    nom = ALEA.choice(NOMS)
    tranche = ALEA.random()
    if tranche < 0.28:      # enfants
        naissance = date_alea(dt.date(2021, 1, 1), dt.date(2026, 6, 30))
    elif tranche < 0.45:    # 5-17 ans
        naissance = date_alea(dt.date(2009, 1, 1), dt.date(2020, 12, 31))
    elif tranche < 0.85:    # adultes
        naissance = date_alea(dt.date(1981, 1, 1), dt.date(2008, 12, 31))
    else:                   # 45 ans et plus
        naissance = date_alea(dt.date(1942, 1, 1), dt.date(1980, 12, 31))
    enregistrement = date_alea(max(naissance, dt.date(2024, 1, 1)), AUJOURDHUI)
    dept = ALEA.choice(depts_tirage)
    nom_dept = next(d[1] for d in DEPARTEMENTS if d[0] == dept)
    patients.append((
        f"PAT{i:07d}", nom, prenom, sexe, naissance.isoformat(),
        f"7{ALEA.choice('0678')}{ALEA.randrange(1000000, 9999999)}",
        f"Quartier {ALEA.choice(['Diamaguene','Médina','Santhiaba','Escale','Liberté','Darou','Nema','Castor'])}, {nom_dept}",
        enregistrement.isoformat(), dept))

# --- consultations et actes
consultations, diagnostics, prescriptions, examens = [], [], [], []

# associations maladie -> medicaments plausibles / examens plausibles
SOINS = {
    "B50.9": (["MED0001", "MED0003"], ["EXA001", "EXA002"]),
    "B54":   (["MED0001", "MED0003"], ["EXA001"]),
    "A09":   (["MED0010", "MED0011"], ["EXA003"]),
    "A01.0": (["MED0007", "MED0003"], ["EXA003"]),
    "A15.0": (["MED0022"], ["EXA009", "EXA012"]),
    "B20":   (["MED0022"], ["EXA007", "EXA003"]),
    "J06.9": (["MED0003", "MED0005"], []),
    "J18.9": (["MED0006", "MED0003"], ["EXA009"]),
    "J45.9": (["MED0017"], ["EXA009"]),
    "I10":   (["MED0014", "MED0015"], ["EXA011", "EXA005"]),
    "I50.9": (["MED0015"], ["EXA011"]),
    "E11.9": (["MED0016"], ["EXA004"]),
    "E44.0": (["MED0021", "MED0012"], ["EXA003"]),
    "D50.9": (["MED0012"], ["EXA003"]),
    "N39.0": (["MED0007"], ["EXA006"]),
    "K29.7": (["MED0018"], []),
    "L03.9": (["MED0006"], []),
    "M54.5": (["MED0019", "MED0020"], []),
    "O23.4": (["MED0005"], ["EXA006", "EXA010"]),
    "Z34.0": (["MED0012"], ["EXA010", "EXA008"]),
    "Z00.1": (["MED0021"], []),
    "H66.9": (["MED0005", "MED0003"], []),
    "B82.9": (["MED0013"], []),
    "R50.9": (["MED0003"], ["EXA001", "EXA003"]),
}
CODES_MALADIE = [m[0] for m in MALADIES]
# le paludisme et les IRA dominent la morbidite
TIRAGE_MALADIE = (["B50.9"] * 16 + ["B54"] * 5 + ["J06.9"] * 10 + ["A09"] * 8 +
                  ["R50.9"] * 6 + ["N39.0"] * 4 + ["I10"] * 5 + ["E11.9"] * 3 +
                  ["D50.9"] * 4 + ["J18.9"] * 3 + ["Z34.0"] * 5 + ["Z00.1"] * 4 +
                  ["E44.0"] * 3 + ["B82.9"] * 3 + ["K29.7"] * 3 + ["M54.5"] * 3 +
                  ["H66.9"] * 3 + ["L03.9"] * 2 + ["O23.4"] * 2 + ["J45.9"] * 2 +
                  ["A01.0"] * 2 + ["A15.0"] * 1 + ["B20"] * 1 + ["I50.9"] * 1)

services_consultation = [(cs, srv) for (cs, srv) in praticiens_du_service
                         if srv != "S04"]

num_consult = 0
DEBUT_PERIODE = dt.date(2026, 1, 2)
for patient in patients:
    id_patient = patient[0]
    naissance = dt.date.fromisoformat(patient[4])
    enregistrement = dt.date.fromisoformat(patient[7])
    age = (AUJOURDHUI - naissance).days / 365.25
    nb_consult = ALEA.choices([1, 2, 3, 4, 5], weights=[34, 30, 20, 11, 5])[0]
    debut_possible = max(enregistrement, DEBUT_PERIODE)
    if debut_possible >= AUJOURDHUI:
        debut_possible = AUJOURDHUI - dt.timedelta(days=20)
    dates = sorted(date_alea(debut_possible, AUJOURDHUI) for _ in range(nb_consult))
    dates_vues = set()
    for rang, jour in enumerate(dates):
        cs, srv = ALEA.choice(services_consultation)
        candidats = [m for m, _ in praticiens_du_service[(cs, srv)]
                     if categorie_de[m] != "TECHNICIEN_LABO"]
        if not candidats:
            continue
        matricule = ALEA.choice(candidats)
        heure = dt.time(ALEA.randrange(8, 18), ALEA.choice([0, 10, 15, 20, 30, 40, 45, 50]))
        horodatage = dt.datetime.combine(jour, heure)
        if horodatage in dates_vues:
            horodatage += dt.timedelta(minutes=7)
        dates_vues.add(horodatage)

        num_consult += 1
        id_consult = f"CON{num_consult:09d}"
        type_consult = ("PREMIERE_VISITE" if rang == 0 else
                        ALEA.choices(["SUIVI", "URGENCE"], weights=[85, 15])[0])
        # constantes vitales plausibles selon l'age
        if age < 5:
            poids = round(ALEA.uniform(3.5, 20), 1)
            taille = round(ALEA.uniform(0.50, 1.10), 2)
        elif age < 18:
            poids = round(ALEA.uniform(18, 58), 1)
            taille = round(ALEA.uniform(1.10, 1.70), 2)
        else:
            poids = round(ALEA.uniform(48, 98), 1)
            taille = round(ALEA.uniform(1.50, 1.92), 2)
        fievre = ALEA.random() < 0.45
        temperature = round(ALEA.uniform(38.0, 40.2) if fievre
                            else ALEA.uniform(36.2, 37.4), 1)
        syst = ALEA.randrange(100, 165) if age >= 18 else ALEA.randrange(85, 115)
        diast = syst - ALEA.randrange(25, 45)
        cout = ALEA.choice([0, 500, 1000, 1000, 2000, 3000])
        consultations.append((
            id_consult, horodatage.strftime("%Y-%m-%d %H:%M:%S"), type_consult,
            ALEA.choice(MOTIFS), temperature, poids, taille, syst, diast,
            ALEA.choice([None, "Patient conscient, bon état général.",
                         "Examen clinique sans particularité notable.",
                         "Revoir dans deux semaines si les signes persistent.",
                         "Conseils d'hygiène et de nutrition donnes."]),
            cout, id_patient, matricule, cs, srv))

        # --- diagnostics
        principal = ALEA.choice(TIRAGE_MALADIE)
        if age < 5 and principal in ("I10", "E11.9", "M54.5", "O23.4", "Z34.0"):
            principal = ALEA.choice(["B50.9", "A09", "J06.9", "Z00.1", "E44.0"])
        if patient[3] == "M" and principal in ("O23.4", "Z34.0"):
            principal = "R50.9"
        diagnostics.append((id_consult, principal, "PRINCIPAL",
                            ALEA.choices(["SIMPLE", "GRAVE", "TRES_GRAVE"],
                                         weights=[80, 17, 3])[0]))
        secondaires = []
        if ALEA.random() < 0.33:
            autre = ALEA.choice(CODES_MALADIE)
            if autre != principal:
                secondaires.append((autre, "SECONDAIRE"))
        if ALEA.random() < 0.12:
            autre = ALEA.choice(CODES_MALADIE)
            if autre != principal and all(autre != s[0] for s in secondaires):
                secondaires.append((autre, "SUSPICION"))
        for code, type_diag in secondaires:
            diagnostics.append((id_consult, code, type_diag,
                                ALEA.choices(["SIMPLE", "GRAVE"], weights=[88, 12])[0]))

        # --- prescriptions
        medicaments_possibles = list(SOINS.get(principal, ([], []))[0])
        for code, _ in secondaires:
            medicaments_possibles += SOINS.get(code, ([], []))[0]
        medicaments_possibles = list(dict.fromkeys(medicaments_possibles))
        if fievre and "MED0003" not in medicaments_possibles:
            medicaments_possibles.append("MED0003" if age >= 12 else "MED0004")
        nb_med = min(len(medicaments_possibles),
                     ALEA.choices([0, 1, 2, 3], weights=[8, 34, 40, 18])[0])
        for code_med in ALEA.sample(medicaments_possibles, k=nb_med) if nb_med else []:
            duree = ALEA.choice([3, 3, 5, 5, 7, 7, 10, 14, 30])
            prescriptions.append((id_consult, code_med, ALEA.choice(POSOLOGIES),
                                  duree, duree * ALEA.choice([1, 2, 2, 3])))

        # --- examens
        examens_possibles = list(SOINS.get(principal, ([], []))[1])
        if not examens_possibles and fievre:
            examens_possibles = ["EXA001"]
        nb_exa = min(len(examens_possibles),
                     ALEA.choices([0, 1, 2], weights=[42, 42, 16])[0])
        for code_exa in ALEA.sample(examens_possibles, k=nb_exa) if nb_exa else []:
            labos = [m for m, _ in praticiens_du_service.get((cs, "S04"), [])] or None
            jours_ecoules = (AUJOURDHUI - jour).days
            if jours_ecoules <= 1 and ALEA.random() < 0.6:
                examens.append((id_consult, code_exa, "EN_ATTENTE",
                                None, None, None, None))
                continue
            if ALEA.random() < 0.04:
                examens.append((id_consult, code_exa, "ANNULE", None, None, None, None))
                continue
            realisation = horodatage + dt.timedelta(hours=ALEA.randrange(1, 30))
            if code_exa in ("EXA001", "EXA002"):
                positif = ALEA.random() < (0.42 if principal in ("B50.9", "B54") else 0.08)
                interpretation = "POSITIF" if positif else "NEGATIF"
                valeur = round(ALEA.uniform(500, 90000)) if (positif and code_exa == "EXA002") else None
            elif code_exa == "EXA007":
                interpretation = "POSITIF" if ALEA.random() < 0.03 else "NEGATIF"
                valeur = None
            elif code_exa == "EXA008":
                interpretation = "POSITIF" if ALEA.random() < 0.35 else "NEGATIF"
                valeur = None
            elif code_exa == "EXA003":
                valeur = round(ALEA.uniform(6.0, 15.5), 1)
                interpretation = "ANORMAL" if valeur < 11 else "NORMAL"
            elif code_exa == "EXA004":
                valeur = round(ALEA.uniform(0.6, 2.8), 2)
                interpretation = "ANORMAL" if valeur > 1.26 else "NORMAL"
            elif code_exa == "EXA005":
                valeur = round(ALEA.uniform(6, 22), 1)
                interpretation = "ANORMAL" if valeur > 13 else "NORMAL"
            elif code_exa == "EXA006":
                valeur = round(ALEA.choice([1000, 10000, 100000, 1000000]))
                interpretation = "POSITIF" if valeur >= 100000 else "NEGATIF"
            elif code_exa == "EXA010":
                valeur = round(ALEA.uniform(8, 39), 1)
                interpretation = "NORMAL" if ALEA.random() < 0.9 else "ANORMAL"
            elif code_exa == "EXA011":
                valeur = round(ALEA.uniform(55, 115))
                interpretation = "NORMAL" if 60 <= valeur <= 100 else "ANORMAL"
            elif code_exa == "EXA012":
                interpretation = "POSITIF" if ALEA.random() < 0.25 else "NEGATIF"
                valeur = None
            else:
                interpretation = ALEA.choices(["NORMAL", "ANORMAL", "NON_CONCLUANT"],
                                              weights=[70, 26, 4])[0]
                valeur = None
            examens.append((id_consult, code_exa, "REALISE",
                            realisation.strftime("%Y-%m-%d %H:%M:%S"),
                            valeur, interpretation,
                            ALEA.choice(labos) if labos else None))

# --- utilisateurs
def service_de(cs, prefere):
    srvs = services_par_structure[cs]
    return prefere if prefere in srvs else srvs[0]


def praticien_de(cs, srv, categorie=None):
    for matricule, _ in praticiens_du_service.get((cs, srv), []):
        if categorie is None or categorie_de[matricule] == categorie:
            return matricule
    return None


COMPTES = [
    ("admin", "Admin@2026", "Administrateur de la base", "ADMI", None, None, None),
    ("resp.national", "Resp@2026", "Responsable national du suivi sanitaire", "RESP", None, None, None),
    ("resp.thies", "Resp@2026", "Responsable régional de Thiès", "RESP", None, None, None),
    ("accueil.pikine", "Accueil@2026", "Agent d'accueil - Pikine", "ACCU", "STR003", "S01", None),
    ("accueil.thies", "Accueil@2026", "Agent d'accueil - Thiès", "ACCU", "STR006", "S01", None),
    ("accueil.ziguinchor", "Accueil@2026", "Agent d'accueil - Ziguinchor", "ACCU", "STR009", "S01", None),
    ("accueil.dakar", "Accueil@2026", "Agent d'accueil - Hôpital Principal", "ACCU", "STR001", "S06", None),
    ("dr.pikine", "Praticien@2026", "Médecin - Centre de santé de Pikine", "PRAT", "STR003", "S01", "MEDECIN"),
    ("dr.thies", "Praticien@2026", "Médecin - Hôpital régional de Thiès", "PRAT", "STR006", "S01", "MEDECIN"),
    ("dr.ziguinchor", "Praticien@2026", "Médecin - Hôpital de Ziguinchor", "PRAT", "STR009", "S01", "MEDECIN"),
    ("dr.dakar", "Praticien@2026", "Médecin - Hôpital Principal de Dakar", "PRAT", "STR001", "S01", "MEDECIN"),
    ("labo.pikine", "Labo@2026", "Technicien de laboratoire - Pikine", "LABO", "STR003", "S04", "TECHNICIEN_LABO"),
    ("labo.thies", "Labo@2026", "Technicien de laboratoire - Thiès", "LABO", "STR006", "S04", "TECHNICIEN_LABO"),
]

def service_et_praticien(cs, prefere, categorie):
    """Rattache un compte a un service ou quelqu'un exerce réellement.

    Le service souhaite n'accueille pas toujours un praticien de la
    catégorie voulue : on élargit alors à tout praticien de ce service,
    puis aux autres services de la même structure. Sans cette recherche,
    le compte repartait avec un matricule vide, ce que la règle RG22
    refuse à l'insertion.
    """
    services = services_par_structure[cs]
    ordre = ([prefere] + [s for s in services if s != prefere]
             if prefere in services else list(services))
    for essai in ordre:
        for cat in ((categorie, None) if categorie else (None,)):
            trouve = praticien_de(cs, essai, cat)
            if trouve:
                return essai, trouve
    return ordre[0], None


utilisateurs = []
for login, mdp, nom_complet, profil, cs, srv, categorie in COMPTES:
    matricule = None
    if cs:
        if categorie:
            srv, matricule = service_et_praticien(cs, srv, categorie)
        else:
            srv = service_de(cs, srv)
    if profil in ("PRAT", "LABO") and matricule is None:
        raise SystemExit(
            f"Compte {login} sans matricule : aucun praticien n'exerce dans "
            f"la structure {cs}. La règle RG22 refuserait cette ligne.")
    if profil in ("PRAT", "LABO", "ACCU") and not cs:
        raise SystemExit(f"Compte {login} sans service de rattachement.")
    utilisateurs.append((login, hacher(mdp), nom_complet, profil, cs, srv,
                         matricule, 1, "2026-01-05 08:00:00"))

# =====================================================================
#  Ecriture du fichier
# =====================================================================
blocs = [f"""-- =====================================================================
--  SuiviSante - Script 02 : jeu de données de démonstration
--  Génère par scripts/generer_donnees.py (graine 20262027)
--  A exécuter APRES 01_schema.sql, dans la même base.
--
--  Volumétrie : {len(REGIONS)} régions, {len(DEPARTEMENTS)} départements,
--  {len(STRUCTURES)} structures, {len(services)} services, {len(praticiens)} praticiens,
--  {len(patients)} patients, {len(consultations)} consultations,
--  {len(diagnostics)} diagnostics, {len(prescriptions)} prescriptions,
--  {len(examens)} examens, {len(utilisateurs)} comptes utilisateurs.
--
--  Les données nominatives sont FICTIVES. Les référentiels géographiques
--  (régions, départements) et les codes CIM-10 sont réels.
-- =====================================================================

SET NAMES utf8mb4;
"""]

blocs.append("\n-- 1. Référentiel géographique\n")
blocs.append(insert("REGION", ["codeRegion", "nomRegion"], REGIONS))
blocs.append(insert("DEPARTEMENT", ["codeDepartement", "nomDepartement", "codeRegion"],
                    DEPARTEMENTS))

blocs.append("\n-- 2. Offre de soins\n")
blocs.append(insert("TYPE_STRUCTURE", ["codeType", "libelleType", "niveauPyramide"],
                    TYPES_STRUCTURE))
blocs.append(insert("STRUCTURE_SANITAIRE",
                    ["codeStructure", "nomStructure", "adresseStructure", "telStructure",
                     "statutJuridique", "dateOuverture", "latitude", "longitude",
                     "codeDepartement", "codeType", "codeStructureRef"], STRUCTURES))
blocs.append(insert("SERVICE",
                    ["codeStructure", "codeService", "libelleService", "capaciteAccueil"],
                    services))

blocs.append("\n-- 3. Référentiels médicaux\n")
blocs.append(insert("SPECIALITE", ["codeSpecialite", "libelleSpecialite"], SPECIALITES))
blocs.append(insert("MALADIE",
                    ["codeCIM", "libelleMaladie", "chapitreCIM", "declarObligatoire"],
                    MALADIES))
blocs.append(insert("MEDICAMENT",
                    ["codeMedicament", "dci", "nomCommercial", "formeGalenique",
                     "dosage", "classeTherap", "medicEssentiel"], MEDICAMENTS))
blocs.append(insert("TYPE_EXAMEN",
                    ["codeExamen", "libelleExamen", "categorieExamen", "uniteMesure",
                     "tarifExamen"], TYPES_EXAMEN))

blocs.append("\n-- 4. Personnel soignant\n")
blocs.append(insert("PRATICIEN",
                    ["matricule", "nomPraticien", "prenomPraticien", "sexePraticien",
                     "dateNaissPrat", "categoriePrat", "telPraticien", "emailPraticien",
                     "dateRecrutement"], praticiens))
blocs.append(insert("DETENIR", ["matricule", "codeSpecialite", "dateObtention"], detenir))
blocs.append(insert("AFFECTATION",
                    ["matricule", "codeStructure", "codeService", "dateDebutAffect",
                     "dateFinAffect"], affectations))

blocs.append("\n-- 5. Patients\n")
blocs.append(insert("PATIENT",
                    ["idPatient", "nomPatient", "prenomPatient", "sexePatient",
                     "dateNaissPatient", "telPatient", "adressePatient",
                     "dateEnregistrement", "codeDepartement"], patients, par_paquet=80))

blocs.append("\n-- 6. Consultations et actes de soin\n")
blocs.append(insert("CONSULTATION",
                    ["idConsultation", "dateHeureConsult", "typeConsultation",
                     "motifConsultation", "temperature", "poids", "taille",
                     "tensionSyst", "tensionDiast", "observation", "coutConsultation",
                     "idPatient", "matricule", "codeStructure", "codeService"],
                    consultations, par_paquet=60))
blocs.append(insert("DIAGNOSTIC",
                    ["idConsultation", "codeCIM", "typeDiagnostic", "stadeGravite"],
                    diagnostics, par_paquet=100))
blocs.append(insert("PRESCRIPTION",
                    ["idConsultation", "codeMedicament", "posologie",
                     "dureeTraitement", "quantitePrescrite"], prescriptions, par_paquet=80))
blocs.append(insert("EXAMEN",
                    ["idConsultation", "codeExamen", "statutExamen", "dateRealisation",
                     "valeurResultat", "interpretation", "matriculeLabo"],
                    examens, par_paquet=80))

blocs.append("\n-- 7. Profils et comptes utilisateurs\n")
blocs.append("-- Mots de passe de démonstration (à changer après la soutenance) :\n")
for login, mdp, _, profil, *_ in COMPTES:
    blocs.append(f"--   {login:<20} {mdp:<16} profil {profil}\n")
blocs.append(insert("PROFIL", ["codeProfil", "libelleProfil", "descriptionP"], PROFILS))
blocs.append(insert("UTILISATEUR",
                    ["login", "motDePasseHash", "nomComplet", "codeProfil",
                     "codeStructure", "codeService", "matricule", "actif",
                     "dateCreationCpt"], utilisateurs))

blocs.append("""
-- =====================================================================
--  Fin du script 02. Contrôles attendus :
--    SELECT COUNT(*) FROM CONSULTATION;   -- %d
--    SELECT COUNT(*) FROM PATIENT;        -- %d
--    SELECT COUNT(*) FROM UTILISATEUR;    -- %d
-- =====================================================================
""" % (len(consultations), len(patients), len(utilisateurs)))

SORTIE.parent.mkdir(parents=True, exist_ok=True)
SORTIE.write_text("".join(blocs), encoding="utf-8")

print(f"Écrit : {SORTIE}  ({SORTIE.stat().st_size / 1024:.0f} Ko)")
print(f"  régions {len(REGIONS)} | départements {len(DEPARTEMENTS)} | "
      f"structures {len(STRUCTURES)} | services {len(services)}")
print(f"  praticiens {len(praticiens)} | spécialités détenues {len(detenir)} | "
      f"affectations {len(affectations)}")
print(f"  patients {len(patients)} | consultations {len(consultations)} | "
      f"diagnostics {len(diagnostics)}")
print(f"  prescriptions {len(prescriptions)} | examens {len(examens)} | "
      f"utilisateurs {len(utilisateurs)}")

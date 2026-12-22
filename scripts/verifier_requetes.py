#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Verifie que chaque requete de sql/05_requetes.sql s'execute reellement.

Le script decoupe le fichier par numero (R01, R02...), remplace les
parametres :nomParametre par des valeurs de test, traduit les quelques
fonctions propres a MySQL, puis EXECUTE chaque SELECT sur la base de
demonstration SQLite. Il affiche le nombre de lignes obtenues.

C'est un garde-fou : une requete livree a l'equipe de developpement ne
doit pas comporter de faute de frappe. Les requetes qui interrogent
information_schema, les ordres d'ecriture et les ordres volontairement
refuses sont signales comme non executes, ce qui est normal.

Usage :  python scripts/verifier_requetes.py
"""
import re
import sqlite3
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "scripts"))

FICHIER = RACINE / "sql" / "05_requetes.sql"
BASE = RACINE / "demo.sqlite"

PARAMETRES = {
    ":codeStructure": "'STR003'",
    ":codeService": "'S01'",
    ":idPatient": "'PAT0000001'",
    ":idConsultation": "(SELECT idConsultation FROM CONSULTATION LIMIT 1)",
    ":recherche": "'Di'",
    ":dateDebut": "'2026-01-01'",
    ":dateFin": "'2026-12-31 23:59:59'",
    ":moisDebut": "'2026-01'",
    ":moisFin": "'2026-12'",
    ":matricule": "'MAT10001'",
    ":matriculeLabo": "'MAT10002'",
    ":valeurResultat": "1.0",
    ":interpretation": "'POSITIF'",
    ":codeDepartement": "'0104'",
    ":nomPatient": "'Test'",
    ":prenomPatient": "'Test'",
    ":sexePatient": "'M'",
    ":dateNaissPatient": "'2000-01-01'",
    ":telPatient": "'770000000'",
    ":adressePatient": "'Test'",
    ":dateVeille": "'2026-11-30'",
    ":codeExamen": "'EXA001'",
}

TRADUCTIONS = [
    (r"(?i)\bCURDATE\(\)", "DATE('now')"),
    (r"(?i)\bNOW\(\)", "DATETIME('now')"),
    (r"(?i)DATE_SUB\(\s*DATE\('now'\)\s*,\s*INTERVAL\s+(\d+)\s+DAY\s*\)",
     r"DATE('now','-\1 day')"),
    (r"(?i)DATE_FORMAT\(\s*([\w.]+)\s*,\s*'([^']+)'\s*\)", r"strftime('\2', \1)"),
    (r"(?i)TIMESTAMPDIFF\(\s*YEAR\s*,\s*([\w.]+)\s*,\s*(DATE\('now'\)|[\w.]+)\s*\)",
     r"(CAST(strftime('%Y',\2) AS INTEGER) - CAST(strftime('%Y',\1) AS INTEGER)"
     r" - (CASE WHEN strftime('%m-%d',\2) < strftime('%m-%d',\1) THEN 1 ELSE 0 END))"),
    (r"(?i)TIMESTAMPDIFF\(\s*HOUR\s*,\s*([\w.]+)\s*,\s*([\w.]+)\s*\)",
     r"((julianday(\2) - julianday(\1)) * 24)"),
    (r"(?i)DAYOFWEEK\(\s*([\w.]+)\s*\)", r"(CAST(strftime('%w', \1) AS INTEGER) + 1)"),
    (r"(?i)\bHOUR\(\s*([\w.]+)\s*\)", r"CAST(strftime('%H', \1) AS INTEGER)"),
    (r"(?i)\bSEPARATOR\s+('[^']*')", r", \1"),
    (r"(?i)AS\s+UNSIGNED", "AS INTEGER"),
    (r"(?i)LPAD\(\s*(.+?)\s*,\s*7\s*,\s*'0'\s*\)",
     r"SUBSTR('0000000' || (\1), -7, 7)"),
]

MOTIFS_IGNORES = ("information_schema", "EXPLAIN ")


def traduire(requete: str) -> str:
    for parametre, valeur in PARAMETRES.items():
        requete = requete.replace(parametre, valeur)
    for motif, remplacement in TRADUCTIONS:
        requete = re.sub(motif, remplacement, requete)
    return requete


def decouper(texte: str):
    """Rend [(numero, intitule, requete), ...] pour chaque bloc -- Rnn."""
    blocs = []
    courant = None
    lignes_sql, intitule = [], ""
    for ligne in texte.splitlines():
        entete = re.match(r"^--\s+(R\d\d)\s+(.*)$", ligne)
        if entete:
            if courant:
                blocs.append((courant, intitule, "\n".join(lignes_sql)))
            courant, intitule, lignes_sql = entete.group(1), entete.group(2).strip(), []
            continue
        if courant is None:
            continue
        if ligne.startswith("-- ####") or ligne.startswith("-- ====="):
            blocs.append((courant, intitule, "\n".join(lignes_sql)))
            courant, lignes_sql = None, []
            continue
        if ligne.lstrip().startswith("--"):
            continue
        lignes_sql.append(ligne)
    if courant:
        blocs.append((courant, intitule, "\n".join(lignes_sql)))
    return blocs


def principal() -> int:
    if not BASE.exists():
        print("Base de demonstration absente : lancez d'abord "
              "python scripts/demo_sqlite.py")
        return 2

    cnx = sqlite3.connect(BASE)
    cnx.execute("PRAGMA foreign_keys = ON")
    total = executees = ignorees = 0
    echecs = []

    for numero, intitule, corps in decouper(FICHIER.read_text(encoding="utf-8")):
        corps = corps.strip().rstrip(";").strip()
        if not corps:
            ignorees += 1
            print(f"  {numero}  (commentee)           {intitule[:58]}")
            continue
        total += 1
        if any(motif.lower() in corps.lower() for motif in MOTIFS_IGNORES):
            ignorees += 1
            print(f"  {numero}  specifique MySQL      {intitule[:58]}")
            continue
        if not corps.upper().lstrip().startswith(("SELECT", "WITH")):
            ignorees += 1
            print(f"  {numero}  ecriture (non jouee)  {intitule[:58]}")
            continue
        try:
            lignes = cnx.execute(traduire(corps)).fetchall()
            executees += 1
            print(f"  {numero}  OK  {len(lignes):>6} lignes   {intitule[:58]}")
        except Exception as erreur:  # noqa: BLE001
            echecs.append((numero, intitule, str(erreur)))
            print(f"  {numero}  ECHEC                 {intitule[:58]}")
            print(f"        -> {erreur}")

    cnx.close()
    print(f"\n{total} requetes analysees : {executees} executees, "
          f"{ignorees} non executables sur SQLite, {len(echecs)} en echec.")
    return 1 if echecs else 0


if __name__ == "__main__":
    raise SystemExit(principal())

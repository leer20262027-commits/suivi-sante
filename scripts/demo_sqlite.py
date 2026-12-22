#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Construit une base SQLite de demonstration a partir des memes scripts SQL
que ceux importes dans phpMyAdmin (01_schema.sql et 02_donnees.sql).

A quoi cela sert :
  - lancer l'application sans serveur MySQL (demonstration hors ligne,
    tests automatises, captures d'ecran) ;
  - verifier que les scripts SQL livres sont syntaxiquement corrects.

La base de production reste MySQL : c'est le SGBD du projet. SQLite n'est
qu'une commodite locale. Les quelques differences de dialecte sont
traitees ci-dessous, et nulle part ailleurs dans le projet.

Usage :  python scripts/demo_sqlite.py [chemin.sqlite]
"""
import re
import sqlite3
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
SQL = RACINE / "sql"
CIBLE = Path(sys.argv[1]) if len(sys.argv) > 1 else RACINE / "demo.sqlite"

# --- traductions MySQL -> SQLite, volontairement peu nombreuses -------
REMPLACEMENTS = [
    (r"(?im)^\s*SET\s+NAMES[^;]*;", ""),
    (r"(?im)^\s*SET\s+FOREIGN_KEY_CHECKS[^;]*;", ""),
    (r"(?i)\s*ENGINE=InnoDB[^;]*", ""),
    (r"(?i)INT\s+UNSIGNED\s+NOT\s+NULL\s+AUTO_INCREMENT", "INTEGER NOT NULL"),
    (r"(?i)\bTINYINT\(1\)", "INTEGER"),
    (r"(?i)\bDATETIME\b", "TEXT"),
    (r"(?i)\bDATE\b(?!_)", "TEXT"),
    (r"(?i)\bSMALLINT\b", "INTEGER"),
    (r"(?i)\bTEXT\s+NULL", "TEXT NULL"),
]

# SQLite n'accepte pas de contrainte UNIQUE de table sur une colonne
# generee : on la remplace par un index unique partiel, strictement
# equivalent (au plus un diagnostic PRINCIPAL par consultation).
UNIQUE_GENEREE = (
    "    CONSTRAINT uq_diagnostic_principal UNIQUE (idConsultation, estPrincipal),\n")
INDEX_PARTIEL = """
CREATE UNIQUE INDEX uq_diagnostic_principal
    ON DIAGNOSTIC (idConsultation) WHERE typeDiagnostic = 'PRINCIPAL';
"""


def traduire(texte: str) -> str:
    for motif, remplacement in REMPLACEMENTS:
        texte = re.sub(motif, remplacement, texte)
    return texte


def construire(cible: Path = CIBLE) -> Path:
    if cible.exists():
        cible.unlink()
    cnx = sqlite3.connect(cible)
    cnx.executescript("PRAGMA foreign_keys = ON;")

    schema = (SQL / "01_schema.sql").read_text(encoding="utf-8")
    index_partiel = UNIQUE_GENEREE in schema
    schema = traduire(schema.replace(UNIQUE_GENEREE, ""))
    cnx.executescript(schema)
    if index_partiel:
        cnx.executescript(INDEX_PARTIEL)

    cnx.executescript(traduire((SQL / "02_donnees.sql").read_text(encoding="utf-8")))

    vues = SQL / "03_vues.sql"
    if vues.exists():
        cnx.executescript(traduire(vues.read_text(encoding="utf-8")))

    cnx.commit()

    tables = [r[0] for r in cnx.execute(
        "SELECT name FROM sqlite_master WHERE type='table' "
        "AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    nb_vues = cnx.execute(
        "SELECT COUNT(*) FROM sqlite_master WHERE type='view'").fetchone()[0]
    print(f"Base de demonstration : {cible}")
    print(f"  {len(tables)} tables, {nb_vues} vues")
    for table in tables:
        n = cnx.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"    {table:<22} {n:>6}")
    cnx.close()
    return cible


if __name__ == "__main__":
    construire()

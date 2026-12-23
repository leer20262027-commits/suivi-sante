#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Produit le script de rattrapage des accents pour une base déjà chargée.

Les libelles du jeu de données avaient été saisis sans accents. Plutôt que
de reimporter 02_donnees.sql, ce qui effacerait la base, on compare
l'ancien et le nouveau fichier ligne à ligne et on n'écrit que les ordres
UPDATE réellement nécessaires, chacun designe par sa clé primaire.

    python3 scripts/correctif_accents_sql.py <ancien_02_donnees.sql>

Le résultat est écrit dans sql/07_correctif_accents.sql.
"""
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "scripts"))

import analyser_schema  # noqa: E402

SORTIE = RACINE / "sql" / "07_correctif_accents.sql"


def decouper_valeurs(ligne):
    """Découpé « ('a', 'b, c', 12, NULL) » en une liste de champs."""
    corps = ligne.strip().rstrip(",;").strip()
    if not (corps.startswith("(") and corps.endswith(")")):
        return None
    corps = corps[1:-1]
    champs, courant, dans_chaine, precedent = [], [], False, ""
    for caractere in corps:
        if dans_chaine:
            courant.append(caractere)
            if caractere == "'" and precedent != "\\":
                dans_chaine = False
        elif caractere == "'":
            dans_chaine = True
            courant.append(caractere)
        elif caractere == ",":
            champs.append("".join(courant).strip())
            courant = []
        else:
            courant.append(caractere)
        precedent = caractere
    champs.append("".join(courant).strip())
    return champs


def lire_insertions(chemin):
    """Renvoie {table: (colonnes, [lignes de valeurs])}."""
    tables, table, colonnes, lignes = {}, None, None, []
    for ligne in Path(chemin).read_text(encoding="utf-8").split("\n"):
        entete = re.match(r"INSERT INTO (\w+)\s*\(([^)]*)\)", ligne)
        if entete:
            if table:
                tables.setdefault(table, (colonnes, []))[1].extend(lignes)
            table = entete.group(1)
            colonnes = [c.strip() for c in entete.group(2).split(",")]
            lignes = []
            continue
        if table:
            valeurs = decouper_valeurs(ligne)
            if valeurs and len(valeurs) == len(colonnes):
                lignes.append(valeurs)
            elif ligne.strip().endswith(";") and not ligne.strip().startswith("("):
                tables.setdefault(table, (colonnes, []))[1].extend(lignes)
                table, lignes = None, []
    if table:
        tables.setdefault(table, (colonnes, []))[1].extend(lignes)
    return tables


def principal():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    schema = analyser_schema.analyser(RACINE / "sql" / "01_schema.sql")
    avant = lire_insertions(sys.argv[1])
    apres = lire_insertions(RACINE / "sql" / "02_donnees.sql")

    ordres, tables_touchees = [], 0
    for table, (colonnes, lignes_apres) in apres.items():
        if table not in avant:
            continue
        colonnes_avant, lignes_avant = avant[table]
        if colonnes_avant != colonnes or len(lignes_avant) != len(lignes_apres):
            print(f"  {table} : structure différente, table ignorée")
            continue
        cle = [c for c in (schema.get(table, {}).get("cle_primaire") or [])
               if c in colonnes]
        if not cle:
            # cle auto-incrementee absente du INSERT : on identifie la
            # ligne par l'ensemble de ses colonnes non modifiees.
            cle = None
        bloc = []
        for ancienne, nouvelle in zip(lignes_avant, lignes_apres):
            changees = [(colonnes[i], nouvelle[i])
                        for i in range(len(colonnes))
                        if ancienne[i] != nouvelle[i]]
            if not changees:
                continue
            affectations = ", ".join(f"{c} = {v}" for c, v in changees)
            noms_changes = {c for c, _ in changees}
            reperes = cle if cle else [c for c in colonnes
                                       if c not in noms_changes
                                       and ancienne[colonnes.index(c)] != "NULL"]
            condition = " AND ".join(
                f"{c} = {ancienne[colonnes.index(c)]}" for c in reperes)
            bloc.append(f"UPDATE {table} SET {affectations} WHERE {condition};")
        if bloc:
            tables_touchees += 1
            ordres.append(f"-- {table} : {len(bloc)} ligne(s)")
            ordres.extend(bloc)
            ordres.append("")

    entete = [
        "-- =================================================================",
        "--  07_correctif_accents.sql",
        "--  Rétablit les accents des libelles dans une base déjà chargée.",
        "--",
        "--  A exécuter une seule fois dans phpMyAdmin, onglet SQL, si la",
        "--  base a été remplie avec la première version de 02_donnees.sql.",
        "--  Inutile pour une base chargée avec la version corrigée : les",
        "--  UPDATE ne trouveraient alors aucune ligne a modifier.",
        "--",
        "--  Aucune ligne n'est supprimée ni ajoutée : seuls des libelles",
        "--  sont reecrits, chacun designe par sa clé primaire.",
        "-- =================================================================",
        "",
        "SET NAMES utf8mb4;",
        "START TRANSACTION;",
        "",
    ]
    SORTIE.write_text("\n".join(entete + ordres + ["COMMIT;", ""]),
                      encoding="utf-8")
    total = sum(1 for o in ordres if o.startswith("UPDATE"))
    print(f"{total} ordres UPDATE sur {tables_touchees} tables")
    print(f"écrit dans {SORTIE.relative_to(RACINE)}")
    return 0


if __name__ == "__main__":
    sys.exit(principal())

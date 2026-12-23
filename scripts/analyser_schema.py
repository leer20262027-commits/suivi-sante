#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Analyse sql/01_schema.sql et en extrait la structure complete.

Pourquoi ce script existe : le dictionnaire de donnees, le modele
logique et l'inventaire des contraintes du dossier de modelisation sont
produits A PARTIR du script SQL livre, et non recopies a la main. Il est
donc impossible que la documentation et la base divergent.

Les seules informations saisies a la main sont les commentaires
fonctionnels, dans scripts/commentaires.py.

Usage :  python scripts/analyser_schema.py          (affiche un resume)
"""
import json
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
SCHEMA = RACINE / "sql" / "01_schema.sql"

MOTS_CLES_CONTRAINTE = ("CONSTRAINT", "PRIMARY", "FOREIGN", "UNIQUE", "CHECK",
                        "KEY", "INDEX")


def _blocs_create_table(texte):
    """Rend [(nom_table, corps), ...] dans l'ordre du fichier."""
    motif = re.compile(
        r"CREATE\s+TABLE\s+(\w+)\s*\((.*?)\n\)\s*ENGINE", re.S | re.I)
    return [(m.group(1), m.group(2)) for m in motif.finditer(texte)]


def _decouper_virgules(corps):
    """Decoupe le corps d'un CREATE TABLE en elements de premier niveau."""
    elements, courant, profondeur = [], [], 0
    for caractere in corps:
        if caractere == "(":
            profondeur += 1
        elif caractere == ")":
            profondeur -= 1
        if caractere == "," and profondeur == 0:
            elements.append("".join(courant))
            courant = []
        else:
            courant.append(caractere)
    if "".join(courant).strip():
        elements.append("".join(courant))
    return [e.strip() for e in elements if e.strip()]


def _nettoyer(ligne):
    """Retire les commentaires SQL de fin de ligne."""
    return re.sub(r"--.*$", "", ligne, flags=re.M).strip()


def analyser(chemin=SCHEMA):
    texte = chemin.read_text(encoding="utf-8")
    tables = {}

    for nom_table, corps in _blocs_create_table(texte):
        # Les commentaires sont retires AVANT le decoupage : un commentaire
        # peut contenir une virgule, qui sinon couperait un element en deux.
        corps = _nettoyer(corps)
        colonnes, contraintes = [], []
        cle_primaire, uniques, verifications, etrangeres = [], [], [], []

        for element in _decouper_virgules(corps):
            element_propre = _nettoyer(element)
            if not element_propre:
                continue
            premier_mot = element_propre.split()[0].upper()

            if premier_mot in MOTS_CLES_CONTRAINTE:
                contraintes.append(" ".join(element_propre.split()))
                e = " ".join(element_propre.split())

                pk = re.search(r"PRIMARY\s+KEY\s*\(([^)]*)\)", e, re.I)
                if pk:
                    cle_primaire = [c.strip() for c in pk.group(1).split(",")]

                uq = re.search(r"UNIQUE\s*\(([^)]*)\)", e, re.I)
                if uq:
                    nom = re.search(r"CONSTRAINT\s+(\w+)", e, re.I)
                    uniques.append({
                        "nom": nom.group(1) if nom else "",
                        "colonnes": [c.strip() for c in uq.group(1).split(",")]})

                ck = re.search(r"CHECK\s*\((.*)\)\s*$", e, re.I)
                if ck:
                    nom = re.search(r"CONSTRAINT\s+(\w+)", e, re.I)
                    verifications.append({
                        "nom": nom.group(1) if nom else "",
                        "expression": ck.group(1).strip()})

                fk = re.search(
                    r"FOREIGN\s+KEY\s*\(([^)]*)\)\s*REFERENCES\s+(\w+)\s*\(([^)]*)\)"
                    r"(?:\s*ON\s+DELETE\s+([A-Z ]+?))?"
                    r"(?:\s*ON\s+UPDATE\s+([A-Z ]+?))?$", e, re.I)
                if fk:
                    nom = re.search(r"CONSTRAINT\s+(\w+)", e, re.I)
                    etrangeres.append({
                        "nom": nom.group(1) if nom else "",
                        "colonnes": [c.strip() for c in fk.group(1).split(",")],
                        "table_cible": fk.group(2),
                        "colonnes_cible": [c.strip() for c in fk.group(3).split(",")],
                        "on_delete": (fk.group(4) or "RESTRICT").strip(),
                        "on_update": (fk.group(5) or "RESTRICT").strip()})
                continue

            # --- definition de colonne
            mots = element_propre.split()
            nom_colonne = mots[0]
            type_sql = mots[1] if len(mots) > 1 else ""
            # le type peut contenir des parentheses deja collees
            reste = " ".join(mots[1:])
            type_complet = re.match(
                r"([A-Za-z]+(?:\([^)]*\))?(?:\s+UNSIGNED)?)", reste, re.I)
            if type_complet:
                type_sql = " ".join(type_complet.group(1).split())
            colonnes.append({
                "nom": nom_colonne,
                "type": type_sql.upper(),
                "obligatoire": bool(re.search(r"\bNOT\s+NULL\b", reste, re.I)),
                "auto": bool(re.search(r"AUTO_INCREMENT", reste, re.I)),
                "generee": bool(re.search(r"GENERATED\s+ALWAYS", reste, re.I)),
                "defaut": (re.search(r"DEFAULT\s+('[^']*'|[\w.]+)", reste, re.I)
                           or [None, None])[1]
                          if re.search(r"DEFAULT\s+", reste, re.I) else None,
            })

        tables[nom_table] = {
            "nom": nom_table,
            "colonnes": colonnes,
            "cle_primaire": cle_primaire,
            "uniques": uniques,
            "verifications": verifications,
            "etrangeres": etrangeres,
            "contraintes_brutes": contraintes,
        }

    # --- index declares hors CREATE TABLE
    for m in re.finditer(
            r"CREATE\s+(UNIQUE\s+)?INDEX\s+(\w+)\s+ON\s+(\w+)\s*\(([^)]*)\)",
            texte, re.I):
        table = tables.get(m.group(3))
        if table is None:
            continue
        table.setdefault("index", []).append({
            "nom": m.group(2),
            "unique": bool(m.group(1)),
            "colonnes": [c.strip() for c in m.group(4).split(",")]})

    for table in tables.values():
        table.setdefault("index", [])

    return tables


def resume(tables):
    nb_colonnes = sum(len(t["colonnes"]) for t in tables.values())
    nb_fk = sum(len(t["etrangeres"]) for t in tables.values())
    nb_check = sum(len(t["verifications"]) for t in tables.values())
    nb_uq = sum(len(t["uniques"]) for t in tables.values())
    nb_index = sum(len(t["index"]) for t in tables.values())
    return {
        "tables": len(tables),
        "colonnes": nb_colonnes,
        "cles_etrangeres": nb_fk,
        "contraintes_check": nb_check,
        "contraintes_unique": nb_uq,
        "index": nb_index,
    }


if __name__ == "__main__":
    tables = analyser()
    donnees = resume(tables)
    print(json.dumps(donnees, indent=2))
    for nom, table in tables.items():
        print(f"\n{nom}  (cle : {', '.join(table['cle_primaire'])})")
        for colonne in table["colonnes"]:
            marque = "*" if colonne["nom"] in table["cle_primaire"] else " "
            print(f"  {marque} {colonne['nom']:<20} {colonne['type']:<14}"
                  f"{'NOT NULL' if colonne['obligatoire'] else ''}")
        for fk in table["etrangeres"]:
            print(f"    FK {','.join(fk['colonnes'])} -> {fk['table_cible']}"
                  f" ({fk['on_delete']})")
    if len(tables) != 19:
        print(f"\nATTENTION : {len(tables)} tables analysees, 19 attendues.",
              file=sys.stderr)

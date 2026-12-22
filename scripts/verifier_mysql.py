#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rejoue l'application sur un vrai serveur MySQL / MariaDB.

Les verifications locales s'appuient sur SQLite, qui accepte des tournures
que MySQL refuse : CAST(... AS INTEGER), une contrainte CHECK posee sur une
colonne de cle etrangere, le type DECIMAL renvoye en objet Python. Trois
pannes constatees en production venaient de la. Ce script ouvre donc les
memes pages sur un serveur MySQL et signale la moindre erreur.

Usage :
    python3 scripts/verifier_mysql.py <hote> <utilisateur> <mot_de_passe> <base>
"""
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from suivisante import creer_application  # noqa: E402

PAGES = [
    ("admin", "Admin@2026", [
        "/administration/", "/administration/structures",
        "/administration/praticiens", "/administration/referentiels",
        "/administration/utilisateurs", "/administration/qualite"]),
    ("resp.national", "Resp@2026", [
        "/statistiques/", "/statistiques/morbidite", "/statistiques/activite",
        "/statistiques/export.csv"]),
    ("dr.pikine", "Praticien@2026", [
        "/praticien/", "/praticien/consultations", "/praticien/patients"]),
    ("labo.pikine", "Labo@2026", ["/laboratoire/", "/laboratoire/historique"]),
    ("accueil.pikine", "Accueil@2026", ["/accueil/patients"]),
]


def jeton_de(html):
    marque = 'name="jeton_csrf" value="'
    debut = html.find(marque)
    if debut < 0:
        return ""
    debut += len(marque)
    return html[debut:html.find('"', debut)]


def principal():
    if len(sys.argv) != 5:
        print(__doc__)
        return 2
    hote, utilisateur, motdepasse, base = sys.argv[1:5]
    application = creer_application({
        "DB_ENGINE": "mysql", "DB_HOST": hote, "DB_PORT": 3306,
        "DB_USER": utilisateur, "DB_PASSWORD": motdepasse, "DB_NAME": base,
        "SECRET_KEY": "verification", "SESSION_COOKIE_SECURE": False,
        "DEBUG": False,
    })
    echecs = 0
    for login, mdp, chemins in PAGES:
        with application.test_client() as client:
            page = client.get("/connexion")
            reponse = client.post("/connexion", data={
                "login": login, "motDePasse": mdp,
                "jeton_csrf": jeton_de(page.get_data(as_text=True))})
            if reponse.status_code != 302:
                print(f"  ECHEC connexion {login} ({reponse.status_code})")
                echecs += 1
                continue
            print(f"\n  {login}")
            for chemin in chemins:
                try:
                    reponse = client.get(chemin)
                    etat = reponse.status_code
                except Exception as erreur:            # noqa: BLE001
                    print(f"    ECHEC {chemin} : {type(erreur).__name__} {erreur}")
                    echecs += 1
                    continue
                if etat >= 500:
                    corps = reponse.get_data(as_text=True)
                    print(f"    ECHEC {chemin} : HTTP {etat}")
                    print("          " + corps.strip().splitlines()[-1][:160])
                    echecs += 1
                elif etat >= 400:
                    print(f"    note  {chemin} : HTTP {etat} (acces refuse)")
                else:
                    print(f"    ok    {chemin}")
    print()
    if echecs:
        print(f"{echecs} page(s) en erreur sur MySQL.")
        return 1
    print("Toutes les pages s'affichent sans erreur sur MySQL.")
    return 0


if __name__ == "__main__":
    sys.exit(principal())

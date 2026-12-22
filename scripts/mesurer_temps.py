#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mesure le temps de reponse de chaque page, pour reperer les lenteurs."""
import sys
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(RACINE / "scripts"))

import demo_sqlite  # noqa: E402

from suivisante import creer_application  # noqa: E402

PAGES = [
    ("admin", "Admin@2026", ["/administration/", "/administration/structures",
                             "/administration/praticiens",
                             "/administration/referentiels",
                             "/administration/utilisateurs",
                             "/administration/qualite"]),
    ("resp.national", "Resp@2026", ["/statistiques/", "/statistiques/morbidite",
                                    "/statistiques/activite"]),
    ("dr.pikine", "Praticien@2026", ["/praticien/", "/praticien/consultations",
                                     "/accueil/patients"]),
    ("labo.pikine", "Labo@2026", ["/laboratoire/", "/laboratoire/historique"]),
]


def principal():
    base = RACINE / "demo.sqlite"
    if not base.exists():
        demo_sqlite.construire(base)
    application = creer_application({
        "DB_ENGINE": "sqlite", "SQLITE_PATH": str(base),
        "SECRET_KEY": "x", "SESSION_COOKIE_SECURE": False, "DEBUG": False,
        "WTF_CSRF_ENABLED": False,
    })
    lents = []
    for login, mdp, chemins in PAGES:
        with application.test_client() as client:
            page = client.get("/connexion")
            jeton = extraire_jeton(page.get_data(as_text=True))
            client.post("/connexion", data={"login": login, "motDePasse": mdp,
                                            "jeton_csrf": jeton})
            for chemin in chemins:
                client.get(chemin)          # premiere requete : mise en cache
                debut = time.perf_counter()
                for _ in range(5):
                    reponse = client.get(chemin)
                duree = (time.perf_counter() - debut) / 5 * 1000
                marque = "  <-- lent" if duree > 120 else ""
                print(f"  {duree:7.1f} ms  {reponse.status_code}  {chemin}{marque}")
                if duree > 120:
                    lents.append((chemin, duree))
    print()
    if lents:
        print(f"{len(lents)} page(s) au-dessus de 120 ms.")
        return 1
    print("Toutes les pages repondent sous 120 ms.")
    return 0


def extraire_jeton(html):
    marque = 'name="jeton_csrf" value="'
    debut = html.find(marque)
    if debut < 0:
        return ""
    debut += len(marque)
    return html[debut:html.find('"', debut)]


if __name__ == "__main__":
    sys.exit(principal())

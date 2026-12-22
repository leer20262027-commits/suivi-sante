#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Captures d'inspection, plein ecran, pour verifier le rendu."""
import sys
import threading
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(RACINE / "scripts"))

import demo_sqlite  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
from werkzeug.serving import make_server  # noqa: E402

from suivisante import creer_application  # noqa: E402

SORTIE = RACINE / "inspection"
PORT = 5098
BASE = f"http://127.0.0.1:{PORT}"

PAGES = [
    ("resp.national", "Resp@2026", "/statistiques/", "stats-tableau"),
    ("resp.national", "Resp@2026", "/statistiques/morbidite", "stats-morbidite"),
    ("resp.national", "Resp@2026", "/statistiques/activite", "stats-activite"),
    ("admin", "Admin@2026", "/administration/", "admin-tableau"),
    ("admin", "Admin@2026", "/administration/structures", "admin-structures"),
    ("admin", "Admin@2026", "/administration/praticiens", "admin-praticiens"),
    ("admin", "Admin@2026", "/administration/referentiels", "admin-referentiels"),
    ("admin", "Admin@2026", "/administration/utilisateurs", "admin-utilisateurs"),
    ("admin", "Admin@2026", "/administration/qualite", "admin-qualite"),
    ("accueil.pikine", "Accueil@2026", "/patients", "accueil-patients"),
    ("dr.pikine", "Praticien@2026", "/praticien/", "praticien-tableau"),
    ("dr.pikine", "Praticien@2026", "/praticien/consultations", "praticien-consultations"),
    ("labo.pikine", "Labo@2026", "/laboratoire/", "labo-file"),
    ("labo.pikine", "Labo@2026", "/laboratoire/historique", "labo-historique"),
]


class Serveur(threading.Thread):
    def __init__(self, application):
        super().__init__(daemon=True)
        self.serveur = make_server("127.0.0.1", PORT, application, threaded=True)

    def run(self):
        self.serveur.serve_forever()

    def arreter(self):
        self.serveur.shutdown()


def principal():
    largeurs = [int(a) for a in sys.argv[1:]] or [1440]
    SORTIE.mkdir(exist_ok=True)
    base = RACINE / "demo.sqlite"
    if not base.exists():
        demo_sqlite.construire(base)
    application = creer_application({
        "DB_ENGINE": "sqlite", "SQLITE_PATH": str(base),
        "SECRET_KEY": "x", "SESSION_COOKIE_SECURE": False, "DEBUG": False,
    })
    serveur = Serveur(application)
    serveur.start()
    with sync_playwright() as p:
        nav = p.chromium.launch()
        for largeur in largeurs:
            ctx = nav.new_context(viewport={"width": largeur, "height": 1000},
                                  device_scale_factor=2 if largeur > 500 else 2)
            page = ctx.new_page()
            precedent = None
            for login, mdp, chemin, nom in PAGES:
                if login != precedent:
                    ctx.clear_cookies()
                    page.goto(f"{BASE}/connexion", wait_until="networkidle")
                    page.fill("#login", login)
                    page.fill("#motDePasse", mdp)
                    page.click("button[type=submit]")
                    page.wait_for_load_state("networkidle")
                    precedent = login
                page.goto(f"{BASE}{chemin}", wait_until="networkidle")
                page.wait_for_timeout(500)
                cible = SORTIE / f"{nom}-{largeur}.png"
                page.screenshot(path=str(cible), full_page=True)
                print(f"  {cible.name}")
            ctx.close()
        nav.close()
    serveur.arreter()


if __name__ == "__main__":
    principal()

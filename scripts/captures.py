#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Capture les ecrans de l'application, pour le dossier des ecrans.

Le script lance l'application sur la base de demonstration, ouvre un
navigateur, se connecte avec chaque profil et photographie chaque page.
Les images sont ecrites dans captures/.

Usage :  python scripts/captures.py
"""
import sys
import threading
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(RACINE / "scripts"))

import demo_sqlite  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
from werkzeug.serving import make_server  # noqa: E402

from suivisante import creer_application  # noqa: E402

SORTIE = RACINE / "captures"
PORT = 5099
BASE = f"http://127.0.0.1:{PORT}"

COMPTES = {
    "accueil": ("accueil.pikine", "Accueil@2026"),
    "praticien": ("dr.pikine", "Praticien@2026"),
    "labo": ("labo.pikine", "Labo@2026"),
    "responsable": ("resp.national", "Resp@2026"),
    "admin": ("admin", "Admin@2026"),
}


class Serveur(threading.Thread):
    def __init__(self, application):
        super().__init__(daemon=True)
        self.serveur = make_server("127.0.0.1", PORT, application, threaded=True)

    def run(self):
        self.serveur.serve_forever()

    def arreter(self):
        self.serveur.shutdown()


def connecter(page, login, mot_de_passe):
    page.goto(f"{BASE}/connexion", wait_until="networkidle")
    page.fill("#login", login)
    page.fill("#motDePasse", mot_de_passe)
    page.click("button[type=submit]")
    page.wait_for_load_state("networkidle")


def photographier(page, chemin, fichier, pleine_page=False):
    page.goto(f"{BASE}{chemin}", wait_until="networkidle")
    page.wait_for_timeout(350)
    cible = SORTIE / f"{fichier}.png"
    page.screenshot(path=str(cible), full_page=pleine_page)
    print(f"  {fichier:<28} {chemin}")
    return cible


def principal():
    SORTIE.mkdir(exist_ok=True)
    base_demo = RACINE / "demo.sqlite"
    demo_sqlite.construire(base_demo)

    application = creer_application({
        "DB_ENGINE": "sqlite",
        "SQLITE_PATH": str(base_demo),
        "SECRET_KEY": "cle-de-capture",
        "SESSION_COOKIE_SECURE": False,
        "DEBUG": False,
    })
    serveur = Serveur(application)
    serveur.start()
    time.sleep(1.0)

    captures = {}
    with sync_playwright() as pilote:
        navigateur = pilote.chromium.launch()

        def nouvelle_page(largeur=1440, hauteur=1000, echelle=2):
            contexte = navigateur.new_context(
                viewport={"width": largeur, "height": hauteur},
                device_scale_factor=echelle, locale="fr-FR")
            return contexte

        # --- page de connexion (sans session)
        contexte = nouvelle_page()
        page = contexte.new_page()
        captures["connexion"] = photographier(page, "/connexion", "connexion",
                                              pleine_page=False)
        contexte.close()

        # --- agent d'accueil
        contexte = nouvelle_page()
        page = contexte.new_page()
        connecter(page, *COMPTES["accueil"])
        captures["accueil-patients"] = photographier(
            page, "/accueil/patients?q=Di", "accueil-patients")
        captures["accueil-nouveau"] = photographier(
            page, "/accueil/patients/nouveau", "accueil-nouveau")
        captures["accueil-fiche"] = photographier(
            page, "/accueil/patients/PAT0000001", "accueil-fiche")
        contexte.close()

        # --- praticien
        contexte = nouvelle_page()
        page = contexte.new_page()
        connecter(page, *COMPTES["praticien"])
        captures["praticien-tableau"] = photographier(
            page, "/praticien/", "praticien-tableau")
        # on cherche une consultation de ce praticien
        page.goto(f"{BASE}/praticien/consultations", wait_until="networkidle")
        lien = page.query_selector("table tbody tr a")
        chemin_consultation = lien.get_attribute("href") if lien else None
        id_patient = None
        if chemin_consultation:
            captures["praticien-consultation"] = photographier(
                page, chemin_consultation, "praticien-consultation")
            captures["praticien-ordonnance"] = photographier(
                page, chemin_consultation + "/ordonnance", "praticien-ordonnance",
                pleine_page=True)
            page.goto(f"{BASE}{chemin_consultation}", wait_until="networkidle")
            lien_patient = page.query_selector(".entete-fil a")
            if lien_patient:
                id_patient = lien_patient.get_attribute("href")
        if id_patient:
            captures["praticien-dossier"] = photographier(
                page, id_patient, "praticien-dossier")
            captures["praticien-nouvelle"] = photographier(
                page, id_patient + "/consulter", "praticien-nouvelle")
        contexte.close()

        # --- laboratoire
        contexte = nouvelle_page()
        page = contexte.new_page()
        connecter(page, *COMPTES["labo"])
        captures["labo-file"] = photographier(page, "/laboratoire/", "labo-file")
        page.goto(f"{BASE}/laboratoire/", wait_until="networkidle")
        lien = page.query_selector("table tbody tr a")
        if lien:
            captures["labo-saisie"] = photographier(
                page, lien.get_attribute("href"), "labo-saisie")
        captures["labo-historique"] = photographier(
            page, "/laboratoire/historique", "labo-historique")
        contexte.close()

        # --- responsable
        contexte = nouvelle_page()
        page = contexte.new_page()
        connecter(page, *COMPTES["responsable"])
        captures["stats-tableau"] = photographier(
            page, "/statistiques/", "stats-tableau")
        captures["stats-morbidite"] = photographier(
            page, "/statistiques/morbidite", "stats-morbidite")
        captures["stats-activite"] = photographier(
            page, "/statistiques/activite", "stats-activite")
        contexte.close()

        # --- administrateur
        contexte = nouvelle_page()
        page = contexte.new_page()
        connecter(page, *COMPTES["admin"])
        captures["admin-tableau"] = photographier(
            page, "/administration/", "admin-tableau")
        captures["admin-structures"] = photographier(
            page, "/administration/structures", "admin-structures")
        captures["admin-structure"] = photographier(
            page, "/administration/structures/STR003", "admin-structure")
        captures["admin-praticiens"] = photographier(
            page, "/administration/praticiens", "admin-praticiens")
        page.goto(f"{BASE}/administration/praticiens", wait_until="networkidle")
        lien = page.query_selector("table tbody tr a")
        if lien:
            captures["admin-praticien"] = photographier(
                page, lien.get_attribute("href"), "admin-praticien")
        captures["admin-referentiels"] = photographier(
            page, "/administration/referentiels", "admin-referentiels")
        captures["admin-utilisateurs"] = photographier(
            page, "/administration/utilisateurs", "admin-utilisateurs")
        captures["admin-qualite"] = photographier(
            page, "/administration/qualite", "admin-qualite")
        contexte.close()

        # --- theme sombre et telephone
        contexte = navigateur.new_context(
            viewport={"width": 1440, "height": 1000}, device_scale_factor=2,
            locale="fr-FR", color_scheme="dark")
        page = contexte.new_page()
        connecter(page, *COMPTES["responsable"])
        captures["theme-sombre"] = photographier(
            page, "/statistiques/", "theme-sombre")
        contexte.close()

        contexte = navigateur.new_context(
            viewport={"width": 390, "height": 844}, device_scale_factor=2,
            locale="fr-FR", is_mobile=True, has_touch=True)
        page = contexte.new_page()
        connecter(page, *COMPTES["praticien"])
        captures["telephone-tableau"] = photographier(
            page, "/praticien/", "telephone-tableau", pleine_page=True)
        contexte.close()

        contexte = navigateur.new_context(
            viewport={"width": 390, "height": 844}, device_scale_factor=2,
            locale="fr-FR", is_mobile=True, has_touch=True)
        page = contexte.new_page()
        connecter(page, *COMPTES["accueil"])
        captures["telephone-patients"] = photographier(
            page, "/accueil/patients", "telephone-patients")
        contexte.close()

        navigateur.close()

    serveur.arreter()
    print(f"\n{len(captures)} captures ecrites dans {SORTIE}")
    return captures


if __name__ == "__main__":
    principal()

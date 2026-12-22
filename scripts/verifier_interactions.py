#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verifie que chaque commande de l'interface produit bien un effet.

L'audit general repere les boutons sans gestionnaire ; ce script verifie
l'inverse, plus difficile a voir : un bouton qui reagit mais dont rien ne
bouge a l'ecran, comme le bouton de menu qui ouvrait un panneau deja
visible.
"""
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

PORT = 5095
BASE = f"http://127.0.0.1:{PORT}"
ECHECS = []


def verifier(condition, libelle):
    print(("  ok   " if condition else "  ECHEC") + " " + libelle)
    if not condition:
        ECHECS.append(libelle)


def connecter(page, login, mdp):
    page.goto(f"{BASE}/connexion", wait_until="networkidle")
    page.fill("#login", login)
    page.fill("#motDePasse", mdp)
    page.click("button[type=submit]")
    page.wait_for_load_state("networkidle")


def largeur_contenu(page):
    return page.evaluate(
        "() => Math.round(document.querySelector('.contenu')"
        ".getBoundingClientRect().width)")


def principal():
    base = RACINE / "demo.sqlite"
    if not base.exists():
        demo_sqlite.construire(base)
    application = creer_application({
        "DB_ENGINE": "sqlite", "SQLITE_PATH": str(base),
        "SECRET_KEY": "x", "SESSION_COOKIE_SECURE": False, "DEBUG": False,
    })
    serveur = make_server("127.0.0.1", PORT, application, threaded=True)
    threading.Thread(target=serveur.serve_forever, daemon=True).start()

    with sync_playwright() as p:
        nav = p.chromium.launch()

        print("\nBouton de menu, grand ecran (1440 px)")
        ctx = nav.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        connecter(page, "admin", "Admin@2026")
        avant = largeur_contenu(page)
        page.click("[data-bascule-barre]")
        page.wait_for_timeout(450)
        replie = largeur_contenu(page)
        # Le gain est borne par la largeur maximale de la zone de lecture.
        verifier(replie > avant + 100,
                 f"le menu se replie et rend la place au contenu "
                 f"({avant} -> {replie} px)")
        page.click("[data-bascule-barre]")
        page.wait_for_timeout(450)
        verifier(abs(largeur_contenu(page) - avant) < 4,
                 "un second clic ramene le menu")
        page.click("[data-bascule-barre]")
        page.wait_for_timeout(400)
        page.goto(f"{BASE}/administration/structures", wait_until="networkidle")
        page.wait_for_timeout(250)
        verifier(page.evaluate(
            "() => document.querySelector('.application')"
            ".classList.contains('barre-repliee')"),
            "le choix est conserve d'une page a l'autre")
        ctx.close()

        print("\nBouton de menu, telephone (390 px)")
        ctx = nav.new_context(viewport={"width": 390, "height": 780})
        page = ctx.new_page()
        connecter(page, "admin", "Admin@2026")
        cache = page.evaluate(
            "() => document.querySelector('.barre').getBoundingClientRect().right")
        verifier(cache <= 1, "le menu est hors ecran au depart")
        page.click("[data-bascule-barre]")
        page.wait_for_timeout(400)
        verifier(page.evaluate(
            "() => document.querySelector('.barre').getBoundingClientRect().right")
            > 200, "le menu glisse a l'ecran")
        verifier(page.locator(".voile").count() == 1, "un voile couvre le contenu")
        # Le menu couvre le centre de l'ecran : on vise la bande de voile
        # restee visible a droite, la ou l'utilisateur tape pour fermer.
        page.mouse.click(372, 420)
        page.wait_for_timeout(400)
        verifier(page.evaluate(
            "() => document.querySelector('.barre').getBoundingClientRect().right")
            <= 1, "un clic sur le voile referme le menu")
        page.click("[data-bascule-barre]")
        page.wait_for_timeout(350)
        page.click(".barre a[href='/administration/structures']")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(300)
        verifier(page.evaluate(
            "() => document.querySelector('.barre').getBoundingClientRect().right")
            <= 1, "suivre un lien du menu le referme")
        ctx.close()

        print("\nBascule du theme")
        ctx = nav.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        connecter(page, "admin", "Admin@2026")
        fond = page.evaluate(
            "() => getComputedStyle(document.body).backgroundColor")
        page.click("[data-bascule-theme]")
        page.wait_for_timeout(250)
        verifier(page.evaluate(
            "() => getComputedStyle(document.body).backgroundColor") != fond,
            "le fond de page change de couleur")
        page.reload(wait_until="networkidle")
        verifier(page.evaluate(
            "() => document.documentElement.getAttribute('data-theme')") is not None,
            "le theme choisi survit au rechargement")
        ctx.close()

        print("\nFiltre de tableau et compteur de caracteres")
        ctx = nav.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        connecter(page, "admin", "Admin@2026")
        page.goto(f"{BASE}/administration/praticiens", wait_until="networkidle")
        champ = page.locator("[data-filtre]").first
        if champ.count():
            total = page.locator("tbody tr:visible").count()
            champ.fill("zzzzzz")
            page.wait_for_timeout(250)
            verifier(page.locator("tbody tr:visible").count() < total,
                     "le filtre reduit la liste")
            champ.fill("")
            page.wait_for_timeout(250)
            verifier(page.locator("tbody tr:visible").count() == total,
                     "vider le filtre restaure la liste")
        ctx.close()

        print("\nGraphiques")
        ctx = nav.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        connecter(page, "resp.national", "Resp@2026")
        page.goto(f"{BASE}/statistiques/", wait_until="networkidle")
        page.wait_for_timeout(400)
        etat = page.evaluate("""() => {
          const figures = [...document.querySelectorAll('[data-graphique]')];
          return figures.map(f => {
            const svg = f.querySelector('svg');
            if (!svg) return {vide: true};
            const boite = svg.getBoundingClientRect();
            const hors = [...svg.querySelectorAll('rect, circle, path')]
              .filter(e => { const r = e.getBoundingClientRect();
                 return r.height > 0 && (r.bottom > boite.bottom + 1
                                      || r.right > boite.right + 1); }).length;
            return {vide: false, hors: hors, hauteur: Math.round(boite.height)};
          });
        }""")
        verifier(len(etat) > 0 and all(not g["vide"] for g in etat),
                 f"les {len(etat)} graphiques de la page sont traces")
        verifier(all(g.get("hors", 0) == 0 for g in etat),
                 "aucune forme ne deborde de son cadre")
        ctx.close()

        nav.close()
    serveur.shutdown()

    print()
    if ECHECS:
        print(f"{len(ECHECS)} verification(s) en echec.")
        return 1
    print("Toutes les interactions verifiees repondent correctement.")
    return 0


if __name__ == "__main__":
    sys.exit(principal())

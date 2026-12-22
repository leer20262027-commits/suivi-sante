#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit automatique de l'interface.

Parcourt chaque page accessible a chaque profil et verifie :
  - l'absence d'erreur JavaScript dans la console,
  - que chaque lien interne repond sans erreur serveur,
  - que chaque bouton possede soit un formulaire, soit un gestionnaire,
  - que rien ne deborde horizontalement, en large comme en etroit.
"""
import sys
import threading
from collections import defaultdict
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(RACINE / "scripts"))

import demo_sqlite  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
from werkzeug.serving import make_server  # noqa: E402

from suivisante import creer_application  # noqa: E402

PORT = 5096
BASE = f"http://127.0.0.1:{PORT}"

COMPTES = [
    ("admin", "Admin@2026"),
    ("resp.national", "Resp@2026"),
    ("dr.pikine", "Praticien@2026"),
    ("labo.pikine", "Labo@2026"),
    ("accueil.pikine", "Accueil@2026"),
]

# Liens a ne pas suivre : ils terminent la session ou declenchent un envoi.
EXCLUS = ("/deconnexion", "mailto:", "tel:", "#", ".csv", "/export")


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

    anomalies = defaultdict(list)
    with sync_playwright() as p:
        navigateur = p.chromium.launch()
        for login, mdp in COMPTES:
            for largeur in (1440, 390):
                auditer_compte(navigateur, login, mdp, largeur, anomalies)
        navigateur.close()
    serveur.shutdown()

    if not anomalies:
        print("\nAucune anomalie detectee.")
        return 0
    print("\n=== ANOMALIES ===")
    for categorie, faits in sorted(anomalies.items()):
        print(f"\n[{categorie}] {len(faits)}")
        for fait in sorted(set(faits))[:40]:
            print("   ", fait)
    return 1


def auditer_compte(navigateur, login, mdp, largeur, anomalies):
    contexte = navigateur.new_context(viewport={"width": largeur, "height": 900})
    page = contexte.new_page()
    erreurs = []
    page.on("console", lambda m: erreurs.append(m.text)
            if m.type == "error" else None)
    page.on("pageerror", lambda e: erreurs.append(str(e)))

    page.goto(f"{BASE}/connexion", wait_until="networkidle")
    page.fill("#login", login)
    page.fill("#motDePasse", mdp)
    page.click("button[type=submit]")
    page.wait_for_load_state("networkidle")
    if "/connexion" in page.url:
        anomalies["connexion"].append(f"{login} : refuse")
        contexte.close()
        return

    vus, a_voir, familles = set(), [page.url], defaultdict(int)
    while a_voir and len(vus) < 60:
        url = a_voir.pop(0)
        chemin = url.replace(BASE, "") or "/"
        if chemin in vus or any(x in chemin for x in EXCLUS):
            continue
        # Les fiches se comptent par centaines et se ressemblent toutes :
        # deux exemplaires par famille d'adresse suffisent a l'audit.
        famille = "/".join(
            "N" if seg.isdigit() or (len(seg) > 8 and seg[-4:].isdigit()) else seg
            for seg in chemin.split("?")[0].split("/"))
        familles[famille] += 1
        if familles[famille] > 2:
            continue
        vus.add(chemin)
        reponse = page.goto(url, wait_until="networkidle")
        if reponse and reponse.status >= 400:
            anomalies["page en erreur"].append(
                f"{login} {chemin} -> HTTP {reponse.status}")
            continue
        page.wait_for_timeout(120)

        if erreurs:
            for e in erreurs:
                anomalies["erreur javascript"].append(f"{login} {chemin} : {e}")
            erreurs.clear()

        mesures = page.evaluate(ANALYSE)
        if mesures["debordement"] > 2:
            anomalies["debordement horizontal"].append(
                f"{chemin} ({largeur}px) : {mesures['debordement']}px, "
                f"coupable {mesures['coupable']}")
        for bouton in mesures["boutonsInertes"]:
            anomalies["bouton sans effet"].append(f"{chemin} : {bouton}")
        for champ in mesures["champsSansEtiquette"]:
            anomalies["champ sans etiquette"].append(f"{chemin} : {champ}")
        for petit in mesures["ciblesTropPetites"]:
            anomalies["cible tactile < 32px"].append(f"{chemin} ({largeur}) : {petit}")
        for lien in mesures["liens"]:
            if lien.startswith("/") and lien.split("?")[0] not in vus:
                a_voir.append(BASE + lien)

    contexte.close()


ANALYSE = r"""() => {
  const doc = document.documentElement;
  // debordement horizontal de la page
  let coupable = "";
  const debordement = Math.max(0, doc.scrollWidth - doc.clientWidth);
  if (debordement > 2) {
    let pire = 0;
    document.querySelectorAll('body *').forEach(el => {
      const r = el.getBoundingClientRect();
      if (r.width === 0) return;
      const sortie = r.right - doc.clientWidth;
      if (sortie > pire) { pire = sortie;
        coupable = el.tagName.toLowerCase() + '.' + (el.className || '').toString().slice(0, 40); }
    });
  }
  // boutons qui ne declenchent rien : ni formulaire, ni data-*, ni onclick
  const connus = ['data-bascule-barre','data-bascule-theme','data-confirmer',
                  'data-filtre','data-compteur','data-source-services'];
  const boutonsInertes = [];
  document.querySelectorAll('button').forEach(b => {
    if (b.type === 'submit' || b.type === 'reset') return;
    if (b.closest('form') && b.type !== 'button') return;
    if (connus.some(c => b.hasAttribute(c))) return;
    if (b.hasAttribute('onclick') || b.dataset.role) return;
    if (b.classList.contains('voile')) return;
    boutonsInertes.push((b.textContent || b.getAttribute('aria-label') || '?')
                        .trim().slice(0, 48) + ' [' + b.className.slice(0,30) + ']');
  });
  // champs sans etiquette associee
  const champsSansEtiquette = [];
  document.querySelectorAll('input, select, textarea').forEach(c => {
    if (c.type === 'hidden') return;
    const id = c.id;
    const etiquette = id && document.querySelector('label[for="' + CSS.escape(id) + '"]');
    if (!etiquette && !c.getAttribute('aria-label') && !c.closest('label')) {
      champsSansEtiquette.push((c.name || c.id || c.type));
    }
  });
  // cibles tactiles trop petites
  const ciblesTropPetites = [];
  if (window.innerWidth < 600) {
    document.querySelectorAll('button, a.bouton, input[type=checkbox]').forEach(e => {
      const r = e.getBoundingClientRect();
      if (r.width === 0 || r.height === 0) return;
      if (r.height < 32) {
        ciblesTropPetites.push((e.textContent||e.getAttribute('aria-label')||'?')
          .trim().slice(0,30) + ' h=' + Math.round(r.height));
      }
    });
  }
  const liens = [...document.querySelectorAll('a[href]')]
    .map(a => a.getAttribute('href'))
    .filter(h => h && h.startsWith('/'));
  return {debordement, coupable, boutonsInertes, champsSansEtiquette,
          ciblesTropPetites, liens: [...new Set(liens)]};
}"""


if __name__ == "__main__":
    sys.exit(principal())

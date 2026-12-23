#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Dessine le MCD et le MLD en SVG.

Les positions sont fixées à la main, mais les points d'ancrage des
liens et la place des cardinalités sont CALCULES : chaque trait part
exactement du bord de la forme et chaque cardinalité se pose à bonne
distance, ce qui évite les chevauchements.

Le MLD, lui, est entièrement dérivé de sql/01_schema.sql : colonnes,
clés primaires et clés etrangeres sont lues dans le script livre.

Usage :  python scripts/diagrammes.py
"""
import html as H
import math
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "scripts"))

from analyser_schema import analyser  # noqa: E402

SORTIE = RACINE / "docs" / "images"


# ------------------------------------------------------------ geometrie
class Forme:
    def __init__(self, genre, nom, cx, cy, rappel=False, proprietes=None):
        self.genre, self.nom, self.cx, self.cy = genre, nom, cx, cy
        self.rappel, self.proprietes = rappel, proprietes or []
        if genre == "entité":
            self.largeur = max(152, 10.4 * len(nom) + 34)
            self.hauteur = 48
        else:
            self.rx = max(62, 6.1 * len(nom) + 24)
            self.ry = 27

    def bord(self, dx, dy):
        norme = math.hypot(dx, dy) or 1
        ux, uy = dx / norme, dy / norme
        if self.genre == "entité":
            tx = (self.largeur / 2) / abs(ux) if abs(ux) > 1e-9 else 1e9
            ty = (self.hauteur / 2) / abs(uy) if abs(uy) > 1e-9 else 1e9
            t = min(tx, ty)
        else:
            t = 1 / math.sqrt((ux / self.rx) ** 2 + (uy / self.ry) ** 2)
        return self.cx + ux * t, self.cy + uy * t


def esc(texte):
    return H.escape(str(texte))


def dessiner(formes, liens, extras, largeur, hauteur, titre):
    sortie = [
        f'<svg viewBox="0 0 {largeur} {hauteur}" class="schéma" '
        f'rôle="img" aria-label="{esc(titre)}" '
        f'xmlns="http://www.w3.org/2000/svg">']

    for nom_a, carte_a, nom_b, carte_b in liens:
        a, b = formes[nom_a], formes[nom_b]
        dx, dy = b.cx - a.cx, b.cy - a.cy
        p1, p2 = a.bord(dx, dy), b.bord(-dx, -dy)
        norme = math.hypot(dx, dy) or 1
        ux, uy = dx / norme, dy / norme
        px, py = uy, -ux
        sortie.append(f'<line class="trait" x1="{p1[0]:.1f}" y1="{p1[1]:.1f}" '
                      f'x2="{p2[0]:.1f}" y2="{p2[1]:.1f}"/>')
        for (bx, by), carte, signe in ((p1, carte_a, 1), (p2, carte_b, -1)):
            if not carte:
                continue
            x = bx + signe * ux * 30 + px * 15
            y = by + signe * uy * 30 + py * 15
            sortie.append(f'<text class="carte" x="{x:.1f}" y="{y:.1f}">'
                          f'{esc(carte)}</text>')

    sortie.extend(extras)

    for forme in formes.values():
        if forme.genre == "entité":
            x = forme.cx - forme.largeur / 2
            y = forme.cy - forme.hauteur / 2
            classe = "entité rappel" if forme.rappel else "entité"
            sortie.append(f'<rect class="{classe}" x="{x:.1f}" y="{y:.1f}" '
                          f'width="{forme.largeur:.1f}" height="{forme.hauteur}" rx="4"/>')
            sortie.append(f'<text class="nom-entite" x="{forme.cx:.1f}" '
                          f'y="{forme.cy:.1f}">{esc(forme.nom)}</text>')
        else:
            sortie.append(f'<ellipse class="association" cx="{forme.cx:.1f}" '
                          f'cy="{forme.cy:.1f}" rx="{forme.rx:.1f}" ry="{forme.ry}"/>')
            sortie.append(f'<text class="nom-association" x="{forme.cx:.1f}" '
                          f'y="{forme.cy:.1f}">{esc(forme.nom)}</text>')
            for rang, propriete in enumerate(forme.proprietes):
                y = forme.cy + forme.ry + 17 + rang * 14
                sortie.append(f'<text class="propriété" x="{forme.cx:.1f}" '
                              f'y="{y:.1f}">{esc(propriete)}</text>')
    sortie.append("</svg>")
    return "\n".join(sortie)


def _formes(definitions):
    formes = {}
    for definition in definitions:
        genre, nom, cx, cy = definition[:4]
        rappel = definition[4] if len(definition) > 4 else False
        proprietes = definition[5] if len(definition) > 5 else None
        formes[nom] = Forme(genre, nom, cx, cy, rappel, proprietes)
    return formes


# =====================================================================
#  MCD - vue 1 : decoupage territorial et offre de soins
# =====================================================================
def mcd_vue1():
    formes = _formes([
        ("entité", "REGION", 150, 80),
        ("association", "CONTENIR", 440, 80),
        ("entité", "DEPARTEMENT", 760, 80),
        ("association", "SITUER", 760, 255),
        ("entité", "STRUCTURE_SANITAIRE", 760, 430),
        ("association", "CLASSER", 400, 430),
        ("entité", "TYPE_STRUCTURE", 140, 430),
        ("association", "RATTACHER", 1130, 430),
        ("association", "ORGANISER", 760, 600),
        ("entité", "SERVICE", 760, 745),
    ])
    liens = [
        ("REGION", "1,n", "CONTENIR", ""),
        ("CONTENIR", "", "DEPARTEMENT", "1,1"),
        ("DEPARTEMENT", "0,n", "SITUER", ""),
        ("SITUER", "", "STRUCTURE_SANITAIRE", "1,1"),
        ("TYPE_STRUCTURE", "0,n", "CLASSER", ""),
        ("CLASSER", "", "STRUCTURE_SANITAIRE", "1,1"),
        ("STRUCTURE_SANITAIRE", "1,n", "ORGANISER", ""),
        ("ORGANISER", "", "SERVICE", "1,1 (R)"),
    ]
    extras = [
        '<path class="trait" d="M 872 408 C 955 350 1035 362 1063 410"/>',
        '<path class="trait" d="M 872 452 C 955 510 1035 498 1063 450"/>',
        '<text class="carte" x="930" y="352">0,1</text>',
        '<text class="carte" x="930" y="516">0,n</text>',
        '<text class="role" x="936" y="374">est rattach\u00e9e \u00e0</text>',
        '<text class="role" x="936" y="498">est r\u00e9f\u00e9rence de</text>',
    ]
    return dessiner(formes, liens, extras, 1290, 800,
                    "MCD, vue 1 : découpage territorial et offre de soins")


# =====================================================================
#  MCD - vue 2 : personnel soignant
# =====================================================================
def mcd_vue2():
    formes = _formes([
        ("entité", "PRATICIEN", 180, 110),
        ("association", "DETENIR", 580, 110, False, ["dateObtention"]),
        ("entité", "SPECIALITE", 920, 110),
        ("association", "PORTER", 400, 330),
        ("entité", "AFFECTATION", 680, 330),
        ("association", "VISER", 940, 330),
        ("entité", "SERVICE", 1190, 330, True),
    ])
    liens = [
        ("PRATICIEN", "0,n", "DETENIR", ""),
        ("DETENIR", "", "SPECIALITE", "0,n"),
        ("PRATICIEN", "1,n", "PORTER", ""),
        ("PORTER", "", "AFFECTATION", "1,1"),
        ("AFFECTATION", "1,1", "VISER", ""),
        ("VISER", "", "SERVICE", "0,n"),
    ]
    extras = [
        '<text class="note-schema" x="680" y="392">'
        'dateDebutAffect, dateFinAffect</text>',
    ]
    return dessiner(formes, liens, extras, 1320, 430,
                    "MCD, vue 2 : personnel soignant")


# =====================================================================
#  MCD - vue 3 : l'acte de soin
# =====================================================================
def mcd_vue3():
    formes = _formes([
        ("entité", "PATIENT", 155, 430),
        ("association", "CONCERNER", 440, 430),
        ("entité", "CONSULTATION", 770, 430),
        ("entité", "PRATICIEN", 770, 95, True),
        ("association", "REALISER", 770, 265),
        ("entité", "SERVICE", 770, 790, True),
        ("association", "ACCUEILLIR", 770, 620),
        ("association", "DIAGNOSTIQUER", 1125, 225, False,
         ["typeDiagnostic", "stadeGravite"]),
        ("entité", "MALADIE", 1440, 225),
        ("association", "PRESCRIRE", 1125, 430, False,
         ["posologie", "dureeTraitement", "quantitePrescrite"]),
        ("entité", "MEDICAMENT", 1440, 430),
        ("association", "DEMANDER", 1125, 650, False,
         ["statutExamen", "dateRealisation", "valeurResultat", "interpretation"]),
        ("entité", "TYPE_EXAMEN", 1440, 650),
        ("association", "RESIDER", 155, 630),
        ("entité", "DEPARTEMENT", 155, 780, True),
    ])
    liens = [
        ("PATIENT", "0,n", "CONCERNER", ""),
        ("CONCERNER", "", "CONSULTATION", "1,1"),
        ("PRATICIEN", "0,n", "REALISER", ""),
        ("REALISER", "", "CONSULTATION", "1,1"),
        ("SERVICE", "0,n", "ACCUEILLIR", ""),
        ("ACCUEILLIR", "", "CONSULTATION", "1,1"),
        ("CONSULTATION", "0,n", "DIAGNOSTIQUER", ""),
        ("DIAGNOSTIQUER", "", "MALADIE", "0,n"),
        ("CONSULTATION", "0,n", "PRESCRIRE", ""),
        ("PRESCRIRE", "", "MEDICAMENT", "0,n"),
        ("CONSULTATION", "0,n", "DEMANDER", ""),
        ("DEMANDER", "", "TYPE_EXAMEN", "0,n"),
        ("PATIENT", "1,1", "RESIDER", ""),
        ("RESIDER", "", "DEPARTEMENT", "0,n"),
    ]
    return dessiner(formes, liens, [], 1570, 880,
                    "MCD, vue 3 : l'acte de soin")


# =====================================================================
#  MCD - vue 4 : comptes et profils
# =====================================================================
def mcd_vue4():
    formes = _formes([
        ("entité", "PROFIL", 160, 110),
        ("association", "POSSEDER", 460, 110),
        ("entité", "UTILISATEUR", 780, 110),
        ("association", "RATTACHER_CPT", 780, 290),
        ("entité", "SERVICE", 780, 450, True),
        ("association", "INCARNER", 1120, 110),
        ("entité", "PRATICIEN", 1400, 110, True),
    ])
    liens = [
        ("PROFIL", "0,n", "POSSEDER", ""),
        ("POSSEDER", "", "UTILISATEUR", "1,1"),
        ("UTILISATEUR", "0,1", "RATTACHER_CPT", ""),
        ("RATTACHER_CPT", "", "SERVICE", "0,n"),
        ("UTILISATEUR", "0,1", "INCARNER", ""),
        ("INCARNER", "", "PRATICIEN", "0,1"),
    ]
    return dessiner(formes, liens, [], 1540, 510,
                    "MCD, vue 4 : comptes et profils")


# =====================================================================
#  MLD : schema relationnel, derive du script SQL
# =====================================================================
ORDRE_MLD = [
    ["REGION", "DEPARTEMENT", "TYPE_STRUCTURE", "STRUCTURE_SANITAIRE", "SERVICE"],
    ["SPECIALITE", "PRATICIEN", "DETENIR", "AFFECTATION"],
    ["PATIENT", "CONSULTATION", "MALADIE", "DIAGNOSTIC"],
    ["MEDICAMENT", "PRESCRIPTION", "TYPE_EXAMEN", "EXAMEN"],
    ["PROFIL", "UTILISATEUR"],
]


def mld_texte():
    """
    Rend le MLD sous la forme textuelle du cours :
      RELATION (cle_primaire, attribut, #cle_etrangere)
    L'identifiant est souligné, la clé etrangere précédée d'un dièse.
    """
    tables = analyser()
    lignes = []
    for groupe in ORDRE_MLD:
        for nom in groupe:
            table = tables[nom]
            cle = table["cle_primaire"]
            etrangeres = {}
            for fk in table["etrangeres"]:
                for colonne in fk["colonnes"]:
                    etrangeres[colonne] = fk["table_cible"]
            morceaux = []
            for colonne in table["colonnes"]:
                if colonne["generee"]:
                    continue
                nom_colonne = colonne["nom"]
                texte = nom_colonne
                if nom_colonne in etrangeres:
                    texte = "#" + texte
                if nom_colonne in cle:
                    texte = f"<u>{texte}</u>"
                morceaux.append(texte)
            lignes.append({
                "relation": nom,
                "definition": f"{nom} ({', '.join(morceaux)})",
                "clé": ", ".join(cle),
                "etrangeres": [
                    {"colonnes": ", ".join(fk["colonnes"]),
                     "cible": fk["table_cible"],
                     "suppression": fk["on_delete"]}
                    for fk in table["etrangeres"]],
            })
    return lignes


FEUILLE_SCHEMA = """
.schéma { width: 100%; height: auto; display: block; }
.schéma .entité { fill: #ffffff; stroke: #0a5c51; stroke-width: 1.8; }
.schéma .entité.rappel { stroke: #94a5a2; stroke-dasharray: 5 4; }
.schéma .association { fill: #e0f0ec; stroke: #06544b; stroke-width: 1.4; }
.schéma .trait { stroke: #6b7d7a; stroke-width: 1.5; fill: none; }
.schéma .nom-entite { font-family: Inter, sans-serif; font-size: 15px;
  font-weight: 600; fill: #101e1c; text-anchor: middle;
  dominant-baseline: central; }
.schéma .nom-association { font-family: Inter, sans-serif; font-size: 13px;
  font-weight: 500; fill: #101e1c; text-anchor: middle;
  dominant-baseline: central; }
.schéma .propriété { font-family: "IBM Plex Mono", monospace; font-size: 11.5px;
  fill: #566a69; text-anchor: middle; }
.schéma .carte { font-family: "IBM Plex Mono", monospace; font-size: 12.5px;
  font-weight: 500; fill: #06544b; text-anchor: middle;
  dominant-baseline: central; }
.schéma .rôle { font-family: Inter, sans-serif; font-size: 11.5px;
  font-style: italic; fill: #566a69; text-anchor: middle; }
.schéma .note-schema { font-family: "IBM Plex Mono", monospace;
  font-size: 11.5px; fill: #566a69; text-anchor: middle; }
"""

VUES = {
    "mcd-vue1": ("Vue 1 - D\u00e9coupage territorial et offre de soins", mcd_vue1),
    "mcd-vue2": ("Vue 2 - Personnel soignant", mcd_vue2),
    "mcd-vue3": ("Vue 3 - L'acte de soin", mcd_vue3),
    "mcd-vue4": ("Vue 4 - Comptes et profils", mcd_vue4),
}


def ecrire_svg():
    SORTIE.mkdir(parents=True, exist_ok=True)
    chemins = {}
    for cle, (titre, fabrique) in VUES.items():
        contenu = fabrique()
        fichier = SORTIE / f"{cle}.svg"
        fichier.write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            + contenu.replace("<svg ", f'<svg style="background:#fff" ', 1)
              .replace("</svg>", f"<style>{FEUILLE_SCHEMA}</style></svg>"),
            encoding="utf-8")
        chemins[cle] = fichier
        print(f"  {fichier.name}")
    return chemins


if __name__ == "__main__":
    ecrire_svg()
    for ligne in mld_texte():
        print(ligne["definition"].replace("<u>", "").replace("</u>", ""))

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Produit les livrables documentaires du projet, au format PDF.

  1. le document de présentation (6 pages au maximum) ;
  2. le MCD, en PDF et en image ;
  3. le dossier des écrans ;
  4. le dossier de modélisation.

Tout ce qui peut être dérivé l'est : le dictionnaire de données, le
modèle logique et l'inventaire des contraintes sont lus dans
sql/01_schema.sql. Seuls les commentaires viennent de
scripts/contenu_modele.py.

Usage :  python scripts/documents.py
"""
import base64
import datetime as dt
import html as H
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(RACINE / "scripts"))

import contenu_modele as C  # noqa: E402
import diagrammes  # noqa: E402
from analyser_schema import analyser, resume  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

SORTIE = RACINE / "docs"
CAPTURES = RACINE / "captures"
AUJOURDHUI = dt.date.today()

NUMERO_EQUIPE = "EQUIPE_07"
AUTEURS = ["Safietou DEME", "David Landry AGNANGMA SANAM",
           "Parfait Jemmy Prodige NGOYI"]
LIEN_APPLICATION = "https://suivi-sante-fvae.onrender.com/"
LIEN_DEPOT = "https://github.com/leer20262027-commits/suivi-sante"
NOM_PROJET = "SuiviSante"
TITRE_PROJET = ("Conception d'une base de données de suivi des consultations "
                "et des patients dans les structures de santé")
ETABLISSEMENT = "ENSAE Sénégal - ISE 2e année"
COURS = "Bases de données 01 - B. D. DIACK"
ANNEE = "2026-2027"

TABLES = analyser()
RESUME = resume(TABLES)


def esc(texte):
    return H.escape(str(texte))


def image_base64(chemin):
    donnees = base64.b64encode(Path(chemin).read_bytes()).decode("ascii")
    suffixe = Path(chemin).suffix.lower()
    type_mime = {"svg": "image/svg+xml", "png": "image/png",
                 "jpg": "image/jpeg"}[suffixe.lstrip(".").replace("jpeg", "jpg")]
    return f"data:{type_mime};base64,{donnees}"


# =====================================================================
#  Feuille de style commune aux documents imprimes
# =====================================================================
STYLE = """
@page { size: A4; margin: 17mm 15mm 16mm; }

:root {
  /* Bleu marine de l'ecole, repris du document de presentation LaTeX.
     Les noms restent ceux d'origine pour ne rien casser ailleurs. */
  --vert-900:#132743; --vert-800:#1F3864; --vert-700:#1F3864;
  --vert-100:#d9e2f3; --vert-050:#f4f6fa;
  --encre:#1a1a1a; --doux:#3a3a3a; --faible:#6b7280;
  --trait:#dfe3ec; --trait-fort:#c8ceda;
  --soin:#0F5F4E;
  --alerte:#9a5b12; --alerte-fond:#fcf0dd;
  --danger:#a32020; --succes:#157a4a; --succes-fond:#e3f5ea;
}

* { box-sizing: border-box; }
body {
  margin: 0; color: var(--encre); background: #fff;
  font-family: "Latin Modern Roman", "CMU Serif", Georgia, serif;
  font-size: 10pt; line-height: 1.46;
  -webkit-print-color-adjust: exact; print-color-adjust: exact;
}
h1, h2, h3, h4 { margin: 0; }
p { margin: 0 0 .55em; }
ul, ol { margin: 0 0 .6em; padding-left: 1.1em; }
li { margin-bottom: .18em; }
a { color: var(--vert-700); }

.mono { font-family: "Latin Modern Mono", "Courier New", monospace;
        font-size: .92em; }
.doux { color: var(--doux); }
.faible { color: var(--faible); }
.petit { font-size: 8.6pt; }
.gras { font-weight: 650; }
.centre { text-align: center; }
.nombre { text-align: right; font-variant-numeric: tabular-nums; }

/* ------------------------------------------------- page de couverture */
.couverture {
  height: 252mm; display: flex; flex-direction: column;
  align-items: center; text-align: center;
  page-break-after: always;
}
.couverture-entete p { margin: 0; }
.couverture-entete .rep { font-size: 13pt; }
.couverture-entete .devise { font-size: 9pt; margin-bottom: 1.5mm; }
.couverture-entete .tutelle { font-size: 9.4pt; line-height: 1.35; }
.filet-court {
  width: 42mm; height: .4pt; background: var(--trait-fort);
  margin: 1.8mm auto;
}
.couverture .logo { display: block; margin: 1.6mm auto; }
.couverture .logo-armes { height: 17mm; }
.couverture .logo-ansd  { height: 12mm; }
.couverture .logo-ensae { height: 12mm; }

.couverture-titres { margin-top: 5mm; width: 100%; }
.bandeau-cours {
  background: var(--vert-700); color: #fff; font-weight: 700;
  font-size: 12pt; padding: 1.6mm 4mm; border-radius: .6mm;
  width: 72%; margin: 0 auto;
}
.bandeau-titre {
  border: 1pt solid var(--vert-700); color: var(--vert-700);
  font-weight: 700; font-size: 12.5pt; line-height: 1.3;
  padding: 2.6mm 5mm; border-radius: .6mm;
  width: 90%; margin: 3mm auto 0;
}
.couverture-sous {
  font-size: 10pt; font-style: italic; color: var(--doux);
  margin-top: 3mm;
}

.couverture-chiffres {
  display: grid; grid-template-columns: repeat(4, 1fr); gap: 4mm;
  margin-top: 7mm; width: 92%;
}
.couverture-chiffre {
  border-top: 1.2pt solid var(--vert-700); padding-top: 1.6mm;
}
.couverture-chiffre b { display: block; font-size: 16pt; font-weight: 700;
  color: var(--vert-700); }
.couverture-chiffre span { font-size: 7.6pt; text-transform: uppercase;
  letter-spacing: .06em; color: var(--faible); }

.couverture-signatures {
  margin-top: auto; width: 100%; display: flex;
  justify-content: space-between; text-align: left; font-size: 9.6pt;
}
.couverture-signatures .droite { text-align: right; }
.couverture-signatures .intitulé {
  font-weight: 700; font-style: italic; margin-bottom: 1.6mm;
}
.couverture-signatures p { margin: 0; line-height: 1.5; }

.couverture-date {
  margin-top: 7mm; background: var(--vert-700); color: #fff;
  font-weight: 700; font-size: 10pt; padding: 1.3mm 7mm;
  border-radius: .6mm;
}
.couverture-bas {
  margin-top: 6mm; padding-top: 2.5mm; width: 100%;
  border-top: .5pt solid var(--trait);
  display: flex; justify-content: space-between;
  font-size: 8.4pt; color: var(--faible);
}

/* ------------------------------------------------------------ sections */
.section { page-break-inside: auto; }
.section + .section { margin-top: 7mm; }
.saut { page-break-before: always; }
.insécable { page-break-inside: avoid; }

.titre-section {
  display: flex; align-items: center; gap: 3mm;
  border-bottom: 1.3px solid var(--vert-700); padding-bottom: 1.8mm;
  margin-bottom: 3.5mm;
}
/* Carre bleu portant le numéro : même repère que dans le document de
   présentation, pour que les quatre livrables se reconnaissent. */
.titre-section .numéro {
  display: inline-flex; align-items: center; justify-content: center;
  min-width: 7mm; height: 7mm; padding: 0 1mm;
  background: var(--vert-700); color: #fff;
  font-size: 8.6pt; font-weight: 700; border-radius: .6mm;
}
.titre-section h2 { font-size: 13.5pt; font-weight: 700;
  color: var(--vert-700); }

h3.sous-titre {
  font-size: 10.8pt; font-weight: 700; margin: 4.5mm 0 1.8mm;
  color: var(--vert-800);
}
h4.sous-sous-titre {
  font-size: 9.6pt; font-weight: 650; margin: 3mm 0 1.2mm;
}

.chapeau {
  font-size: 10pt; color: var(--doux); margin-bottom: 3.5mm;
  max-width: 150mm;
}

/* -------------------------------------------------------------- blocs */
.encadre {
  border: 1px solid var(--trait-fort); border-radius: 3px;
  padding: 3.5mm 4mm; margin: 3mm 0; background: #fcfdfd;
}
.encadre-titre {
  font-size: 8.4pt; text-transform: uppercase; letter-spacing: .08em;
  color: var(--vert-700); font-weight: 650; margin-bottom: 1.5mm;
}
.encadre.attention { background: var(--alerte-fond); border-color: #e8cfa5; }
.encadre.attention .encadre-titre { color: var(--alerte); }
.encadre.reussite { background: var(--succes-fond); border-color: #b7e0c6; }
.encadre.reussite .encadre-titre { color: var(--succes); }

.grille-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 4mm; }
.grille-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 4mm; }

.jeton {
  font-family: "Latin Modern Mono", monospace; font-size: .86em;
  background: var(--vert-050); border: 1px solid var(--vert-100);
  border-radius: 2px; padding: 0 .3em; color: var(--vert-800);
}

/* ----------------------------------------------------------- tableaux */
table.doc {
  width: 100%; border-collapse: collapse; font-size: 8.6pt;
  margin: 2mm 0 3mm;
}
table.doc { border-top: 1pt solid var(--vert-700);
            border-bottom: 1pt solid var(--vert-700); }
table.doc thead th {
  background: var(--vert-700); text-align: left; font-weight: 700;
  font-size: 8.2pt; color: #fff; padding: 1.5mm 2mm;
}
table.doc tbody td {
  padding: 1.4mm 2mm; border-bottom: .5px solid var(--trait);
  vertical-align: top;
}
table.doc tbody tr { page-break-inside: avoid; }
table.doc thead { display: table-header-group; }
table.doc td.code { font-family: "Latin Modern Mono", monospace; font-size: 8pt;
  white-space: nowrap; }
table.doc.serree tbody td { padding: 1mm 2mm; }

.table-relation { margin-bottom: 4mm; page-break-inside: avoid; }
.table-relation > .entete-relation {
  display: flex; align-items: baseline; justify-content: space-between;
  gap: 3mm; border-left: 2px solid var(--vert-700); padding-left: 2.5mm;
  margin-bottom: 1.2mm;
}
.entete-relation h4 { font-size: 10pt; font-weight: 650;
  font-family: "Latin Modern Mono", monospace; }
.entete-relation .rôle { font-size: 8pt; color: var(--faible); }

/* ----------------------------------------------------------- schémas */
figure { margin: 3mm 0 5mm; page-break-inside: avoid; }
figure img { width: 100%; height: auto; display: block;
  border: 1px solid var(--trait); border-radius: 3px; }
figcaption { font-size: 8.2pt; color: var(--faible); margin-top: 1.5mm; }

.legende-schema {
  display: flex; flex-wrap: wrap; gap: 5mm; font-size: 8.2pt;
  color: var(--doux); margin-top: 2mm;
}
.legende-schema b { color: var(--encre); }

/* ------------------------------------------------------------ écrans */
.écran { page-break-inside: avoid; margin-bottom: 6mm; }
.ecran-entete {
  display: flex; align-items: baseline; gap: 2.5mm; margin-bottom: 1.5mm;
  border-bottom: 1px solid var(--trait); padding-bottom: 1.2mm;
}
.ecran-numero {
  font-family: "Latin Modern Mono", monospace; font-size: 8.4pt;
  color: var(--vert-700); font-weight: 500;
}
.ecran-entete h3 { font-size: 10.5pt; font-weight: 650; }
.ecran-profil {
  margin-left: auto; font-size: 7.8pt; text-transform: uppercase;
  letter-spacing: .06em; color: #fff; background: var(--vert-700);
  padding: .4mm 2mm; border-radius: 8px; white-space: nowrap;
}
.écran img {
  width: 100%; border: 1px solid var(--trait-fort); border-radius: 3px;
  display: block; margin-top: 2mm;
}
.écran p { font-size: 8.8pt; color: var(--doux); margin-top: 1.5mm; }
.écran.téléphone img { width: 62mm; margin-inline: auto; }

/* --------------------------------------------------------- sommaire */
.sommaire { margin-top: 4mm; }
.sommaire-ligne {
  display: flex; align-items: baseline; gap: 2mm; padding: 1.1mm 0;
  border-bottom: .5px dotted var(--trait-fort); font-size: 9.4pt;
}
.sommaire-ligne .numéro {
  font-family: "Latin Modern Mono", monospace; color: var(--vert-700);
  min-width: 9mm;
}
.sommaire-ligne .titre { flex: 1; }

/* Le schéma du document de présentation doit tenir sur une page */
.figure-compacte figure { margin: 2mm 0 3mm; }
.figure-compacte .schéma { max-height: 74mm; width: auto; max-width: 100%;
  margin-inline: auto; }
.figure-compacte figure { display: flex; flex-direction: column; }
"""

POLICES = """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=Inter:wght@400;500;600;700&display=swap">
"""


def page_html(titre, corps, style_additionnel=""):
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><title>{esc(titre)}</title>
{POLICES}
<style>{STYLE}{diagrammes.FEUILLE_SCHEMA}{style_additionnel}</style>
</head><body>{corps}</body></html>"""


# =====================================================================
#  Elements reutilisables
# =====================================================================
def _logo(nom):
    """Encode un logo en data URI : la page est chargée par set_content,
    sans dossier de référence, donc aucun chemin relatif ne fonctionne."""
    fichier = RACINE / "docs" / "logos" / f"{nom}.png"
    if not fichier.exists():
        return ""
    donnees = base64.b64encode(fichier.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{donnees}"


def couverture(sous_titre, chiffres, mention=""):
    """Page de garde officielle, identique pour les quatre livrables.

    Elle reprend la mise en page du document de présentation compose en
    LaTeX : en-tête de la République, logos, bandeaux bleus, auteurs.
    """
    cases = "".join(
        f'<div class="couverture-chiffre"><b>{esc(valeur)}</b>'
        f'<span>{esc(libelle)}</span></div>'
        for valeur, libelle in chiffres)
    auteurs = "<br>".join(esc(a) for a in AUTEURS)
    return f"""
<div class="couverture">
  <div class="couverture-entete">
    <p class="rep">République du Sénégal</p>
    <p class="devise">Un peuple - Un but - Une foi</p>
    <div class="filet-court"></div>
    <p class="tutelle">Ministère de l'Économie, du Plan et de la Coopération</p>
    <img class="logo logo-armes" src="{_logo('armoiries')}" alt="">
    <div class="filet-court"></div>
    <p class="tutelle">Agence nationale de la Statistique et de la Démographie (ANSD)</p>
    <img class="logo logo-ansd" src="{_logo('ansd')}" alt="">
    <div class="filet-court"></div>
    <p class="tutelle">École nationale de la Statistique et de l'Analyse économique<br>
       Pierre Ndiaye (ENSAE - Dakar)</p>
    <img class="logo logo-ensae" src="{_logo('ensae')}" alt="">
  </div>

  <div class="couverture-titres">
    <div class="bandeau-cours">Bases de données 01</div>
    <div class="bandeau-titre">{esc(TITRE_PROJET)}</div>
    <p class="couverture-sous">{esc(sous_titre)}</p>
  </div>

  <div class="couverture-chiffres">{cases}</div>
  {mention}

  <div class="couverture-signatures">
    <div>
      <p class="intitule">Rédigé par :</p>
      <p>{auteurs}</p>
    </div>
    <div class="droite">
      <p class="intitule">Sous la supervision de :</p>
      <p>M. B. D. DIACK</p>
    </div>
  </div>

  <div class="couverture-date">Décembre 2026</div>

  <div class="couverture-bas">
    <span>Équipe 7 &middot; ISE 2e année &middot; {esc(ANNEE)}</span>
    <span>{esc(NOM_PROJET)} &middot; base MySQL 8, application Flask</span>
  </div>
</div>"""


def titre_section(numero, titre):
    return (f'<div class="titre-section"><span class="numero">{esc(numero)}</span>'
            f'<h2>{esc(titre)}</h2></div>')


def figure_schema(cle, legende):
    titre, fabrique = diagrammes.VUES[cle]
    svg = fabrique()
    return (f'<figure>{svg}<figcaption><b>{esc(titre)}.</b> '
            f'{esc(legende)}</figcaption></figure>')


LEGENDE_MCD = """
<div class="legende-schema">
  <span><b>Rectangle</b> : entité</span>
  <span><b>Ellipse</b> : association</span>
  <span><b>x,y</b> : cardinalités minimale et maximale</span>
  <span><b>(R)</b> : identification relative</span>
  <span><b>Trait pointille</b> : entité rappelée d'une autre vue</span>
  <span><b>Sous l'ellipse</b> : propriétés portées par l'association</span>
</div>"""


def table_regles():
    lignes = "".join(
        f'<tr><td class="code">{esc(code)}</td><td>{esc(enonce)}</td></tr>'
        for code, enonce in C.REGLES)
    return (f'<table class="doc"><thead><tr><th style="width:16mm">Code</th>'
            f'<th>Énoncé</th></tr></thead><tbody>{lignes}</tbody></table>')


def table_associations():
    lignes = ""
    for (nom, e1, c1, e2, c2, proprietes, genre, lecture, regles) in C.ASSOCIATIONS_MCD:
        lignes += (
            f'<tr><td class="code">{esc(nom)}</td>'
            f'<td class="code">{esc(e1)} ({esc(c1)})<br>{esc(e2)} ({esc(c2)})</td>'
            f'<td class="code">{esc(", ".join(proprietes)) if proprietes else "aucune"}</td>'
            f'<td>{esc(genre)}</td><td>{esc(lecture)}</td>'
            f'<td class="code">{esc(regles)}</td></tr>')
    return (f'<table class="doc"><thead><tr><th>Association</th>'
            f'<th>Entités et cardinalités</th><th>Propriétés portées</th>'
            f'<th>Type de lien</th><th>Lecture</th><th>RG</th></tr></thead>'
            f'<tbody>{lignes}</tbody></table>')


def dictionnaire_relation(nom):
    table = TABLES[nom]
    cle = table["cle_primaire"]
    etrangeres = {}
    for fk in table["etrangeres"]:
        for colonne in fk["colonnes"]:
            etrangeres[colonne] = fk["table_cible"]

    lignes = ""
    for colonne in table["colonnes"]:
        nature = []
        if colonne["nom"] in cle:
            nature.append("clé primaire")
        if colonne["nom"] in etrangeres:
            nature.append(f"clé etrangere vers {etrangeres[colonne['nom']]}")
        if colonne["generee"]:
            nature.append("colonne générée")
        if colonne["auto"]:
            nature.append("auto-incrementee")
        if colonne["obligatoire"] and not nature:
            nature.append("obligatoire")
        elif colonne["obligatoire"]:
            nature.append("obligatoire")
        commentaire = C.COMMENTAIRES.get(f"{nom}.{colonne['nom']}", "")
        lignes += (
            f'<tr><td class="code">{esc(colonne["nom"])}</td>'
            f'<td class="code">{esc(colonne["type"])}</td>'
            f'<td class="petit">{esc(", ".join(nature) or "facultatif")}</td>'
            f'<td>{esc(commentaire)}</td></tr>')

    contraintes = []
    for verification in table["verifications"]:
        contraintes.append(f'CHECK {verification["expression"]}')
    for unique in table["uniques"]:
        contraintes.append(f'UNIQUE ({", ".join(unique["colonnes"])})')
    for index in table["index"]:
        contraintes.append(
            f'INDEX {index["nom"]} ({", ".join(index["colonnes"])})')
    bloc_contraintes = ""
    if contraintes:
        bloc_contraintes = (
            '<p class="petit faible" style="margin-top:-1mm">'
            + "<br>".join(f'<span class="mono">{esc(c)}</span>'
                          for c in contraintes) + "</p>")

    return f"""
<div class="table-relation">
  <div class="entete-relation">
    <h4>{esc(nom)}</h4>
    <span class="role">{esc(C.ROLES.get(nom, ""))} &middot;
      clé : {esc(", ".join(cle))}</span>
  </div>
  <table class="doc serree"><thead><tr>
    <th style="width:34mm">Propriété</th><th style="width:24mm">Type</th>
    <th style="width:38mm">Nature</th><th>Commentaire</th>
  </tr></thead><tbody>{lignes}</tbody></table>
  {bloc_contraintes}
</div>"""


def table_mld():
    lignes = ""
    for relation in diagrammes.mld_texte():
        fk = "<br>".join(
            f'{esc(e["colonnes"])} &rarr; {esc(e["cible"])} '
            f'<span class="faible">({esc(e["suppression"])})</span>'
            for e in relation["etrangeres"]) or '<span class="faible">aucune</span>'
        lignes += (f'<tr><td class="mono" style="font-size:8pt">'
                   f'{relation["definition"]}</td>'
                   f'<td class="petit">{fk}</td></tr>')
    return (f'<table class="doc"><thead><tr><th>Relation</th>'
            f'<th style="width:52mm">Clés etrangeres et règle de suppression</th>'
            f'</tr></thead><tbody>{lignes}</tbody></table>')


def table_dependances():
    lignes = "".join(
        f'<tr><td class="code">{esc(relation)}</td>'
        f'<td class="mono" style="font-size:8pt">{esc(df)}</td></tr>'
        for relation, df in C.DEPENDANCES)
    return (f'<table class="doc"><thead><tr><th style="width:36mm">Relation</th>'
            f'<th>Dépendances fonctionnelles élémentaires et directes</th>'
            f'</tr></thead><tbody>{lignes}</tbody></table>')


def inventaire_contraintes():
    lignes = ""
    for nom, table in TABLES.items():
        for fk in table["etrangeres"]:
            lignes += (
                f'<tr><td class="code">{esc(nom)}</td>'
                f'<td class="code">{esc(fk["nom"])}</td>'
                f'<td class="code">{esc(", ".join(fk["colonnes"]))}</td>'
                f'<td class="code">{esc(fk["table_cible"])}</td>'
                f'<td>{esc(fk["on_delete"])}</td>'
                f'<td>{esc(fk["on_update"])}</td></tr>')
    return (f'<table class="doc serree"><thead><tr><th>Relation</th>'
            f'<th>Contrainte</th><th>Colonne(s)</th><th>Référence</th>'
            f'<th>ON DELETE</th><th>ON UPDATE</th></tr></thead>'
            f'<tbody>{lignes}</tbody></table>')


# =====================================================================
#  Document 1 : presentation du projet (6 pages maximum)
# =====================================================================
def document_presentation():
    chiffres = [
        (RESUME["tables"], "tables"),
        (RESUME["cles_etrangeres"], "clés etrangeres"),
        ("6", "vues"),
        ("5", "profils"),
    ]
    corps = [couverture("Document de présentation du projet", chiffres)]

    # --- page 2 : contexte et perimetre
    corps.append(f"""
<section class="section">
  {titre_section("01", "Contexte et problème pose")}
  <p class="chapeau">Les structures de santé enregistrent chaque jour des
  consultations sur des registres papier. Les données existent, mais elles
  ne sont pas exploitables : impossible de savoir rapidement quelles sont les
  premières causes de consultation d'une région, combien de tests du
  paludisme reviennent positifs, ou si un patient a déjà été vu ailleurs.</p>

  <p>Le projet consacre cette chaîne : une base de données relationnelle qui
  enregistre l'acte de soin au moment ou il a lieu, et une application qui
  donne a chaque métier l'écran dont il a besoin. Le modèle a été conçu pour
  qu'une question statistique trouve sa réponse par simple parcours des
  associations, sans ajouter une seule colonne.</p>

  <h3 class="sous-titre">Périmètre retenu</h3>
  <div class="grille-2">
    <div>
      <h4 class="sous-sous-titre">Ce que le modèle couvre</h4>
      <ul>
        <li>le découpage territorial et l'offre de soins, de la case de santé
          à l'établissement public de santé ;</li>
        <li>le personnel soignant, ses spécialités et l'historique de ses
          affectations ;</li>
        <li>le patient, son identité et son département de résidence ;</li>
        <li>la consultation, ses constantes vitales, ses diagnostics codes en
          CIM-10, son ordonnance et ses examens ;</li>
        <li>les comptes utilisateurs et leurs cinq profils.</li>
      </ul>
    </div>
    <div>
      <h4 class="sous-sous-titre">Ce qu'il ne couvre pas, volontairement</h4>
      <ul>
        <li>l'hospitalisation et les rendez-vous : le modèle s'arrêté à la
          consultation externe ;</li>
        <li>la facturation et les stocks de pharmacie ;</li>
        <li>l'historisation des tarifs d'examens.</li>
      </ul>
      <p class="petit faible">Ces exclusions sont des choix, pas des oublis.
      Chacune se traite par ajout d'entités, sans remettre en cause
      l'existant.</p>
    </div>
  </div>

  <div class="encadre">
    <p class="encadre-titre">Les quatre questions qui ont guide la conception</p>
    <ol style="margin-bottom:0">
      <li>Quelles sont les premières causes de consultation, par région et par
        mois ?</li>
      <li>Quel est le taux de positivité du test de diagnostic rapide du
        paludisme ?</li>
      <li>Quelle est la charge de travail réelle de chaque structure ?</li>
      <li>Un patient est-il soigne dans son département de résidence ?</li>
    </ol>
  </div>
</section>""")

    # --- page 3 : le modele
    corps.append(f"""
<section class="section saut">
  {titre_section("02", "Le modèle conceptuel")}
  <p class="chapeau">Quinze entités et dix-neuf associations, deduites de
  vingt-deux règles de gestion. Le modèle complet est présente en quatre vues
  dans le document MCD ; voici celle qui porte l'acte de soin.</p>

  <div class="figure-compacte">
  {figure_schema("mcd-vue3", "La consultation concentre trois liens fonctionnels : un patient, un praticien, un service. Trois associations maillées portent l'information clinique.")}
  </div>
  {LEGENDE_MCD}

  <h3 class="sous-titre">Les trois décisions structurantes</h3>
  <div class="grille-3">
    <div class="encadre">
      <p class="encadre-titre">Le service porte le lieu</p>
      <p class="petit" style="margin-bottom:0">Une consultation est rattachée
      à un service, pas à une structure. La structure, le département et la
      région s'en déduisent par jointure. Aucun libelle n'est recopié, donc
      aucune incohérence possible.</p>
    </div>
    <div class="encadre">
      <p class="encadre-titre">L'affectation est une entité</p>
      <p class="petit" style="margin-bottom:0">Les mutations du personnel sont
      datees et conservées. On sait donc reconstituer qui exercait ou, à n'importe quelle date passée, ce qu'une simple clé etrangere
      interdirait.</p>
    </div>
    <div class="encadre">
      <p class="encadre-titre">Les listes sont fermées</p>
      <p class="petit" style="margin-bottom:0">L'interpretation d'un examen
      prend l'une de cinq valeurs. C'est cette contrainte qui rend un taux de
      positivité calculable : avec un texte libre, l'indicateur serait hors
      d'atteinte.</p>
    </div>
  </div>

  <p style="margin-top:3mm">Les règles de passage du cours ont été appliquées
  sans exception, y compris le lien identifiant d'ORGANISER qui fait entrer
  <span class="jeton">codeStructure</span> dans la clé primaire de SERVICE. Le
  schéma obtenu compte <b>{RESUME["tables"]} relations</b>,
  <b>{RESUME["cles_etrangeres"]} clés etrangeres</b>,
  <b>{RESUME["contraintes_check"]} contraintes CHECK</b>,
  <b>{RESUME["contraintes_unique"]} contraintes d'unicité</b> et
  <b>{RESUME["index"]} index</b>. Il est en forme normale de Boyce-Codd ; la
  démonstration relation par relation figure dans le dossier de
  modélisation.</p>
</section>""")

    # --- page 4 : l'application
    corps.append(f"""
<section class="section saut">
  {titre_section("03", "L'application et ses cinq profils")}
  <p class="chapeau">Chaque métier a ses écrans. Le cloisonnement n'est pas un
  masquage d'affichage : le périmètre de chaque profil est inscrit dans la
  clause WHERE des requêtes, et double par une politique de droits au niveau
  du SGBD.</p>

  <table class="doc">
    <thead><tr><th style="width:34mm">Profil</th><th>Ce qu'il voit et fait</th>
      <th style="width:44mm">Ce qui lui est refusé</th></tr></thead>
    <tbody>
      <tr><td class="gras">Agent d'accueil</td>
        <td>Enregistre et recherche les patients, corrige une identité.</td>
        <td>Aucun motif, aucun diagnostic, aucune prescription.</td></tr>
      <tr><td class="gras">Praticien</td>
        <td>Réalisé les consultations, pose les diagnostics CIM-10, prescrit,
          demande les examens, imprime l'ordonnance.</td>
        <td>La gestion des comptes et des référentiels.</td></tr>
      <tr><td class="gras">Technicien de laboratoire</td>
        <td>Saisit les résultats des examens demandes dans sa structure.</td>
        <td>Les examens des autres structures, le dossier médical complet.</td></tr>
      <tr><td class="gras">Responsable sanitaire</td>
        <td>Lit les indicateurs agrégés, la morbidité par région, l'activité
          des structures, exporte en CSV.</td>
        <td>Tout accès nominatif : aucun nom de patient ne lui parvient.</td></tr>
      <tr><td class="gras">Administrateur</td>
        <td>Gère les structures, le personnel, les référentiels, les comptes,
          et relance les contrôles d'intégrité.</td>
        <td>Rien, mais toutes ses actions passent par les mêmes contraintes.</td></tr>
    </tbody>
  </table>

  <div class="grille-2">
    <figure style="margin-top:2mm">
      <img src="{image_base64(CAPTURES / 'praticien-consultation.png')}" alt="Écran de consultation">
      <figcaption>Praticien : diagnostics, ordonnance et examens d'une
      consultation.</figcaption>
    </figure>
    <figure style="margin-top:2mm">
      <img src="{image_base64(CAPTURES / 'stats-tableau.png')}" alt="Tableau de bord sanitaire">
      <figcaption>Responsable : indicateurs agrégés et veille des maladies a
      déclaration obligatoire.</figcaption>
    </figure>
  </div>
</section>""")

    # --- page 5 : la base en service
    corps.append(f"""
<section class="section saut">
  {titre_section("04", "Ce que la base garantit")}
  <p class="chapeau">Une règle de gestion qui n'est écrite que dans un rapport
  n'est pas une règle. Chacune est portée par un mécanisme précis, et le
  dernier écran de l'application les rejoue en direct.</p>

  <table class="doc">
    <thead><tr><th style="width:16mm">Règle</th><th>Énoncé abrege</th>
      <th style="width:62mm">Mécanisme qui la garantit</th></tr></thead>
    <tbody>
      <tr><td class="code">RG08</td><td>Un patient n'est enregistré qu'une fois</td>
        <td>Index de détection des doublons et contrôle à la saisie</td></tr>
      <tr><td class="code">RG12</td><td>Au plus un diagnostic principal par consultation</td>
        <td>Colonne générée et index unique, sans déclencheur</td></tr>
      <tr><td class="code">RG14</td><td>Un médicament ne figure qu'une fois par ordonnance</td>
        <td>Clé primaire de PRESCRIPTION</td></tr>
      <tr><td class="code">RG16</td><td>Rien de calculable n'est stocké</td>
        <td>Absence de colonne age et imc, vérifiée par un test</td></tr>
      <tr><td class="code">RG17</td><td>Un patient avec historique ne s'efface pas</td>
        <td>Clé etrangere ON DELETE RESTRICT</td></tr>
      <tr><td class="code">RG19</td><td>Le praticien doit être affecté au service ce jour-la</td>
        <td>Déclencheur, double par un contrôle applicatif</td></tr>
      <tr><td class="code">RG20</td><td>Pas deux consultations à la même minute</td>
        <td>Index unique (idPatient, dateHeureConsult)</td></tr>
    </tbody>
  </table>

  <div class="grille-2">
    <div class="encadre reussite">
      <p class="encadre-titre">Vérification sur les données livrées</p>
      <p class="petit" style="margin-bottom:0">Les six contrôles d'intégrité
      renvoient zéro anomalie sur le jeu de données de démonstration
      (520 patients, 1 141 consultations). Les 71 tests automatises passent,
      dont un parcours complet accueil &rarr; praticien &rarr; laboratoire.</p>
    </div>
    <div class="encadre attention">
      <p class="encadre-titre">Limite connue du formalisme</p>
      <p class="petit" style="margin-bottom:0">Trois règles ne se dessinent pas
      sur un modèle Entité-Association : RG19, RG07 et RG15. Elles exigent des
      déclencheurs. Un hébergement mutualise gratuit les refuse (erreur #1419,
      privilège SUPER) ; la couche applicative prend alors le relais, et les
      tests le prouvent.</p>
    </div>
  </div>

  <h3 class="sous-titre">Sécurité</h3>
  <ul>
    <li>Aucun mot de passe en clair : la base ne contient qu'une empreinte
      PBKDF2-SHA256 à 260 000 itérations.</li>
    <li>Toutes les requêtes sont préparées : aucune valeur n'est concaténée
      dans une chaîne SQL.</li>
    <li>Chaque écriture exige un jeton anti-CSRF valide.</li>
    <li>Aucun identifiant de connexion dans le dépôt : le fichier
      <span class="jeton">.env</span> est exclu, et les valeurs de production
      sont saisies dans l'hébergeur.</li>
    <li>Deux comptes MySQL distincts sont prévus : l'application ne peut pas
      modifier le schéma, et le compte statistique n'à de droits que sur les
      vues agrégées.</li>
  </ul>
</section>""")

    # --- page 6 : livrables
    corps.append(f"""
<section class="section saut">
  {titre_section("05", "Livrables, mise en service et suites")}

  <h3 class="sous-titre">Ce qui est livré</h3>
  <table class="doc">
    <thead><tr><th style="width:62mm">Livrable</th><th>Contenu</th></tr></thead>
    <tbody>
      <tr><td class="gras">Document de présentation</td>
        <td>Le présent document, six pages.</td></tr>
      <tr><td class="gras">MCD</td>
        <td>Quatre vues commentées, la table des associations et leurs
          cardinalités, au format PDF et image.</td></tr>
      <tr><td class="gras">Dossier de modélisation</td>
        <td>Règles de gestion, dictionnaire des données des
          {RESUME["colonnes"]} propriétés, MLD, dépendances fonctionnelles,
          normalisation jusqu'à la BCNF, inventaire des contraintes, politique
          de droits, revue critique du premier modèle.</td></tr>
      <tr><td class="gras">Dossier des écrans</td>
        <td>Les écrans de l'application, par profil, avec leur rôle.</td></tr>
      <tr><td class="gras">Scripts SQL</td>
        <td>Schéma, jeu de données, vues, déclencheurs, bibliothèque de
          52 requêtes commentées, droits d'accès.</td></tr>
      <tr><td class="gras">Application</td>
        <td>Code source complet, tests automatises, guide de déploiement.</td></tr>
    </tbody>
  </table>

  <h3 class="sous-titre">Mise en service</h3>
  <ol>
    <li>Créer une base MySQL, puis importer dans phpMyAdmin, dans cet ordre :
      <span class="jeton">01_schema.sql</span>,
      <span class="jeton">02_donnees.sql</span>,
      <span class="jeton">03_vues.sql</span>. Le script
      <span class="jeton">04_declencheurs.sql</span> est facultatif : il
      échoue sur un hébergement sans privilège SUPER, sans dommage pour la
      base.</li>
    <li>Publier le code sur GitHub. Le fichier
      <span class="jeton">.gitignore</span> empêche la publication des
      identifiants.</li>
    <li>Déployer sur Render en service web Python, commande de démarrage
      <span class="jeton">gunicorn app:app</span>, et saisir les variables
      d'environnement de connexion. Le point de contrôle
      <span class="jeton">/santé</span> indique si la base répond.</li>
  </ol>

  <h3 class="sous-titre">Suites possibles</h3>
  <div class="grille-2">
    <ul>
      <li>ajouter l'hospitalisation par une entité SEJOUR liée à la
        consultation d'entrée ;</li>
      <li>historiser les tarifs d'examens pour reconstituer une facture
        ancienne ;</li>
      <li>ouvrir une interface de collecte hors ligne pour les postes de santé
        sans connexion permanente.</li>
    </ul>
    <ul>
      <li>brancher un outil de restitution sur les vues agrégées, sans donner
        accès aux tables nominatives ;</li>
      <li>partitionner CONSULTATION par année lorsque la volumetrie
        l'exigera ;</li>
      <li>ajouter un journal des accès aux dossiers médicaux.</li>
    </ul>
  </div>

  <div class="encadre">
    <p class="encadre-titre">Ce que ce projet a appris à l'équipe</p>
    <p style="margin-bottom:0">Une base de données bien conçue ne se juge pas a
    la beaute de son diagramme, mais au nombre d'erreurs qu'elle rend
    impossibles. Les décisions qui ont le plus compte ici ne sont pas les plus
    visibles : fermer une liste de valeurs, refuser de stocker un age,
    transformer une association en entité. Chacune ferme la porte a une
    incohérence qu'aucune relecture humaine n'aurait rattrapée.</p>
  </div>
</section>""")

    return page_html("Présentation du projet", "".join(corps))


# =====================================================================
#  Document 2 : le MCD
# =====================================================================
def document_mcd():
    chiffres = [(len(C.ENTITES_MCD), "entités"),
                (len(C.ASSOCIATIONS_MCD), "associations"),
                ("4", "liens n:m"), (len(C.REGLES), "règles de gestion")]
    corps = [couverture("Modèle conceptuel de données", chiffres)]

    corps.append(f"""
<section class="section">
  {titre_section("01", "Lecture du modèle")}
  <p class="chapeau">Le modèle est présente en quatre vues complémentaires
  pour rester lisible. Il s'agit d'un seul et même modèle : les entités qui
  apparaissent dans plusieurs vues sont dessinées en trait pointille
  lorsqu'elles sont simplement rappelées.</p>
  {LEGENDE_MCD}

  <h3 class="sous-titre">Les entités et leur identifiant</h3>
  <table class="doc"><thead><tr><th style="width:62mm">Entité</th>
    <th>Identifiant</th><th>Rôle</th></tr></thead><tbody>
  {"".join(f'<tr><td class="code gras">{esc(nom)}</td>'
           f'<td class="code">{esc(identifiant)}</td>'
           f'<td class="petit">{esc(C.ROLES.get(nom, ""))}</td></tr>'
           for nom, identifiant in C.ENTITES_MCD)}
  </tbody></table>
</section>

<section class="section saut">
  {titre_section("02", "Vue 1 - Découpage territorial et offre de soins")}
  {figure_schema("mcd-vue1", "RATTACHER est une association réflexive : elle représente la pyramide sanitaire, ou une case de santé référence un poste, qui référence un centre, qui référence un hôpital.")}
  <p>Le lien <span class="jeton">1,1 (R)</span> entre ORGANISER et SERVICE est
  un lien identifiant : un service n'existe pas sans sa structure et son code
  n'est unique qu'à l'intérieur de celle-ci. Au passage au relationnel,
  <span class="jeton">codeStructure</span> entrera donc dans la clé primaire
  de SERVICE, et non comme simple clé etrangere.</p>
</section>

<section class="section saut">
  {titre_section("03", "Vue 2 - Personnel soignant")}
  {figure_schema("mcd-vue2", "AFFECTATION est une entité, et non une association : c'est ce qui permet de conserver l'historique complet des mutations.")}
  <p>DETENIR est une association maillée porteuse de la date d'obtention du
  diplôme : cette date dépend du couple praticien-specialite, et de rien
  d'autre. AFFECTATION, en revanche, est une entité à part entière. Ce choix
  est explique dans le dossier de modélisation.</p>
</section>

<section class="section saut">
  {titre_section("04", "Vue 3 - L'acte de soin")}
  {figure_schema("mcd-vue3", "Coeur du modèle. Trois liens fonctionnels arrivent sur CONSULTATION, trois associations maillées en partent.")}
</section>

<section class="section saut">
  {titre_section("05", "Vue 4 - Comptes et profils")}
  {figure_schema("mcd-vue4", "Les profils applicatifs sont modélisés, et non codes en dur : ajouter un profil ne demande aucune modification de schéma.")}
</section>

<section class="section saut">
  {titre_section("06", "Les associations, une par une")}
  <p class="chapeau">Lecture dans les deux sens, propriétés portées et règle de
  gestion d'origine. Les cardinalités maximales commandent le passage au
  modèle relationnel ; les cardinalités minimales expriment les contraintes
  d'intégrité.</p>
  {table_associations()}
</section>

<section class="section saut">
  {titre_section("07", "Les règles de gestion dont le modèle découle")}
  {table_regles()}
</section>""")

    return page_html("MCD - SuiviSante", "".join(corps))


# =====================================================================
#  Document 3 : dossier des ecrans
# =====================================================================
def document_ecrans():
    chiffres = [(len([e for e in C.ECRANS]), "écrans"), ("5", "profils"),
                ("2", "thèmes"), ("1", "mise en page d'impression")]
    corps = [couverture("Dossier des écrans", chiffres)]

    corps.append(f"""
<section class="section">
  {titre_section("01", "Principes d'interface")}
  <p class="chapeau">L'interface a été écrite à la main, sans framework. Une
  page de l'application pèse moins de trente kilo-octets de feuille de style
  et de script, ce qui compte sur la connexion d'un poste de santé.</p>
  <div class="grille-2">
    <div>
      <h4 class="sous-sous-titre">Ce qui guide la mise en page</h4>
      <ul>
        <li>les écrans sont denses : un soignant doit voir l'essentiel sans
          faire défiler la page ;</li>
        <li>les identifiants, codes CIM-10 et matricules sont en caractère à
          chasse fixe, pour être lus et dictés sans erreur ;</li>
        <li>l'état d'un examen ou d'un diagnostic est porté par une forme et
          une couleur, jamais par la couleur seule ;</li>
        <li>chaque écran rappelle la règle de gestion qu'il applique : c'est
          aussi un outil pédagogique.</li>
      </ul>
    </div>
    <div>
      <h4 class="sous-sous-titre">Accessibilité et confort</h4>
      <ul>
        <li>thème clair et thème sombre, suivant le réglage du poste ;</li>
        <li>navigation au clavier avec un trait de mise au point visible ;</li>
        <li>lien d'évitement vers le contenu principal ;</li>
        <li>mise en page adaptée au téléphone, la barre latérale devenant un
          panneau coulissant ;</li>
        <li>feuille de style d'impression dédiée pour l'ordonnance ;</li>
        <li>animations désactivées si le système le demande.</li>
      </ul>
    </div>
  </div>
</section>""")

    images = {chemin.stem: chemin for chemin in sorted(CAPTURES.glob("*.png"))}
    numero = 0
    blocs = []
    for cle, titre, profil, description in C.ECRANS:
        if cle not in images:
            continue
        numero += 1
        blocs.append(f"""
<div class="ecran">
  <div class="ecran-entete">
    <span class="ecran-numero">E{numero:02d}</span>
    <h3>{esc(titre)}</h3>
    <span class="ecran-profil">{esc(profil)}</span>
  </div>
  <img src="{image_base64(images[cle])}" alt="{esc(titre)}">
  <p>{esc(description)}</p>
</div>""")

    corps.append(f'<section class="section saut">'
                 f'{titre_section("02", "Les écrans, par profil")}'
                 + "".join(blocs) + "</section>")

    supplements = []
    for cle, titre, description in [
        ("theme-sombre", "Thème sombre",
         "Les couleurs sont définies une seule fois sous forme de variables ; "
         "le thème sombre ne fait que les redéfinir. Aucune règle de composant "
         "ne contient de couleur en dur."),
        ("telephone-tableau", "Téléphone - journée du praticien",
         "Sous 960 pixels, la barre latérale devient un panneau coulissant et "
         "les grilles passent sur une colonne."),
        ("telephone-patients", "Téléphone - liste des patients",
         "Les tableaux larges défilent horizontalement dans leur propre "
         "conteneur : la page, elle, ne défile jamais de cote."),
    ]:
        if cle in images:
            classe = "écran téléphone" if cle.startswith("téléphone") else "écran"
            supplements.append(f"""
<div class="{classe}">
  <div class="ecran-entete"><h3>{esc(titre)}</h3></div>
  <img src="{image_base64(images[cle])}" alt="{esc(titre)}">
  <p>{esc(description)}</p>
</div>""")

    corps.append(f'<section class="section saut">'
                 f'{titre_section("03", "Thème sombre et téléphone")}'
                 + "".join(supplements) + "</section>")

    return page_html("Dossier des écrans - SuiviSante", "".join(corps))


# =====================================================================
#  Document 4 : dossier de modelisation
# =====================================================================
def document_modelisation():
    chiffres = [(RESUME["tables"], "relations"),
                (RESUME["colonnes"], "propriétés"),
                (RESUME["contraintes_check"], "contraintes CHECK"),
                (len(C.REGLES), "règles de gestion")]
    corps = [couverture("Dossier de modélisation", chiffres)]

    sommaire = [
        ("01", "Démarche et règles de gestion"),
        ("02", "Dictionnaire des données"),
        ("03", "Modèle conceptuel de données"),
        ("04", "Passage au modèle logique"),
        ("05", "Dépendances fonctionnelles et normalisation"),
        ("06", "Contraintes d'intégrité"),
        ("07", "Index et performance"),
        ("08", "Droits d'accès et confidentialité"),
        ("09", "Revue critique du premier modèle"),
        ("10", "Vérification sur les données"),
    ]
    corps.append(
        '<section class="section"><div class="titre-section">'
        '<h2>Sommaire</h2></div><div class="sommaire">'
        + "".join(f'<div class="sommaire-ligne"><span class="numero">{n}</span>'
                  f'<span class="titre">{esc(t)}</span></div>'
                  for n, t in sommaire)
        + "</div></section>")

    # --- 01
    corps.append(f"""
<section class="section saut">
  {titre_section("01", "Démarche et règles de gestion")}
  <p class="chapeau">La conception part des règles de gestion, pas du
  diagramme. Chaque cardinalité du modèle renvoie à l'une des vingt-deux
  règles ci-dessous, ce qui rend le modèle vérifiable ligne par ligne au lieu
  d'être une affaire d'intuition.</p>

  <h3 class="sous-titre">Les cinq étapes suivies</h3>
  <ol>
    <li>recueil des règles de gestion auprès du métier, et numérotation ;</li>
    <li>construction du dictionnaire des données, en éliminant les synonymes
      et les homonymes ;</li>
    <li>modèle conceptuel : entités, associations, cardinalités ;</li>
    <li>passage au modèle logique par les règles du cours, puis vérification
      des formes normales ;</li>
    <li>implantation, jeu de données, et contrôles qui prouvent que les règles
      tiennent.</li>
  </ol>

  {table_regles()}
</section>""")

    # --- 02 dictionnaire
    dictionnaires = "".join(dictionnaire_relation(nom) for nom in TABLES)
    corps.append(f"""
<section class="section saut">
  {titre_section("02", "Dictionnaire des données")}
  <p class="chapeau">Les {RESUME["colonnes"]} propriétés du modèle, regroupées
  par relation. Conformément aux règles du cours, les noms sont mono-values et
  non décomposables, il n'existe ni homonyme ni synonyme, les identifiants sont
  précises et les commentaires sont pertinents. Ce dictionnaire est
  <b>génère à partir du script</b> <span class="jeton">sql/01_schema.sql</span> :
  il ne peut pas diverger de la base livrée, et un test automatise vérifie que
  chaque propriété y figure.</p>
  {dictionnaires}
</section>""")

    # --- 03 MCD
    corps.append(f"""
<section class="section saut">
  {titre_section("03", "Modèle conceptuel de données")}
  {LEGENDE_MCD}
  {figure_schema("mcd-vue1", "Découpage territorial et offre de soins.")}
  {figure_schema("mcd-vue2", "Personnel soignant, spécialités et affectations historisées.")}
  {figure_schema("mcd-vue3", "L'acte de soin.")}
  {figure_schema("mcd-vue4", "Comptes et profils applicatifs.")}
  <h3 class="sous-titre">Les associations</h3>
  {table_associations()}
</section>""")

    # --- 04 MLD
    corps.append(f"""
<section class="section saut">
  {titre_section("04", "Passage au modèle logique")}
  <p class="chapeau">Les règles de passage du chapitre 3 ont été appliquées
  sans exception. Elles se résument ainsi : une entité devient une relation ;
  une association dont une cardinalité maximale vaut 1 disparaît au profit
  d'une migration de clé dans la relation du cote 1 ; une association maillée
  devient une relation dont la clé est la concaténation des identifiants
  participants, augmentée de ses propriétés portées.</p>

  <h3 class="sous-titre">Application au modèle</h3>
  <table class="doc">
    <thead><tr><th style="width:44mm">Cas du cours</th>
      <th style="width:52mm">Associations concernées</th>
      <th>Résultat</th></tr></thead>
    <tbody>
      <tr><td>Cardinalité maximale 1, sans propriété</td>
        <td class="code">CONTENIR, SITUER, CLASSER, RESIDER, CONCERNER,
          REALISER, ACCUEILLIR, PORTER, VISER, POSSEDER</td>
        <td>Pas de table : migration de la clé vers la relation du cote 1,
          en clé etrangere NOT NULL quand la cardinalité minimale vaut 1.</td></tr>
      <tr><td>Cardinalité maximale 1, clé etrangere facultative</td>
        <td class="code">RATTACHER, RATTACHER_CPT, INCARNER</td>
        <td>Clé etrangere acceptant la valeur NULL. RATTACHER étant réflexive,
          la clé etrangere pointe vers la même relation.</td></tr>
      <tr><td>Lien identifiant (R)</td>
        <td class="code">ORGANISER</td>
        <td>La clé etrangere <span class="jeton">codeStructure</span> entre
          dans la clé primaire de SERVICE, qui devient
          <span class="jeton">(codeStructure, codeService)</span>.</td></tr>
      <tr><td>Association maillée n:m</td>
        <td class="code">DETENIR, DIAGNOSTIQUER, PRESCRIRE, DEMANDER</td>
        <td>Quatre relations : DETENIR, DIAGNOSTIC, PRESCRIPTION et EXAMEN,
          de clé composée, portant leurs propriétés.</td></tr>
    </tbody>
  </table>

  <h3 class="sous-titre">Le schéma relationnel</h3>
  <p class="petit faible">Convention : l'identifiant est souligné, la clé
  etrangere précédée d'un dièse.</p>
  {table_mld()}
</section>""")

    # --- 05 DF et normalisation
    normalisation = "".join(
        f'<tr><td class="code gras">{esc(niveau)}</td><td>{esc(critere)}</td>'
        f'<td>{esc(verification)}</td></tr>'
        for niveau, critere, verification in C.NORMALISATION)
    calculees = "".join(
        f'<tr><td class="gras">{esc(nom)}</td><td>{esc(source)}</td>'
        f'<td class="mono petit">{esc(formule)}</td></tr>'
        for nom, source, formule in C.DONNEES_CALCULEES)

    corps.append(f"""
<section class="section saut">
  {titre_section("05", "Dépendances fonctionnelles et normalisation")}
  <p class="chapeau">Une dépendance fonctionnelle doit être élémentaire,
  c'est-à-dire que l'intégralité de la source détermine le but, et directe,
  c'est-à-dire non obtenue par transitivité. Les dépendances ci-dessous
  respectent ces deux conditions.</p>
  {table_dependances()}

  <h3 class="sous-titre">Vérification des formes normales</h3>
  <table class="doc"><thead><tr><th style="width:16mm">Niveau</th>
    <th style="width:52mm">Critère</th><th>Vérification sur ce modèle</th>
  </tr></thead><tbody>{normalisation}</tbody></table>

  <h3 class="sous-titre">Les anomalies que la normalisation évite</h3>
  <div class="grille-2">
    <div class="encadre">
      <p class="encadre-titre">Insertion</p>
      <p class="petit" style="margin-bottom:0">Un médicament, une maladie ou
      une structure s'enregistrent sans attendre qu'une consultation existe :
      les référentiels sont des relations autonomes.</p>
    </div>
    <div class="encadre">
      <p class="encadre-titre">Modification</p>
      <p class="petit" style="margin-bottom:0">Corriger la dénomination d'un
      médicament ou le nom d'une région se fait à un seul endroit. Aucune ligne
      de consultation ne recopie ces libelles.</p>
    </div>
    <div class="encadre">
      <p class="encadre-titre">Suppression</p>
      <p class="petit" style="margin-bottom:0">Supprimer une consultation
      n'efface ni le patient, ni le praticien, ni les référentiels. Supprimer
      un patient qui a des consultations est interdit.</p>
    </div>
    <div class="encadre">
      <p class="encadre-titre">Incohérence</p>
      <p class="petit" style="margin-bottom:0">Aucune donnée dérivable n'est
      stockée : il est donc impossible qu'un age enregistre contredise une date
      de naissance.</p>
    </div>
  </div>

  <h3 class="sous-titre">Les données calculées, jamais stockées</h3>
  <table class="doc"><thead><tr><th style="width:46mm">Donnée</th>
    <th style="width:48mm">Calculée à partir de</th><th>Expression</th>
  </tr></thead><tbody>{calculees}</tbody></table>
</section>""")

    # --- 06 contraintes
    hors_mcd = "".join(
        f'<tr><td class="code">{esc(code)}</td><td>{esc(enonce)}</td>'
        f'<td>{esc(mecanisme)}</td></tr>'
        for code, enonce, mecanisme in C.CONTRAINTES_HORS_MCD)

    corps.append(f"""
<section class="section saut">
  {titre_section("06", "Contraintes d'intégrité")}
  <p class="chapeau">Le cours distingue trois contraintes structurelles :
  l'intégrité de domaine, l'intégrité de clé et l'intégrité référentielle.
  Le modèle les utilise toutes les trois, et y ajoute des déclencheurs pour
  ce que le formalisme ne sait pas exprimer.</p>

  <h3 class="sous-titre">Intégrité de domaine</h3>
  <p>{RESUME["contraintes_check"]} contraintes CHECK encadrent les valeurs
  admissibles : sexe limite à M ou F, temperature entre 30 et 45 degrés, poids
  entre 0,5 et 300 kilogrammes, tension systolique supérieure à la
  diastolique, interpretation d'examen choisie dans une liste de cinq valeurs,
  durée de traitement entre 1 et 365 jours. Le détail figure sous chaque
  relation du dictionnaire des données.</p>

  <h3 class="sous-titre">Intégrité de clé</h3>
  <p>Chaque relation possède une clé primaire, non nulle et unique.
  {RESUME["contraintes_unique"]} contraintes d'unicité protègent en outre les
  clés candidates : le nom d'une région, le courriel d'un praticien, le login
  d'un compte, le couple patient et horodatage d'une consultation.</p>

  <h3 class="sous-titre">Intégrité référentielle</h3>
  <p>{RESUME["cles_etrangeres"]} clés etrangeres, chacune avec une règle de
  suppression choisie et non subie :</p>
  <ul>
    <li><span class="jeton">RESTRICT</span> protège ce qui ne doit jamais
      disparaître par ricochet : un patient qui a des consultations, un
      référentiel utilise ;</li>
    <li><span class="jeton">CASCADE</span> n'est employé que pour les éléments
      qui n'existent pas sans leur parent : les services d'une structure, les
      diagnostics, prescriptions et examens d'une consultation ;</li>
    <li><span class="jeton">SET NULL</span> sert aux liens facultatifs : la
      structure de référence, le technicien ayant saisi un résultat.</li>
  </ul>
  {inventaire_contraintes()}

  <h3 class="sous-titre">Ce qu'un modèle Entité-Association ne sait pas dire</h3>
  <p>C'est la limite reconnue du formalisme, et elle mérite d'être exposée
  plutôt que dissimulée.</p>
  <table class="doc"><thead><tr><th style="width:16mm">Règle</th>
    <th style="width:62mm">Contrainte</th><th>Mécanisme retenu</th>
  </tr></thead><tbody>{hors_mcd}</tbody></table>

  <div class="encadre attention">
    <p class="encadre-titre">Déclencheurs et hébergement gratuit</p>
    <p style="margin-bottom:0">La création de déclencheurs exige le privilège
    SUPER, qui n'est pas accorde sur un hébergement mutualise gratuit :
    l'import de <span class="jeton">04_declencheurs.sql</span> échoue alors
    avec l'erreur #1419, sans abîmer la base. Les règles concernées restent
    garanties par la couche applicative, et les tests automatises le
    vérifient. Ce point est à signaler à la soutenance : il illustre
    exactement pourquoi une règle de gestion doit être portée par plusieurs
    couches.</p>
  </div>
</section>""")

    # --- 07 index
    index_lignes = ""
    for nom, table in TABLES.items():
        for index in table["index"]:
            index_lignes += (
                f'<tr><td class="code">{esc(nom)}</td>'
                f'<td class="code">{esc(index["nom"])}</td>'
                f'<td class="code">{esc(", ".join(index["colonnes"]))}</td></tr>')

    corps.append(f"""
<section class="section saut">
  {titre_section("07", "Index et performance")}
  <p class="chapeau">Un index accéléré la lecture et ralentit l'écriture : il
  ne s'en pose donc pas partout. Les {RESUME["index"]} index déclarés
  correspondent chacun à une requête réelle de l'application.</p>
  <table class="doc serree"><thead><tr><th style="width:52mm">Relation</th>
    <th style="width:52mm">Index</th><th>Colonnes</th></tr></thead>
    <tbody>{index_lignes}</tbody></table>
  <p>Les index de clés etrangeres rendent les jointures efficaces.
  <span class="jeton">ix_patient_nom</span> sert la recherche du guichet,
  <span class="jeton">ix_patient_doublon</span> la détection des doublons,
  <span class="jeton">ix_consultation_date</span> les agrégations mensuelles
  et <span class="jeton">ix_examen_statut</span> la file d'attente du
  laboratoire. Le plan d'exécution se vérifie avec
  <span class="jeton">EXPLAIN</span>, requête R50 du fichier de requêtes.</p>
</section>""")

    # --- 08 droits
    corps.append(f"""
<section class="section saut">
  {titre_section("08", "Droits d'accès et confidentialité")}
  <p class="chapeau">Un dossier médical est une donnée sensible. La
  confidentialité repose sur deux niveaux qu'il ne faut pas confondre.</p>

  <h3 class="sous-titre">Niveau 1 : les profils applicatifs</h3>
  <p>Portes par les relations PROFIL et UTILISATEUR, vérifiés par un
  décorateur place devant chaque route. Une route non décorée n'existe pas, ce
  qui évite l'oubli silencieux. Le périmètre de données est inscrit dans la
  clause WHERE : un technicien de laboratoire ne voit pas les examens d'une
  autre structure parce que la requête ne les lui renvoie pas, et non parce
  qu'ils sont masques à l'écran.</p>

  <h3 class="sous-titre">Niveau 2 : les comptes MySQL</h3>
  <p>Deuxième ligne de défense, valable même si l'application est contournée.
  Quatre comptes sont prévus dans <span class="jeton">sql/06_droits.sql</span> :</p>
  <table class="doc">
    <thead><tr><th style="width:32mm">Compte</th><th>Droits</th>
      <th style="width:58mm">Raison</th></tr></thead>
    <tbody>
      <tr><td class="code">ss_app</td>
        <td>SELECT, INSERT, UPDATE, DELETE sur les tables de soin ;
          lecture seule sur les référentiels</td>
        <td>Aucune application ne doit pouvoir supprimer une table ni modifier
          un référentiel.</td></tr>
      <tr><td class="code">ss_statisticien</td>
        <td>SELECT sur les seules vues agrégées</td>
        <td>Le statisticien n'a jamais besoin d'un nom de patient. La vue est
          ici un instrument de confidentialité.</td></tr>
      <tr><td class="code">ss_lecture</td>
        <td>SELECT, LOCK TABLES, SHOW VIEW</td>
        <td>Audit et sauvegarde logique.</td></tr>
      <tr><td class="code">ss_admin</td>
        <td>Tous droits, depuis la machine locale uniquement</td>
        <td>Un compte d'administration ne s'expose jamais depuis l'extérieur.</td></tr>
    </tbody>
  </table>
  <p class="petit faible">Sur un hébergement mutualise gratuit, la création de
  comptes MySQL est refusée (erreur #1227). Ce script fait alors partie du
  dossier de conception sans être exécute : il expose la politique retenue.</p>

  <h3 class="sous-titre">Protection des mots de passe</h3>
  <p>La colonne <span class="jeton">motDePasseHash</span> contient une
  empreinte PBKDF2-SHA256 à 260 000 itérations, avec sel. Le mot de passe en
  clair n'existe nulle part : ni en base, ni dans les journaux, ni dans le
  code. Une fuite de la table UTILISATEUR ne livre aucun mot de passe
  utilisable.</p>

  <h3 class="sous-titre">Sauvegarde</h3>
  <p>Une base hébergée gratuitement est supprimée au bout de trente jours.
  L'export SQL depuis phpMyAdmin, conserve hors ligne, recrée la base entière
  en une seule importation. La procédure figure en fin de
  <span class="jeton">sql/06_droits.sql</span>.</p>
</section>""")

    # --- 09 revue critique
    corrections = "".join(
        f'<tr><td class="gras">{esc(titre)}</td><td>{esc(constat)}</td>'
        f'<td>{esc(decision)}</td></tr>'
        for titre, constat, decision in C.CORRECTIONS)

    corps.append(f"""
<section class="section saut">
  {titre_section("09", "Revue critique du premier modèle")}
  <p class="chapeau">Un premier MCD avait été produit le 11 novembre 2026. Il
  a été relu de façon critique avant d'être implante. Six points ont été
  corriges ; les consigner vaut mieux que de les effacer, parce qu'ils
  expliquent le modèle actuel.</p>
  <table class="doc"><thead><tr><th style="width:46mm">Point</th>
    <th style="width:62mm">Constat</th><th>Décision</th></tr></thead>
    <tbody>{corrections}</tbody></table>

  <div class="encadre">
    <p class="encadre-titre">Une nuance sur AFFECTER</p>
    <p style="margin-bottom:0">La critique du premier modèle portait sur un
    point de formalisme : en MERISE, l'identifiant d'une association est la
    concaténation des identifiants des entités participantes, et y ajouter une
    date en sort. Au niveau relationnel, en revanche, une clé
    <span class="jeton">(matricule, codeStructure, codeService,
    dateDebutAffect)</span> aurait parfaitement fonctionne, et le cours
    lui-même place une date dans la clé de la relation VENTE. Le passage à une
    entité AFFECTATION n'était donc pas une correction d'erreur fonctionnelle,
    mais un gain de clarté et de maniabilité : l'application peut designer une
    affectation par son identifiant au lieu de manipuler quatre colonnes à
    chaque clôture. Mieux vaut dire cela que de prétendre avoir corrige une
    faute qui n'en était pas tout à fait une.</p>
  </div>
</section>""")

    # --- 10 verification
    choix = "".join(
        f'<tr><td class="gras" style="width:38mm">{esc(sujet)}</td>'
        f'<td style="width:52mm">{esc(decision)}</td><td>{esc(raison)}</td></tr>'
        for sujet, decision, raison in C.CHOIX_TECHNIQUES)

    corps.append(f"""
<section class="section saut">
  {titre_section("10", "Vérification sur les données")}
  <p class="chapeau">Un modèle ne vaut que s'il tient à l'épreuve des données.
  Le jeu de démonstration compte 520 patients et 1 141 consultations, repartis
  sur les quatorze régions du Sénégal, avec de vrais codes CIM-10. Les
  personnes sont fictives.</p>

  <h3 class="sous-titre">Contrôles d'intégrité</h3>
  <p>Six requêtes de contrôle, rassemblées dans la section G de
  <span class="jeton">sql/05_requetes.sql</span> et rejouées en direct par
  l'écran d'administration, doivent toutes renvoyer zéro ligne : consultations
  dont le praticien n'était pas affecté au service, consultations à plusieurs
  diagnostics principaux, affectations qui se chevauchent, examens réalisés
  sans interpretation, praticiens sans affectation, fiches patients en
  doublon. Sur les données livrées, les six renvoient zéro.</p>

  <h3 class="sous-titre">Tests automatises</h3>
  <p>71 tests tournent sur une copie construite à partir des mêmes scripts SQL
  que ceux importes dans phpMyAdmin. Tester le vrai schéma, et non un schéma
  simplifie, est le seul moyen pour qu'un test prouve quelque chose. Ils
  couvrent l'authentification, le cloisonnement des cinq profils, chaque règle
  de gestion, le refus par la base des opérations interdites, et un parcours
  complet du patient, de l'accueil au laboratoire.</p>

  <h3 class="sous-titre">Choix techniques et leurs raisons</h3>
  <table class="doc"><thead><tr><th>Sujet</th><th>Décision</th>
    <th>Raison</th></tr></thead><tbody>{choix}</tbody></table>
</section>""")

    return page_html("Dossier de modélisation - SuiviSante", "".join(corps))


# =====================================================================
#  Rendu PDF
# =====================================================================
PIED = """
<div style="font-family:"Latin Modern Roman",Georgia,serif;font-size:7.5pt;color:#6b7d7a;
            width:100%;padding:0 15mm;display:flex;justify-content:space-between;">
  <span>__TITRE__</span>
  <span>page <span class="pageNumber"></span> / <span class="totalPages"></span></span>
</div>"""


def ecrire_pdf(navigateur, html, cible, titre_pied):
    page = navigateur.new_page()
    page.set_content(html, wait_until="networkidle")
    page.emulate_media(media="print")
    page.wait_for_timeout(400)
    page.pdf(path=str(cible), format="A4", print_background=True,
             display_header_footer=True,
             header_template="<div></div>",
             footer_template=PIED.replace("__TITRE__", H.escape(titre_pied)),
             margin={"top": "17mm", "bottom": "16mm",
                     "left": "15mm", "right": "15mm"})
    page.close()
    taille = cible.stat().st_size / 1024
    print(f"  {cible.name:<62} {taille:>6.0f} Ko")


def image_mcd(navigateur):
    """Le MCD en une seule image, pour le livrable 'MCD (image ou PDF)'."""
    vues = "".join(
        f'<section style="margin-bottom:26px">'
        f'<h2 style="font-family:"Latin Modern Roman",Georgia,serif;font-size:17px;'
        f'margin:0 0 8px;color:#07463e">{esc(titre)}</h2>'
        f'{fabrique()}</section>'
        for titre, fabrique in
        [(t, f) for _, (t, f) in diagrammes.VUES.items()])

    html = f"""<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8">
{POLICES}<style>
body {{ margin:0; padding:30px; background:#fff; width:1340px;
       font-family:"Latin Modern Roman",Georgia,serif; }}
h1 {{ font-size:23px; margin:0 0 4px; letter-spacing:-.02em; color:#04312c; }}
.sous {{ color:#4a5c59; font-size:13px; margin:0 0 22px; }}
{diagrammes.FEUILLE_SCHEMA}
.legende-schema {{ display:flex; flex-wrap:wrap; gap:18px; font-size:12px;
  color:#4a5c59; margin:0 0 22px; }}
.legende-schema b {{ color:#111c1a; }}
</style></head><body>
<h1>{esc(TITRE_PROJET)}</h1>
<p class="sous">Modèle conceptuel de données &middot; {esc(ETABLISSEMENT)}
  &middot; {esc(COURS)} &middot; {esc(ANNEE)}</p>
{LEGENDE_MCD}
{vues}
</body></html>"""

    page = navigateur.new_page(viewport={"width": 1340, "height": 1000})
    page.set_content(html, wait_until="networkidle")
    page.wait_for_timeout(500)
    cible = SORTIE / f"MCD_{NOM_PROJET}.png"
    page.screenshot(path=str(cible), full_page=True)
    page.close()
    print(f"  {cible.name:<62} {cible.stat().st_size / 1024:>6.0f} Ko")
    return cible


def principal():
    SORTIE.mkdir(parents=True, exist_ok=True)
    diagrammes.ecrire_svg()

    nom_presentation = (f"{NUMERO_EQUIPE}_{NOM_PROJET}_"
                        "Conception-base-de-donnees-suivi-consultations-patients.pdf")

    with sync_playwright() as pilote:
        navigateur = pilote.chromium.launch()
        # Le document de presentation officiel est compose en LaTeX, dans
        # le dossier latex/. Cette version HTML sert de secours quand
        # LaTeX n'est pas installe : elle n'ecrase jamais la premiere.
        if not (SORTIE / nom_presentation).exists():
            ecrire_pdf(navigateur, document_presentation(),
                       SORTIE / nom_presentation,
                       "Document de présentation - SuiviSante")
        ecrire_pdf(navigateur, document_mcd(),
                   SORTIE / f"MCD_{NOM_PROJET}.pdf",
                   "Modèle conceptuel de données - SuiviSante")
        ecrire_pdf(navigateur, document_ecrans(),
                   SORTIE / f"Dossier_des_ecrans_{NOM_PROJET}.pdf",
                   "Dossier des écrans - SuiviSante")
        ecrire_pdf(navigateur, document_modelisation(),
                   SORTIE / f"Dossier_de_modelisation_{NOM_PROJET}.pdf",
                   "Dossier de modélisation - SuiviSante")
        image_mcd(navigateur)
        navigateur.close()


if __name__ == "__main__":
    principal()

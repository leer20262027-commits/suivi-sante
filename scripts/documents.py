#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Produit les livrables documentaires du projet, au format PDF.

  1. le document de presentation (6 pages au maximum) ;
  2. le MCD, en PDF et en image ;
  3. le dossier des ecrans ;
  4. le dossier de modelisation.

Tout ce qui peut etre derive l'est : le dictionnaire de donnees, le
modele logique et l'inventaire des contraintes sont lus dans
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

NUMERO_EQUIPE = "EQUIPE_XX"   # a remplacer par le numero reel de l'equipe
NOM_PROJET = "SuiviSante"
TITRE_PROJET = ("Conception d'une base de donnees de suivi des consultations "
                "et des patients dans les structures de sante")
ETABLISSEMENT = "ENSAE Senegal - ISE 2e annee"
COURS = "Bases de donnees 01 - B. D. DIACK"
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
  --vert-900:#04312c; --vert-800:#07463e; --vert-700:#0a5c51;
  --vert-100:#d9efea; --vert-050:#eef8f5;
  --encre:#111c1a; --doux:#4a5c59; --faible:#6b7d7a;
  --trait:#dde6e3; --trait-fort:#c3d0cd;
  --alerte:#9a5b12; --alerte-fond:#fcf0dd;
  --danger:#a32020; --succes:#157a4a; --succes-fond:#e3f5ea;
}

* { box-sizing: border-box; }
body {
  margin: 0; color: var(--encre); background: #fff;
  font-family: Inter, "Helvetica Neue", Arial, sans-serif;
  font-size: 9.6pt; line-height: 1.5;
  -webkit-print-color-adjust: exact; print-color-adjust: exact;
}
h1, h2, h3, h4 { margin: 0; letter-spacing: -.015em; }
p { margin: 0 0 .55em; }
ul, ol { margin: 0 0 .6em; padding-left: 1.1em; }
li { margin-bottom: .18em; }
a { color: var(--vert-700); }

.mono { font-family: "IBM Plex Mono", "Courier New", monospace; font-size: .9em; }
.doux { color: var(--doux); }
.faible { color: var(--faible); }
.petit { font-size: 8.6pt; }
.gras { font-weight: 650; }
.centre { text-align: center; }
.nombre { text-align: right; font-variant-numeric: tabular-nums; }

/* ------------------------------------------------- page de couverture */
.couverture {
  height: 252mm; display: flex; flex-direction: column;
  justify-content: space-between; page-break-after: always;
}
.couverture-haut { border-top: 3px solid var(--vert-700); padding-top: 6mm; }
.couverture-etab {
  font-size: 9pt; letter-spacing: .1em; text-transform: uppercase;
  color: var(--vert-700); font-weight: 650;
}
.couverture-titre {
  font-size: 26pt; line-height: 1.12; font-weight: 700;
  letter-spacing: -.03em; margin-top: 14mm; max-width: 155mm;
}
.couverture-sous { font-size: 12pt; color: var(--doux); margin-top: 5mm; }
.couverture-chiffres {
  display: grid; grid-template-columns: repeat(4, 1fr); gap: 4mm;
  margin-top: 14mm;
}
.couverture-chiffre {
  border-left: 2px solid var(--vert-700); padding-left: 3mm;
}
.couverture-chiffre b { display: block; font-size: 19pt; font-weight: 650;
  letter-spacing: -.02em; }
.couverture-chiffre span { font-size: 8pt; text-transform: uppercase;
  letter-spacing: .07em; color: var(--faible); }
.couverture-bas { border-top: 1px solid var(--trait); padding-top: 4mm;
  display: flex; justify-content: space-between; font-size: 9pt;
  color: var(--doux); }
.identification {
  margin-top: 10mm; border: 1px solid var(--trait-fort); border-radius: 3px;
  padding: 5mm;
}
.identification table { width: 100%; border-collapse: collapse; }
.identification td { padding: 1.6mm 0; vertical-align: top; }
.identification td:first-child { width: 42mm; color: var(--faible);
  font-size: 8.6pt; }
.ligne-a-remplir { border-bottom: 1px dotted var(--trait-fort); display: block;
  min-height: 4.6mm; }

/* ------------------------------------------------------------ sections */
.section { page-break-inside: auto; }
.section + .section { margin-top: 7mm; }
.saut { page-break-before: always; }
.insecable { page-break-inside: avoid; }

.titre-section {
  display: flex; align-items: baseline; gap: 3mm;
  border-bottom: 1.5px solid var(--vert-700); padding-bottom: 1.6mm;
  margin-bottom: 3.5mm;
}
.titre-section .numero {
  font-family: "IBM Plex Mono", monospace; font-size: 9pt;
  color: var(--vert-700); font-weight: 500;
}
.titre-section h2 { font-size: 13.5pt; font-weight: 650; }

h3.sous-titre {
  font-size: 10.5pt; font-weight: 650; margin: 4.5mm 0 1.8mm;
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
  font-family: "IBM Plex Mono", monospace; font-size: .86em;
  background: var(--vert-050); border: 1px solid var(--vert-100);
  border-radius: 2px; padding: 0 .3em; color: var(--vert-800);
}

/* ----------------------------------------------------------- tableaux */
table.doc {
  width: 100%; border-collapse: collapse; font-size: 8.6pt;
  margin: 2mm 0 3mm;
}
table.doc thead th {
  background: var(--vert-050); text-align: left; font-weight: 650;
  font-size: 7.8pt; text-transform: uppercase; letter-spacing: .05em;
  color: var(--vert-800); padding: 1.6mm 2mm;
  border-bottom: 1px solid var(--vert-100);
}
table.doc tbody td {
  padding: 1.4mm 2mm; border-bottom: .5px solid var(--trait);
  vertical-align: top;
}
table.doc tbody tr { page-break-inside: avoid; }
table.doc thead { display: table-header-group; }
table.doc td.code { font-family: "IBM Plex Mono", monospace; font-size: 8pt;
  white-space: nowrap; }
table.doc.serree tbody td { padding: 1mm 2mm; }

.table-relation { margin-bottom: 4mm; page-break-inside: avoid; }
.table-relation > .entete-relation {
  display: flex; align-items: baseline; justify-content: space-between;
  gap: 3mm; border-left: 2px solid var(--vert-700); padding-left: 2.5mm;
  margin-bottom: 1.2mm;
}
.entete-relation h4 { font-size: 10pt; font-weight: 650;
  font-family: "IBM Plex Mono", monospace; }
.entete-relation .role { font-size: 8pt; color: var(--faible); }

/* ----------------------------------------------------------- schemas */
figure { margin: 3mm 0 5mm; page-break-inside: avoid; }
figure img { width: 100%; height: auto; display: block;
  border: 1px solid var(--trait); border-radius: 3px; }
figcaption { font-size: 8.2pt; color: var(--faible); margin-top: 1.5mm; }

.legende-schema {
  display: flex; flex-wrap: wrap; gap: 5mm; font-size: 8.2pt;
  color: var(--doux); margin-top: 2mm;
}
.legende-schema b { color: var(--encre); }

/* ------------------------------------------------------------ ecrans */
.ecran { page-break-inside: avoid; margin-bottom: 6mm; }
.ecran-entete {
  display: flex; align-items: baseline; gap: 2.5mm; margin-bottom: 1.5mm;
  border-bottom: 1px solid var(--trait); padding-bottom: 1.2mm;
}
.ecran-numero {
  font-family: "IBM Plex Mono", monospace; font-size: 8.4pt;
  color: var(--vert-700); font-weight: 500;
}
.ecran-entete h3 { font-size: 10.5pt; font-weight: 650; }
.ecran-profil {
  margin-left: auto; font-size: 7.8pt; text-transform: uppercase;
  letter-spacing: .06em; color: #fff; background: var(--vert-700);
  padding: .4mm 2mm; border-radius: 8px; white-space: nowrap;
}
.ecran img {
  width: 100%; border: 1px solid var(--trait-fort); border-radius: 3px;
  display: block; margin-top: 2mm;
}
.ecran p { font-size: 8.8pt; color: var(--doux); margin-top: 1.5mm; }
.ecran.telephone img { width: 62mm; margin-inline: auto; }

/* --------------------------------------------------------- sommaire */
.sommaire { margin-top: 4mm; }
.sommaire-ligne {
  display: flex; align-items: baseline; gap: 2mm; padding: 1.1mm 0;
  border-bottom: .5px dotted var(--trait-fort); font-size: 9.4pt;
}
.sommaire-ligne .numero {
  font-family: "IBM Plex Mono", monospace; color: var(--vert-700);
  min-width: 9mm;
}
.sommaire-ligne .titre { flex: 1; }

/* Le schema du document de presentation doit tenir sur une page */
.figure-compacte figure { margin: 2mm 0 3mm; }
.figure-compacte .schema { max-height: 74mm; width: auto; max-width: 100%;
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
def couverture(sous_titre, chiffres, mention=""):
    cases = "".join(
        f'<div class="couverture-chiffre"><b>{esc(valeur)}</b>'
        f'<span>{esc(libelle)}</span></div>'
        for valeur, libelle in chiffres)
    return f"""
<div class="couverture">
  <div>
    <div class="couverture-haut">
      <p class="couverture-etab">{esc(ETABLISSEMENT)} &middot; {esc(COURS)}</p>
    </div>
    <h1 class="couverture-titre">{esc(TITRE_PROJET)}</h1>
    <p class="couverture-sous">{esc(sous_titre)}</p>
    <div class="couverture-chiffres">{cases}</div>
    {mention}
    <div class="identification">
      <table>
        <tr><td>Numero d'equipe</td><td><span class="ligne-a-remplir"></span></td></tr>
        <tr><td>Membres de l'equipe</td><td><span class="ligne-a-remplir"></span>
          <span class="ligne-a-remplir"></span></td></tr>
        <tr><td>Enseignant</td><td>B. D. DIACK</td></tr>
        <tr><td>Annee universitaire</td><td>{esc(ANNEE)}</td></tr>
        <tr><td>Lien GitHub</td><td><span class="ligne-a-remplir"></span></td></tr>
        <tr><td>Lien de l'application</td><td><span class="ligne-a-remplir"></span></td></tr>
      </table>
    </div>
  </div>
  <div class="couverture-bas">
    <span>{esc(NOM_PROJET)} &middot; base MySQL 8, application Flask</span>
    <span>{AUJOURDHUI.strftime('%d/%m/%Y')}</span>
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
  <span><b>Rectangle</b> : entite</span>
  <span><b>Ellipse</b> : association</span>
  <span><b>x,y</b> : cardinalites minimale et maximale</span>
  <span><b>(R)</b> : identification relative</span>
  <span><b>Trait pointille</b> : entite rappelee d'une autre vue</span>
  <span><b>Sous l'ellipse</b> : proprietes portees par l'association</span>
</div>"""


def table_regles():
    lignes = "".join(
        f'<tr><td class="code">{esc(code)}</td><td>{esc(enonce)}</td></tr>'
        for code, enonce in C.REGLES)
    return (f'<table class="doc"><thead><tr><th style="width:16mm">Code</th>'
            f'<th>Enonce</th></tr></thead><tbody>{lignes}</tbody></table>')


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
            f'<th>Entites et cardinalites</th><th>Proprietes portees</th>'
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
            nature.append("cle primaire")
        if colonne["nom"] in etrangeres:
            nature.append(f"cle etrangere vers {etrangeres[colonne['nom']]}")
        if colonne["generee"]:
            nature.append("colonne generee")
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
      cle : {esc(", ".join(cle))}</span>
  </div>
  <table class="doc serree"><thead><tr>
    <th style="width:34mm">Propriete</th><th style="width:24mm">Type</th>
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
            f'<th style="width:52mm">Cles etrangeres et regle de suppression</th>'
            f'</tr></thead><tbody>{lignes}</tbody></table>')


def table_dependances():
    lignes = "".join(
        f'<tr><td class="code">{esc(relation)}</td>'
        f'<td class="mono" style="font-size:8pt">{esc(df)}</td></tr>'
        for relation, df in C.DEPENDANCES)
    return (f'<table class="doc"><thead><tr><th style="width:36mm">Relation</th>'
            f'<th>Dependances fonctionnelles elementaires et directes</th>'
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
            f'<th>Contrainte</th><th>Colonne(s)</th><th>Reference</th>'
            f'<th>ON DELETE</th><th>ON UPDATE</th></tr></thead>'
            f'<tbody>{lignes}</tbody></table>')


# =====================================================================
#  Document 1 : presentation du projet (6 pages maximum)
# =====================================================================
def document_presentation():
    chiffres = [
        (RESUME["tables"], "tables"),
        (RESUME["cles_etrangeres"], "cles etrangeres"),
        ("6", "vues"),
        ("5", "profils"),
    ]
    corps = [couverture("Document de presentation du projet", chiffres)]

    # --- page 2 : contexte et perimetre
    corps.append(f"""
<section class="section">
  {titre_section("01", "Contexte et probleme pose")}
  <p class="chapeau">Les structures de sante enregistrent chaque jour des
  consultations sur des registres papier. Les donnees existent, mais elles
  ne sont pas exploitables : impossible de savoir rapidement quelles sont les
  premieres causes de consultation d'une region, combien de tests du
  paludisme reviennent positifs, ou si un patient a deja ete vu ailleurs.</p>

  <p>Le projet consacre cette chaine : une base de donnees relationnelle qui
  enregistre l'acte de soin au moment ou il a lieu, et une application qui
  donne a chaque metier l'ecran dont il a besoin. Le modele a ete concu pour
  qu'une question statistique trouve sa reponse par simple parcours des
  associations, sans ajouter une seule colonne.</p>

  <h3 class="sous-titre">Perimetre retenu</h3>
  <div class="grille-2">
    <div>
      <h4 class="sous-sous-titre">Ce que le modele couvre</h4>
      <ul>
        <li>le decoupage territorial et l'offre de soins, de la case de sante
          a l'etablissement public de sante ;</li>
        <li>le personnel soignant, ses specialites et l'historique de ses
          affectations ;</li>
        <li>le patient, son identite et son departement de residence ;</li>
        <li>la consultation, ses constantes vitales, ses diagnostics codes en
          CIM-10, son ordonnance et ses examens ;</li>
        <li>les comptes utilisateurs et leurs cinq profils.</li>
      </ul>
    </div>
    <div>
      <h4 class="sous-sous-titre">Ce qu'il ne couvre pas, volontairement</h4>
      <ul>
        <li>l'hospitalisation et les rendez-vous : le modele s'arrete a la
          consultation externe ;</li>
        <li>la facturation et les stocks de pharmacie ;</li>
        <li>l'historisation des tarifs d'examens.</li>
      </ul>
      <p class="petit faible">Ces exclusions sont des choix, pas des oublis.
      Chacune se traite par ajout d'entites, sans remettre en cause
      l'existant.</p>
    </div>
  </div>

  <div class="encadre">
    <p class="encadre-titre">Les quatre questions qui ont guide la conception</p>
    <ol style="margin-bottom:0">
      <li>Quelles sont les premieres causes de consultation, par region et par
        mois ?</li>
      <li>Quel est le taux de positivite du test de diagnostic rapide du
        paludisme ?</li>
      <li>Quelle est la charge de travail reelle de chaque structure ?</li>
      <li>Un patient est-il soigne dans son departement de residence ?</li>
    </ol>
  </div>
</section>""")

    # --- page 3 : le modele
    corps.append(f"""
<section class="section saut">
  {titre_section("02", "Le modele conceptuel")}
  <p class="chapeau">Quinze entites et dix-neuf associations, deduites de
  vingt-deux regles de gestion. Le modele complet est presente en quatre vues
  dans le document MCD ; voici celle qui porte l'acte de soin.</p>

  <div class="figure-compacte">
  {figure_schema("mcd-vue3", "La consultation concentre trois liens fonctionnels : un patient, un praticien, un service. Trois associations maillees portent l'information clinique.")}
  </div>
  {LEGENDE_MCD}

  <h3 class="sous-titre">Les trois decisions structurantes</h3>
  <div class="grille-3">
    <div class="encadre">
      <p class="encadre-titre">Le service porte le lieu</p>
      <p class="petit" style="margin-bottom:0">Une consultation est rattachee
      a un service, pas a une structure. La structure, le departement et la
      region s'en deduisent par jointure. Aucun libelle n'est recopie, donc
      aucune incoherence possible.</p>
    </div>
    <div class="encadre">
      <p class="encadre-titre">L'affectation est une entite</p>
      <p class="petit" style="margin-bottom:0">Les mutations du personnel sont
      datees et conservees. On sait donc reconstituer qui exercait ou, a
      n'importe quelle date passee, ce qu'une simple cle etrangere
      interdirait.</p>
    </div>
    <div class="encadre">
      <p class="encadre-titre">Les listes sont fermees</p>
      <p class="petit" style="margin-bottom:0">L'interpretation d'un examen
      prend l'une de cinq valeurs. C'est cette contrainte qui rend un taux de
      positivite calculable : avec un texte libre, l'indicateur serait hors
      d'atteinte.</p>
    </div>
  </div>

  <p style="margin-top:3mm">Les regles de passage du cours ont ete appliquees
  sans exception, y compris le lien identifiant d'ORGANISER qui fait entrer
  <span class="jeton">codeStructure</span> dans la cle primaire de SERVICE. Le
  schema obtenu compte <b>{RESUME["tables"]} relations</b>,
  <b>{RESUME["cles_etrangeres"]} cles etrangeres</b>,
  <b>{RESUME["contraintes_check"]} contraintes CHECK</b>,
  <b>{RESUME["contraintes_unique"]} contraintes d'unicite</b> et
  <b>{RESUME["index"]} index</b>. Il est en forme normale de Boyce-Codd ; la
  demonstration relation par relation figure dans le dossier de
  modelisation.</p>
</section>""")

    # --- page 4 : l'application
    corps.append(f"""
<section class="section saut">
  {titre_section("03", "L'application et ses cinq profils")}
  <p class="chapeau">Chaque metier a ses ecrans. Le cloisonnement n'est pas un
  masquage d'affichage : le perimetre de chaque profil est inscrit dans la
  clause WHERE des requetes, et double par une politique de droits au niveau
  du SGBD.</p>

  <table class="doc">
    <thead><tr><th style="width:34mm">Profil</th><th>Ce qu'il voit et fait</th>
      <th style="width:44mm">Ce qui lui est refuse</th></tr></thead>
    <tbody>
      <tr><td class="gras">Agent d'accueil</td>
        <td>Enregistre et recherche les patients, corrige une identite.</td>
        <td>Aucun motif, aucun diagnostic, aucune prescription.</td></tr>
      <tr><td class="gras">Praticien</td>
        <td>Realise les consultations, pose les diagnostics CIM-10, prescrit,
          demande les examens, imprime l'ordonnance.</td>
        <td>La gestion des comptes et des referentiels.</td></tr>
      <tr><td class="gras">Technicien de laboratoire</td>
        <td>Saisit les resultats des examens demandes dans sa structure.</td>
        <td>Les examens des autres structures, le dossier medical complet.</td></tr>
      <tr><td class="gras">Responsable sanitaire</td>
        <td>Lit les indicateurs agreges, la morbidite par region, l'activite
          des structures, exporte en CSV.</td>
        <td>Tout acces nominatif : aucun nom de patient ne lui parvient.</td></tr>
      <tr><td class="gras">Administrateur</td>
        <td>Gere les structures, le personnel, les referentiels, les comptes,
          et relance les controles d'integrite.</td>
        <td>Rien, mais toutes ses actions passent par les memes contraintes.</td></tr>
    </tbody>
  </table>

  <div class="grille-2">
    <figure style="margin-top:2mm">
      <img src="{image_base64(CAPTURES / 'praticien-consultation.png')}" alt="Ecran de consultation">
      <figcaption>Praticien : diagnostics, ordonnance et examens d'une
      consultation.</figcaption>
    </figure>
    <figure style="margin-top:2mm">
      <img src="{image_base64(CAPTURES / 'stats-tableau.png')}" alt="Tableau de bord sanitaire">
      <figcaption>Responsable : indicateurs agreges et veille des maladies a
      declaration obligatoire.</figcaption>
    </figure>
  </div>
</section>""")

    # --- page 5 : la base en service
    corps.append(f"""
<section class="section saut">
  {titre_section("04", "Ce que la base garantit")}
  <p class="chapeau">Une regle de gestion qui n'est ecrite que dans un rapport
  n'est pas une regle. Chacune est portee par un mecanisme precis, et le
  dernier ecran de l'application les rejoue en direct.</p>

  <table class="doc">
    <thead><tr><th style="width:16mm">Regle</th><th>Enonce abrege</th>
      <th style="width:62mm">Mecanisme qui la garantit</th></tr></thead>
    <tbody>
      <tr><td class="code">RG08</td><td>Un patient n'est enregistre qu'une fois</td>
        <td>Index de detection des doublons et controle a la saisie</td></tr>
      <tr><td class="code">RG12</td><td>Au plus un diagnostic principal par consultation</td>
        <td>Colonne generee et index unique, sans declencheur</td></tr>
      <tr><td class="code">RG14</td><td>Un medicament ne figure qu'une fois par ordonnance</td>
        <td>Cle primaire de PRESCRIPTION</td></tr>
      <tr><td class="code">RG16</td><td>Rien de calculable n'est stocke</td>
        <td>Absence de colonne age et imc, verifiee par un test</td></tr>
      <tr><td class="code">RG17</td><td>Un patient avec historique ne s'efface pas</td>
        <td>Cle etrangere ON DELETE RESTRICT</td></tr>
      <tr><td class="code">RG19</td><td>Le praticien doit etre affecte au service ce jour-la</td>
        <td>Declencheur, double par un controle applicatif</td></tr>
      <tr><td class="code">RG20</td><td>Pas deux consultations a la meme minute</td>
        <td>Index unique (idPatient, dateHeureConsult)</td></tr>
    </tbody>
  </table>

  <div class="grille-2">
    <div class="encadre reussite">
      <p class="encadre-titre">Verification sur les donnees livrees</p>
      <p class="petit" style="margin-bottom:0">Les six controles d'integrite
      renvoient zero anomalie sur le jeu de donnees de demonstration
      (520 patients, 1 141 consultations). Les 71 tests automatises passent,
      dont un parcours complet accueil &rarr; praticien &rarr; laboratoire.</p>
    </div>
    <div class="encadre attention">
      <p class="encadre-titre">Limite connue du formalisme</p>
      <p class="petit" style="margin-bottom:0">Trois regles ne se dessinent pas
      sur un modele Entite-Association : RG19, RG07 et RG15. Elles exigent des
      declencheurs. Un hebergement mutualise gratuit les refuse (erreur #1419,
      privilege SUPER) ; la couche applicative prend alors le relais, et les
      tests le prouvent.</p>
    </div>
  </div>

  <h3 class="sous-titre">Securite</h3>
  <ul>
    <li>Aucun mot de passe en clair : la base ne contient qu'une empreinte
      PBKDF2-SHA256 a 260 000 iterations.</li>
    <li>Toutes les requetes sont preparees : aucune valeur n'est concatenee
      dans une chaine SQL.</li>
    <li>Chaque ecriture exige un jeton anti-CSRF valide.</li>
    <li>Aucun identifiant de connexion dans le depot : le fichier
      <span class="jeton">.env</span> est exclu, et les valeurs de production
      sont saisies dans l'hebergeur.</li>
    <li>Deux comptes MySQL distincts sont prevus : l'application ne peut pas
      modifier le schema, et le compte statistique n'a de droits que sur les
      vues agregees.</li>
  </ul>
</section>""")

    # --- page 6 : livrables
    corps.append(f"""
<section class="section saut">
  {titre_section("05", "Livrables, mise en service et suites")}

  <h3 class="sous-titre">Ce qui est livre</h3>
  <table class="doc">
    <thead><tr><th style="width:62mm">Livrable</th><th>Contenu</th></tr></thead>
    <tbody>
      <tr><td class="gras">Document de presentation</td>
        <td>Le present document, six pages.</td></tr>
      <tr><td class="gras">MCD</td>
        <td>Quatre vues commentees, la table des associations et leurs
          cardinalites, au format PDF et image.</td></tr>
      <tr><td class="gras">Dossier de modelisation</td>
        <td>Regles de gestion, dictionnaire des donnees des
          {RESUME["colonnes"]} proprietes, MLD, dependances fonctionnelles,
          normalisation jusqu'a la BCNF, inventaire des contraintes, politique
          de droits, revue critique du premier modele.</td></tr>
      <tr><td class="gras">Dossier des ecrans</td>
        <td>Les ecrans de l'application, par profil, avec leur role.</td></tr>
      <tr><td class="gras">Scripts SQL</td>
        <td>Schema, jeu de donnees, vues, declencheurs, bibliotheque de
          52 requetes commentees, droits d'acces.</td></tr>
      <tr><td class="gras">Application</td>
        <td>Code source complet, tests automatises, guide de deploiement.</td></tr>
    </tbody>
  </table>

  <h3 class="sous-titre">Mise en service</h3>
  <ol>
    <li>Creer une base MySQL, puis importer dans phpMyAdmin, dans cet ordre :
      <span class="jeton">01_schema.sql</span>,
      <span class="jeton">02_donnees.sql</span>,
      <span class="jeton">03_vues.sql</span>. Le script
      <span class="jeton">04_declencheurs.sql</span> est facultatif : il
      echoue sur un hebergement sans privilege SUPER, sans dommage pour la
      base.</li>
    <li>Publier le code sur GitHub. Le fichier
      <span class="jeton">.gitignore</span> empeche la publication des
      identifiants.</li>
    <li>Deployer sur Render en service web Python, commande de demarrage
      <span class="jeton">gunicorn app:app</span>, et saisir les variables
      d'environnement de connexion. Le point de controle
      <span class="jeton">/sante</span> indique si la base repond.</li>
  </ol>

  <h3 class="sous-titre">Suites possibles</h3>
  <div class="grille-2">
    <ul>
      <li>ajouter l'hospitalisation par une entite SEJOUR liee a la
        consultation d'entree ;</li>
      <li>historiser les tarifs d'examens pour reconstituer une facture
        ancienne ;</li>
      <li>ouvrir une interface de collecte hors ligne pour les postes de sante
        sans connexion permanente.</li>
    </ul>
    <ul>
      <li>brancher un outil de restitution sur les vues agregees, sans donner
        acces aux tables nominatives ;</li>
      <li>partitionner CONSULTATION par annee lorsque la volumetrie
        l'exigera ;</li>
      <li>ajouter un journal des acces aux dossiers medicaux.</li>
    </ul>
  </div>

  <div class="encadre">
    <p class="encadre-titre">Ce que ce projet a appris a l'equipe</p>
    <p style="margin-bottom:0">Une base de donnees bien concue ne se juge pas a
    la beaute de son diagramme, mais au nombre d'erreurs qu'elle rend
    impossibles. Les decisions qui ont le plus compte ici ne sont pas les plus
    visibles : fermer une liste de valeurs, refuser de stocker un age,
    transformer une association en entite. Chacune ferme la porte a une
    incoherence qu'aucune relecture humaine n'aurait rattrapee.</p>
  </div>
</section>""")

    return page_html("Presentation du projet", "".join(corps))


# =====================================================================
#  Document 2 : le MCD
# =====================================================================
def document_mcd():
    chiffres = [(len(C.ENTITES_MCD), "entites"),
                (len(C.ASSOCIATIONS_MCD), "associations"),
                ("4", "liens n:m"), (len(C.REGLES), "regles de gestion")]
    corps = [couverture("Modele conceptuel de donnees", chiffres)]

    corps.append(f"""
<section class="section">
  {titre_section("01", "Lecture du modele")}
  <p class="chapeau">Le modele est presente en quatre vues complementaires
  pour rester lisible. Il s'agit d'un seul et meme modele : les entites qui
  apparaissent dans plusieurs vues sont dessinees en trait pointille
  lorsqu'elles sont simplement rappelees.</p>
  {LEGENDE_MCD}

  <h3 class="sous-titre">Les entites et leur identifiant</h3>
  <table class="doc"><thead><tr><th style="width:62mm">Entite</th>
    <th>Identifiant</th><th>Role</th></tr></thead><tbody>
  {"".join(f'<tr><td class="code gras">{esc(nom)}</td>'
           f'<td class="code">{esc(identifiant)}</td>'
           f'<td class="petit">{esc(C.ROLES.get(nom, ""))}</td></tr>'
           for nom, identifiant in C.ENTITES_MCD)}
  </tbody></table>
</section>

<section class="section saut">
  {titre_section("02", "Vue 1 - Decoupage territorial et offre de soins")}
  {figure_schema("mcd-vue1", "RATTACHER est une association reflexive : elle represente la pyramide sanitaire, ou une case de sante reference un poste, qui reference un centre, qui reference un hopital.")}
  <p>Le lien <span class="jeton">1,1 (R)</span> entre ORGANISER et SERVICE est
  un lien identifiant : un service n'existe pas sans sa structure et son code
  n'est unique qu'a l'interieur de celle-ci. Au passage au relationnel,
  <span class="jeton">codeStructure</span> entrera donc dans la cle primaire
  de SERVICE, et non comme simple cle etrangere.</p>
</section>

<section class="section saut">
  {titre_section("03", "Vue 2 - Personnel soignant")}
  {figure_schema("mcd-vue2", "AFFECTATION est une entite, et non une association : c'est ce qui permet de conserver l'historique complet des mutations.")}
  <p>DETENIR est une association maillee porteuse de la date d'obtention du
  diplome : cette date depend du couple praticien-specialite, et de rien
  d'autre. AFFECTATION, en revanche, est une entite a part entiere. Ce choix
  est explique dans le dossier de modelisation.</p>
</section>

<section class="section saut">
  {titre_section("04", "Vue 3 - L'acte de soin")}
  {figure_schema("mcd-vue3", "Coeur du modele. Trois liens fonctionnels arrivent sur CONSULTATION, trois associations maillees en partent.")}
</section>

<section class="section saut">
  {titre_section("05", "Vue 4 - Comptes et profils")}
  {figure_schema("mcd-vue4", "Les profils applicatifs sont modelises, et non codes en dur : ajouter un profil ne demande aucune modification de schema.")}
</section>

<section class="section saut">
  {titre_section("06", "Les associations, une par une")}
  <p class="chapeau">Lecture dans les deux sens, proprietes portees et regle de
  gestion d'origine. Les cardinalites maximales commandent le passage au
  modele relationnel ; les cardinalites minimales expriment les contraintes
  d'integrite.</p>
  {table_associations()}
</section>

<section class="section saut">
  {titre_section("07", "Les regles de gestion dont le modele decoule")}
  {table_regles()}
</section>""")

    return page_html("MCD - SuiviSante", "".join(corps))


# =====================================================================
#  Document 3 : dossier des ecrans
# =====================================================================
def document_ecrans():
    chiffres = [(len([e for e in C.ECRANS]), "ecrans"), ("5", "profils"),
                ("2", "themes"), ("1", "mise en page d'impression")]
    corps = [couverture("Dossier des ecrans", chiffres)]

    corps.append(f"""
<section class="section">
  {titre_section("01", "Principes d'interface")}
  <p class="chapeau">L'interface a ete ecrite a la main, sans framework. Une
  page de l'application pese moins de trente kilo-octets de feuille de style
  et de script, ce qui compte sur la connexion d'un poste de sante.</p>
  <div class="grille-2">
    <div>
      <h4 class="sous-sous-titre">Ce qui guide la mise en page</h4>
      <ul>
        <li>les ecrans sont denses : un soignant doit voir l'essentiel sans
          faire defiler la page ;</li>
        <li>les identifiants, codes CIM-10 et matricules sont en caractere a
          chasse fixe, pour etre lus et dictes sans erreur ;</li>
        <li>l'etat d'un examen ou d'un diagnostic est porte par une forme et
          une couleur, jamais par la couleur seule ;</li>
        <li>chaque ecran rappelle la regle de gestion qu'il applique : c'est
          aussi un outil pedagogique.</li>
      </ul>
    </div>
    <div>
      <h4 class="sous-sous-titre">Accessibilite et confort</h4>
      <ul>
        <li>theme clair et theme sombre, suivant le reglage du poste ;</li>
        <li>navigation au clavier avec un trait de mise au point visible ;</li>
        <li>lien d'evitement vers le contenu principal ;</li>
        <li>mise en page adaptee au telephone, la barre laterale devenant un
          panneau coulissant ;</li>
        <li>feuille de style d'impression dediee pour l'ordonnance ;</li>
        <li>animations desactivees si le systeme le demande.</li>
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
                 f'{titre_section("02", "Les ecrans, par profil")}'
                 + "".join(blocs) + "</section>")

    supplements = []
    for cle, titre, description in [
        ("theme-sombre", "Theme sombre",
         "Les couleurs sont definies une seule fois sous forme de variables ; "
         "le theme sombre ne fait que les redefinir. Aucune regle de composant "
         "ne contient de couleur en dur."),
        ("telephone-tableau", "Telephone - journee du praticien",
         "Sous 960 pixels, la barre laterale devient un panneau coulissant et "
         "les grilles passent sur une colonne."),
        ("telephone-patients", "Telephone - liste des patients",
         "Les tableaux larges defilent horizontalement dans leur propre "
         "conteneur : la page, elle, ne defile jamais de cote."),
    ]:
        if cle in images:
            classe = "ecran telephone" if cle.startswith("telephone") else "ecran"
            supplements.append(f"""
<div class="{classe}">
  <div class="ecran-entete"><h3>{esc(titre)}</h3></div>
  <img src="{image_base64(images[cle])}" alt="{esc(titre)}">
  <p>{esc(description)}</p>
</div>""")

    corps.append(f'<section class="section saut">'
                 f'{titre_section("03", "Theme sombre et telephone")}'
                 + "".join(supplements) + "</section>")

    return page_html("Dossier des ecrans - SuiviSante", "".join(corps))


# =====================================================================
#  Document 4 : dossier de modelisation
# =====================================================================
def document_modelisation():
    chiffres = [(RESUME["tables"], "relations"),
                (RESUME["colonnes"], "proprietes"),
                (RESUME["contraintes_check"], "contraintes CHECK"),
                (len(C.REGLES), "regles de gestion")]
    corps = [couverture("Dossier de modelisation", chiffres)]

    sommaire = [
        ("01", "Demarche et regles de gestion"),
        ("02", "Dictionnaire des donnees"),
        ("03", "Modele conceptuel de donnees"),
        ("04", "Passage au modele logique"),
        ("05", "Dependances fonctionnelles et normalisation"),
        ("06", "Contraintes d'integrite"),
        ("07", "Index et performance"),
        ("08", "Droits d'acces et confidentialite"),
        ("09", "Revue critique du premier modele"),
        ("10", "Verification sur les donnees"),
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
  {titre_section("01", "Demarche et regles de gestion")}
  <p class="chapeau">La conception part des regles de gestion, pas du
  diagramme. Chaque cardinalite du modele renvoie a l'une des vingt-deux
  regles ci-dessous, ce qui rend le modele verifiable ligne par ligne au lieu
  d'etre une affaire d'intuition.</p>

  <h3 class="sous-titre">Les cinq etapes suivies</h3>
  <ol>
    <li>recueil des regles de gestion aupres du metier, et numerotation ;</li>
    <li>construction du dictionnaire des donnees, en eliminant les synonymes
      et les homonymes ;</li>
    <li>modele conceptuel : entites, associations, cardinalites ;</li>
    <li>passage au modele logique par les regles du cours, puis verification
      des formes normales ;</li>
    <li>implantation, jeu de donnees, et controles qui prouvent que les regles
      tiennent.</li>
  </ol>

  {table_regles()}
</section>""")

    # --- 02 dictionnaire
    dictionnaires = "".join(dictionnaire_relation(nom) for nom in TABLES)
    corps.append(f"""
<section class="section saut">
  {titre_section("02", "Dictionnaire des donnees")}
  <p class="chapeau">Les {RESUME["colonnes"]} proprietes du modele, regroupees
  par relation. Conformement aux regles du cours, les noms sont mono-values et
  non decomposables, il n'existe ni homonyme ni synonyme, les identifiants sont
  precises et les commentaires sont pertinents. Ce dictionnaire est
  <b>genere a partir du script</b> <span class="jeton">sql/01_schema.sql</span> :
  il ne peut pas diverger de la base livree, et un test automatise verifie que
  chaque propriete y figure.</p>
  {dictionnaires}
</section>""")

    # --- 03 MCD
    corps.append(f"""
<section class="section saut">
  {titre_section("03", "Modele conceptuel de donnees")}
  {LEGENDE_MCD}
  {figure_schema("mcd-vue1", "Decoupage territorial et offre de soins.")}
  {figure_schema("mcd-vue2", "Personnel soignant, specialites et affectations historisees.")}
  {figure_schema("mcd-vue3", "L'acte de soin.")}
  {figure_schema("mcd-vue4", "Comptes et profils applicatifs.")}
  <h3 class="sous-titre">Les associations</h3>
  {table_associations()}
</section>""")

    # --- 04 MLD
    corps.append(f"""
<section class="section saut">
  {titre_section("04", "Passage au modele logique")}
  <p class="chapeau">Les regles de passage du chapitre 3 ont ete appliquees
  sans exception. Elles se resument ainsi : une entite devient une relation ;
  une association dont une cardinalite maximale vaut 1 disparait au profit
  d'une migration de cle dans la relation du cote 1 ; une association maillee
  devient une relation dont la cle est la concatenation des identifiants
  participants, augmentee de ses proprietes portees.</p>

  <h3 class="sous-titre">Application au modele</h3>
  <table class="doc">
    <thead><tr><th style="width:44mm">Cas du cours</th>
      <th style="width:52mm">Associations concernees</th>
      <th>Resultat</th></tr></thead>
    <tbody>
      <tr><td>Cardinalite maximale 1, sans propriete</td>
        <td class="code">CONTENIR, SITUER, CLASSER, RESIDER, CONCERNER,
          REALISER, ACCUEILLIR, PORTER, VISER, POSSEDER</td>
        <td>Pas de table : migration de la cle vers la relation du cote 1,
          en cle etrangere NOT NULL quand la cardinalite minimale vaut 1.</td></tr>
      <tr><td>Cardinalite maximale 1, cle etrangere facultative</td>
        <td class="code">RATTACHER, RATTACHER_CPT, INCARNER</td>
        <td>Cle etrangere acceptant la valeur NULL. RATTACHER etant reflexive,
          la cle etrangere pointe vers la meme relation.</td></tr>
      <tr><td>Lien identifiant (R)</td>
        <td class="code">ORGANISER</td>
        <td>La cle etrangere <span class="jeton">codeStructure</span> entre
          dans la cle primaire de SERVICE, qui devient
          <span class="jeton">(codeStructure, codeService)</span>.</td></tr>
      <tr><td>Association maillee n:m</td>
        <td class="code">DETENIR, DIAGNOSTIQUER, PRESCRIRE, DEMANDER</td>
        <td>Quatre relations : DETENIR, DIAGNOSTIC, PRESCRIPTION et EXAMEN,
          de cle composee, portant leurs proprietes.</td></tr>
    </tbody>
  </table>

  <h3 class="sous-titre">Le schema relationnel</h3>
  <p class="petit faible">Convention : l'identifiant est souligne, la cle
  etrangere precedee d'un diese.</p>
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
  {titre_section("05", "Dependances fonctionnelles et normalisation")}
  <p class="chapeau">Une dependance fonctionnelle doit etre elementaire,
  c'est-a-dire que l'integralite de la source determine le but, et directe,
  c'est-a-dire non obtenue par transitivite. Les dependances ci-dessous
  respectent ces deux conditions.</p>
  {table_dependances()}

  <h3 class="sous-titre">Verification des formes normales</h3>
  <table class="doc"><thead><tr><th style="width:16mm">Niveau</th>
    <th style="width:52mm">Critere</th><th>Verification sur ce modele</th>
  </tr></thead><tbody>{normalisation}</tbody></table>

  <h3 class="sous-titre">Les anomalies que la normalisation evite</h3>
  <div class="grille-2">
    <div class="encadre">
      <p class="encadre-titre">Insertion</p>
      <p class="petit" style="margin-bottom:0">Un medicament, une maladie ou
      une structure s'enregistrent sans attendre qu'une consultation existe :
      les referentiels sont des relations autonomes.</p>
    </div>
    <div class="encadre">
      <p class="encadre-titre">Modification</p>
      <p class="petit" style="margin-bottom:0">Corriger la denomination d'un
      medicament ou le nom d'une region se fait a un seul endroit. Aucune ligne
      de consultation ne recopie ces libelles.</p>
    </div>
    <div class="encadre">
      <p class="encadre-titre">Suppression</p>
      <p class="petit" style="margin-bottom:0">Supprimer une consultation
      n'efface ni le patient, ni le praticien, ni les referentiels. Supprimer
      un patient qui a des consultations est interdit.</p>
    </div>
    <div class="encadre">
      <p class="encadre-titre">Incoherence</p>
      <p class="petit" style="margin-bottom:0">Aucune donnee derivable n'est
      stockee : il est donc impossible qu'un age enregistre contredise une date
      de naissance.</p>
    </div>
  </div>

  <h3 class="sous-titre">Les donnees calculees, jamais stockees</h3>
  <table class="doc"><thead><tr><th style="width:46mm">Donnee</th>
    <th style="width:48mm">Calculee a partir de</th><th>Expression</th>
  </tr></thead><tbody>{calculees}</tbody></table>
</section>""")

    # --- 06 contraintes
    hors_mcd = "".join(
        f'<tr><td class="code">{esc(code)}</td><td>{esc(enonce)}</td>'
        f'<td>{esc(mecanisme)}</td></tr>'
        for code, enonce, mecanisme in C.CONTRAINTES_HORS_MCD)

    corps.append(f"""
<section class="section saut">
  {titre_section("06", "Contraintes d'integrite")}
  <p class="chapeau">Le cours distingue trois contraintes structurelles :
  l'integrite de domaine, l'integrite de cle et l'integrite referentielle.
  Le modele les utilise toutes les trois, et y ajoute des declencheurs pour
  ce que le formalisme ne sait pas exprimer.</p>

  <h3 class="sous-titre">Integrite de domaine</h3>
  <p>{RESUME["contraintes_check"]} contraintes CHECK encadrent les valeurs
  admissibles : sexe limite a M ou F, temperature entre 30 et 45 degres, poids
  entre 0,5 et 300 kilogrammes, tension systolique superieure a la
  diastolique, interpretation d'examen choisie dans une liste de cinq valeurs,
  duree de traitement entre 1 et 365 jours. Le detail figure sous chaque
  relation du dictionnaire des donnees.</p>

  <h3 class="sous-titre">Integrite de cle</h3>
  <p>Chaque relation possede une cle primaire, non nulle et unique.
  {RESUME["contraintes_unique"]} contraintes d'unicite protegent en outre les
  cles candidates : le nom d'une region, le courriel d'un praticien, le login
  d'un compte, le couple patient et horodatage d'une consultation.</p>

  <h3 class="sous-titre">Integrite referentielle</h3>
  <p>{RESUME["cles_etrangeres"]} cles etrangeres, chacune avec une regle de
  suppression choisie et non subie :</p>
  <ul>
    <li><span class="jeton">RESTRICT</span> protege ce qui ne doit jamais
      disparaitre par ricochet : un patient qui a des consultations, un
      referentiel utilise ;</li>
    <li><span class="jeton">CASCADE</span> n'est employe que pour les elements
      qui n'existent pas sans leur parent : les services d'une structure, les
      diagnostics, prescriptions et examens d'une consultation ;</li>
    <li><span class="jeton">SET NULL</span> sert aux liens facultatifs : la
      structure de reference, le technicien ayant saisi un resultat.</li>
  </ul>
  {inventaire_contraintes()}

  <h3 class="sous-titre">Ce qu'un modele Entite-Association ne sait pas dire</h3>
  <p>C'est la limite reconnue du formalisme, et elle merite d'etre exposee
  plutot que dissimulee.</p>
  <table class="doc"><thead><tr><th style="width:16mm">Regle</th>
    <th style="width:62mm">Contrainte</th><th>Mecanisme retenu</th>
  </tr></thead><tbody>{hors_mcd}</tbody></table>

  <div class="encadre attention">
    <p class="encadre-titre">Declencheurs et hebergement gratuit</p>
    <p style="margin-bottom:0">La creation de declencheurs exige le privilege
    SUPER, qui n'est pas accorde sur un hebergement mutualise gratuit :
    l'import de <span class="jeton">04_declencheurs.sql</span> echoue alors
    avec l'erreur #1419, sans abimer la base. Les regles concernees restent
    garanties par la couche applicative, et les tests automatises le
    verifient. Ce point est a signaler a la soutenance : il illustre
    exactement pourquoi une regle de gestion doit etre portee par plusieurs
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
  <p class="chapeau">Un index accelere la lecture et ralentit l'ecriture : il
  ne s'en pose donc pas partout. Les {RESUME["index"]} index declares
  correspondent chacun a une requete reelle de l'application.</p>
  <table class="doc serree"><thead><tr><th style="width:52mm">Relation</th>
    <th style="width:52mm">Index</th><th>Colonnes</th></tr></thead>
    <tbody>{index_lignes}</tbody></table>
  <p>Les index de cles etrangeres rendent les jointures efficaces.
  <span class="jeton">ix_patient_nom</span> sert la recherche du guichet,
  <span class="jeton">ix_patient_doublon</span> la detection des doublons,
  <span class="jeton">ix_consultation_date</span> les agregations mensuelles
  et <span class="jeton">ix_examen_statut</span> la file d'attente du
  laboratoire. Le plan d'execution se verifie avec
  <span class="jeton">EXPLAIN</span>, requete R50 du fichier de requetes.</p>
</section>""")

    # --- 08 droits
    corps.append(f"""
<section class="section saut">
  {titre_section("08", "Droits d'acces et confidentialite")}
  <p class="chapeau">Un dossier medical est une donnee sensible. La
  confidentialite repose sur deux niveaux qu'il ne faut pas confondre.</p>

  <h3 class="sous-titre">Niveau 1 : les profils applicatifs</h3>
  <p>Portes par les relations PROFIL et UTILISATEUR, verifies par un
  decorateur place devant chaque route. Une route non decoree n'existe pas, ce
  qui evite l'oubli silencieux. Le perimetre de donnees est inscrit dans la
  clause WHERE : un technicien de laboratoire ne voit pas les examens d'une
  autre structure parce que la requete ne les lui renvoie pas, et non parce
  qu'ils sont masques a l'ecran.</p>

  <h3 class="sous-titre">Niveau 2 : les comptes MySQL</h3>
  <p>Deuxieme ligne de defense, valable meme si l'application est contournee.
  Quatre comptes sont prevus dans <span class="jeton">sql/06_droits.sql</span> :</p>
  <table class="doc">
    <thead><tr><th style="width:32mm">Compte</th><th>Droits</th>
      <th style="width:58mm">Raison</th></tr></thead>
    <tbody>
      <tr><td class="code">ss_app</td>
        <td>SELECT, INSERT, UPDATE, DELETE sur les tables de soin ;
          lecture seule sur les referentiels</td>
        <td>Aucune application ne doit pouvoir supprimer une table ni modifier
          un referentiel.</td></tr>
      <tr><td class="code">ss_statisticien</td>
        <td>SELECT sur les seules vues agregees</td>
        <td>Le statisticien n'a jamais besoin d'un nom de patient. La vue est
          ici un instrument de confidentialite.</td></tr>
      <tr><td class="code">ss_lecture</td>
        <td>SELECT, LOCK TABLES, SHOW VIEW</td>
        <td>Audit et sauvegarde logique.</td></tr>
      <tr><td class="code">ss_admin</td>
        <td>Tous droits, depuis la machine locale uniquement</td>
        <td>Un compte d'administration ne s'expose jamais depuis l'exterieur.</td></tr>
    </tbody>
  </table>
  <p class="petit faible">Sur un hebergement mutualise gratuit, la creation de
  comptes MySQL est refusee (erreur #1227). Ce script fait alors partie du
  dossier de conception sans etre execute : il expose la politique retenue.</p>

  <h3 class="sous-titre">Protection des mots de passe</h3>
  <p>La colonne <span class="jeton">motDePasseHash</span> contient une
  empreinte PBKDF2-SHA256 a 260 000 iterations, avec sel. Le mot de passe en
  clair n'existe nulle part : ni en base, ni dans les journaux, ni dans le
  code. Une fuite de la table UTILISATEUR ne livre aucun mot de passe
  utilisable.</p>

  <h3 class="sous-titre">Sauvegarde</h3>
  <p>Une base hebergee gratuitement est supprimee au bout de trente jours.
  L'export SQL depuis phpMyAdmin, conserve hors ligne, recree la base entiere
  en une seule importation. La procedure figure en fin de
  <span class="jeton">sql/06_droits.sql</span>.</p>
</section>""")

    # --- 09 revue critique
    corrections = "".join(
        f'<tr><td class="gras">{esc(titre)}</td><td>{esc(constat)}</td>'
        f'<td>{esc(decision)}</td></tr>'
        for titre, constat, decision in C.CORRECTIONS)

    corps.append(f"""
<section class="section saut">
  {titre_section("09", "Revue critique du premier modele")}
  <p class="chapeau">Un premier MCD avait ete produit le 11 novembre 2026. Il
  a ete relu de facon critique avant d'etre implante. Six points ont ete
  corriges ; les consigner vaut mieux que de les effacer, parce qu'ils
  expliquent le modele actuel.</p>
  <table class="doc"><thead><tr><th style="width:46mm">Point</th>
    <th style="width:62mm">Constat</th><th>Decision</th></tr></thead>
    <tbody>{corrections}</tbody></table>

  <div class="encadre">
    <p class="encadre-titre">Une nuance sur AFFECTER</p>
    <p style="margin-bottom:0">La critique du premier modele portait sur un
    point de formalisme : en MERISE, l'identifiant d'une association est la
    concatenation des identifiants des entites participantes, et y ajouter une
    date en sort. Au niveau relationnel, en revanche, une cle
    <span class="jeton">(matricule, codeStructure, codeService,
    dateDebutAffect)</span> aurait parfaitement fonctionne, et le cours
    lui-meme place une date dans la cle de la relation VENTE. Le passage a une
    entite AFFECTATION n'etait donc pas une correction d'erreur fonctionnelle,
    mais un gain de clarte et de maniabilite : l'application peut designer une
    affectation par son identifiant au lieu de manipuler quatre colonnes a
    chaque cloture. Mieux vaut dire cela que de pretendre avoir corrige une
    faute qui n'en etait pas tout a fait une.</p>
  </div>
</section>""")

    # --- 10 verification
    choix = "".join(
        f'<tr><td class="gras" style="width:38mm">{esc(sujet)}</td>'
        f'<td style="width:52mm">{esc(decision)}</td><td>{esc(raison)}</td></tr>'
        for sujet, decision, raison in C.CHOIX_TECHNIQUES)

    corps.append(f"""
<section class="section saut">
  {titre_section("10", "Verification sur les donnees")}
  <p class="chapeau">Un modele ne vaut que s'il tient a l'epreuve des donnees.
  Le jeu de demonstration compte 520 patients et 1 141 consultations, repartis
  sur les quatorze regions du Senegal, avec de vrais codes CIM-10. Les
  personnes sont fictives.</p>

  <h3 class="sous-titre">Controles d'integrite</h3>
  <p>Six requetes de controle, rassemblees dans la section G de
  <span class="jeton">sql/05_requetes.sql</span> et rejouees en direct par
  l'ecran d'administration, doivent toutes renvoyer zero ligne : consultations
  dont le praticien n'etait pas affecte au service, consultations a plusieurs
  diagnostics principaux, affectations qui se chevauchent, examens realises
  sans interpretation, praticiens sans affectation, fiches patients en
  doublon. Sur les donnees livrees, les six renvoient zero.</p>

  <h3 class="sous-titre">Tests automatises</h3>
  <p>71 tests tournent sur une copie construite a partir des memes scripts SQL
  que ceux importes dans phpMyAdmin. Tester le vrai schema, et non un schema
  simplifie, est le seul moyen pour qu'un test prouve quelque chose. Ils
  couvrent l'authentification, le cloisonnement des cinq profils, chaque regle
  de gestion, le refus par la base des operations interdites, et un parcours
  complet du patient, de l'accueil au laboratoire.</p>

  <h3 class="sous-titre">Choix techniques et leurs raisons</h3>
  <table class="doc"><thead><tr><th>Sujet</th><th>Decision</th>
    <th>Raison</th></tr></thead><tbody>{choix}</tbody></table>
</section>""")

    return page_html("Dossier de modelisation - SuiviSante", "".join(corps))


# =====================================================================
#  Rendu PDF
# =====================================================================
PIED = """
<div style="font-family:Inter,Arial,sans-serif;font-size:7.5pt;color:#6b7d7a;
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
        f'<h2 style="font-family:Inter,sans-serif;font-size:17px;'
        f'margin:0 0 8px;color:#07463e">{esc(titre)}</h2>'
        f'{fabrique()}</section>'
        for titre, fabrique in
        [(t, f) for _, (t, f) in diagrammes.VUES.items()])

    html = f"""<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8">
{POLICES}<style>
body {{ margin:0; padding:30px; background:#fff; width:1340px;
       font-family:Inter,sans-serif; }}
h1 {{ font-size:23px; margin:0 0 4px; letter-spacing:-.02em; color:#04312c; }}
.sous {{ color:#4a5c59; font-size:13px; margin:0 0 22px; }}
{diagrammes.FEUILLE_SCHEMA}
.legende-schema {{ display:flex; flex-wrap:wrap; gap:18px; font-size:12px;
  color:#4a5c59; margin:0 0 22px; }}
.legende-schema b {{ color:#111c1a; }}
</style></head><body>
<h1>{esc(TITRE_PROJET)}</h1>
<p class="sous">Modele conceptuel de donnees &middot; {esc(ETABLISSEMENT)}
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
        ecrire_pdf(navigateur, document_presentation(),
                   SORTIE / nom_presentation,
                   "Document de presentation - SuiviSante")
        ecrire_pdf(navigateur, document_mcd(),
                   SORTIE / f"MCD_{NOM_PROJET}.pdf",
                   "Modele conceptuel de donnees - SuiviSante")
        ecrire_pdf(navigateur, document_ecrans(),
                   SORTIE / f"Dossier_des_ecrans_{NOM_PROJET}.pdf",
                   "Dossier des ecrans - SuiviSante")
        ecrire_pdf(navigateur, document_modelisation(),
                   SORTIE / f"Dossier_de_modelisation_{NOM_PROJET}.pdf",
                   "Dossier de modelisation - SuiviSante")
        image_mcd(navigateur)
        navigateur.close()


if __name__ == "__main__":
    principal()

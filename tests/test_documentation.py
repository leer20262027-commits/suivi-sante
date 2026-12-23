# -*- coding: utf-8 -*-
"""
Coherence entre la documentation et la base.

Ces tests garantissent qu'aucune colonne n'est documentee sans exister,
et qu'aucune colonne n'existe sans etre documentee. C'est ce qui permet
d'affirmer que le dictionnaire de donnees livre decrit exactement la
base livree.
"""
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "scripts"))

import contenu_modele  # noqa: E402
from analyser_schema import analyser  # noqa: E402

TABLES = analyser()


def test_dix_neuf_tables():
    assert len(TABLES) == 19


def test_chaque_table_a_une_cle_primaire():
    sans_cle = [nom for nom, table in TABLES.items() if not table["cle_primaire"]]
    assert sans_cle == [], f"Tables sans cle primaire : {sans_cle}"


def test_chaque_table_a_un_role_documente():
    manquantes = [nom for nom in TABLES if nom not in contenu_modele.ROLES]
    assert manquantes == [], f"Roles manquants : {manquantes}"


def test_toute_colonne_est_commentee():
    manquantes = []
    for nom_table, table in TABLES.items():
        for colonne in table["colonnes"]:
            cle = f"{nom_table}.{colonne['nom']}"
            if cle not in contenu_modele.COMMENTAIRES:
                manquantes.append(cle)
    assert manquantes == [], f"Commentaires manquants : {manquantes}"


def test_aucun_commentaire_orphelin():
    orphelins = []
    for cle in contenu_modele.COMMENTAIRES:
        nom_table, _, nom_colonne = cle.partition(".")
        table = TABLES.get(nom_table)
        if table is None:
            orphelins.append(cle)
            continue
        if nom_colonne not in [c["nom"] for c in table["colonnes"]]:
            orphelins.append(cle)
    assert orphelins == [], f"Commentaires sans colonne : {orphelins}"


def test_chaque_relation_a_ses_dependances_fonctionnelles():
    documentees = {nom for nom, _ in contenu_modele.DEPENDANCES}
    manquantes = set(TABLES) - documentees
    assert manquantes == set(), f"Dependances manquantes : {manquantes}"


def test_les_regles_de_gestion_sont_numerotees_sans_trou():
    codes = [code for code, _ in contenu_modele.REGLES]
    attendus = [f"RG{numero:02d}" for numero in range(1, len(codes) + 1)]
    assert codes == attendus


def test_integrite_referentielle_declaree_partout():
    """Chaque cle etrangere doit declarer une regle de suppression explicite."""
    sans_regle = []
    for nom_table, table in TABLES.items():
        for fk in table["etrangeres"]:
            if fk["on_delete"] not in ("CASCADE", "RESTRICT", "SET NULL"):
                sans_regle.append(f"{nom_table}.{fk['nom']}")
    assert sans_regle == [], f"Regles ON DELETE douteuses : {sans_regle}"


def test_les_referentiels_sont_proteges_en_suppression():
    """
    Supprimer une entree de referentiel ne doit jamais effacer en cascade
    des donnees de soin.
    """
    referentiels = {"REGION", "DEPARTEMENT", "TYPE_STRUCTURE", "MALADIE",
                    "MEDICAMENT", "TYPE_EXAMEN", "SPECIALITE", "PROFIL"}
    fautes = []
    for nom_table, table in TABLES.items():
        for fk in table["etrangeres"]:
            if fk["table_cible"] in referentiels and fk["on_delete"] == "CASCADE":
                fautes.append(f"{nom_table}.{fk['nom']} -> {fk['table_cible']}")
    assert fautes == [], f"Cascades interdites sur referentiel : {fautes}"


def test_tous_les_ecrans_sont_documentes():
    """Chaque ecran du dossier des ecrans a un identifiant unique."""
    identifiants = [ecran[0] for ecran in contenu_modele.ECRANS]
    assert len(identifiants) == len(set(identifiants))
    assert len(identifiants) >= 20

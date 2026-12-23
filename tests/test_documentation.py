# -*- coding: utf-8 -*-
"""
Cohérence entre la documentation et la base.

Ces tests garantissent qu'aucune colonne n'est documentée sans exister,
et qu'aucune colonne n'existe sans être documentée. C'est ce qui permet
d'affirmer que le dictionnaire de données livre décrit exactement la
base livrée.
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
    assert sans_cle == [], f"Tables sans clé primaire : {sans_cle}"


def test_chaque_table_a_un_role_documente():
    manquantes = [nom for nom in TABLES if nom not in contenu_modele.ROLES]
    assert manquantes == [], f"Rôles manquants : {manquantes}"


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
    assert manquantes == set(), f"Dépendances manquantes : {manquantes}"


def test_les_regles_de_gestion_sont_numerotees_sans_trou():
    codes = [code for code, _ in contenu_modele.REGLES]
    attendus = [f"RG{numero:02d}" for numero in range(1, len(codes) + 1)]
    assert codes == attendus


def test_integrite_referentielle_declaree_partout():
    """Chaque clé etrangere doit déclarer une règle de suppression explicite."""
    sans_regle = []
    for nom_table, table in TABLES.items():
        for fk in table["etrangeres"]:
            if fk["on_delete"] not in ("CASCADE", "RESTRICT", "SET NULL"):
                sans_regle.append(f"{nom_table}.{fk['nom']}")
    assert sans_regle == [], f"Règles ON DELETE douteuses : {sans_regle}"


def test_les_referentiels_sont_proteges_en_suppression():
    """
    Supprimer une entrée de référentiel ne doit jamais effacer en cascade
    des données de soin.
    """
    referentiels = {"REGION", "DEPARTEMENT", "TYPE_STRUCTURE", "MALADIE",
                    "MEDICAMENT", "TYPE_EXAMEN", "SPECIALITE", "PROFIL"}
    fautes = []
    for nom_table, table in TABLES.items():
        for fk in table["etrangeres"]:
            if fk["table_cible"] in referentiels and fk["on_delete"] == "CASCADE":
                fautes.append(f"{nom_table}.{fk['nom']} -> {fk['table_cible']}")
    assert fautes == [], f"Cascades interdites sur référentiel : {fautes}"


def test_tous_les_ecrans_sont_documentes():
    """Chaque écran du dossier des écrans à un identifiant unique."""
    identifiants = [ecran[0] for ecran in contenu_modele.ECRANS]
    assert len(identifiants) == len(set(identifiants))
    assert len(identifiants) >= 20


# ---------------------------------------------------------------------
# Coherence du jeu de donnees avec les regles de gestion
# ---------------------------------------------------------------------
def _lignes_utilisateur():
    """Les comptes écrits dans 02_donnees.sql, champ par champ."""
    texte = (RACINE / "sql" / "02_donnees.sql").read_text(encoding="utf-8")
    debut = texte.index("INSERT INTO UTILISATEUR")
    bloc = texte[debut:texte.index(";", debut)]
    lignes = []
    for ligne in bloc.split("\n")[1:]:
        ligne = ligne.strip().rstrip(",").strip()
        if not ligne.startswith("("):
            continue
        lignes.append([c.strip() for c in ligne[1:-1].split(", ")])
    return lignes


def test_comptes_praticiens_rattaches_a_un_matricule():
    """RG22 : un compte PRAT ou LABO porte toujours un matricule.

    Les données se chargeaient avant les déclencheurs, ce qui masquait
    deux comptes incomplets. Ce contrôle les rattrape sans serveur MySQL.
    """
    for champs in _lignes_utilisateur():
        login, profil, matricule = champs[0], champs[3].strip("'"), champs[6]
        if profil in ("PRAT", "LABO"):
            assert matricule != "NULL", f"{login} : profil {profil} sans matricule"


def test_comptes_locaux_rattaches_a_un_service():
    """RG22 : les profils de terrain désignent une structure et un service."""
    for champs in _lignes_utilisateur():
        login, profil = champs[0], champs[3].strip("'")
        structure, service = champs[4], champs[5]
        if profil in ("PRAT", "LABO", "ACCU"):
            assert structure != "NULL", f"{login} : sans structure"
            assert service != "NULL", f"{login} : sans service"
        assert (structure == "NULL") == (service == "NULL"), \
            f"{login} : structure et service doivent être fournis ensemble"

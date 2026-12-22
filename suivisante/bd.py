# -*- coding: utf-8 -*-
"""
Acces a la base de donnees.

Principes retenus :
  - AUCUN ORM. Le projet porte sur les bases de donnees : les requetes
    SQL sont ecrites a la main et visibles dans suivisante/requetes.py.
  - Toutes les requetes sont PREPAREES. Aucune valeur n'est concatenee
    dans une chaine SQL, ce qui ferme la porte aux injections.
  - Une connexion par requete HTTP, fermee a la fin de la requete.
  - Le SGBD du projet est MySQL. SQLite n'est accepte que pour la
    demonstration hors ligne et les tests ; les deux seules differences
    de dialecte utilisees par l'application sont centralisees ici.
"""
import decimal
import os
import sqlite3
from contextlib import contextmanager

from flask import current_app, g

try:
    import pymysql
    from pymysql.cursors import DictCursor
except ImportError:  # pragma: no cover - utile seulement en mode sqlite
    pymysql = None
    DictCursor = None


class ErreurBase(RuntimeError):
    """Erreur technique d'acces a la base, presentee proprement a l'ecran."""


# ---------------------------------------------------------------- moteur
def moteur() -> str:
    return current_app.config.get("DB_ENGINE", "mysql").lower()


def connexion():
    """Connexion de la requete HTTP courante (creee a la demande)."""
    if "connexion_bd" not in g:
        if moteur() == "sqlite":
            chemin = current_app.config["SQLITE_PATH"]
            cnx = sqlite3.connect(chemin, timeout=10)
            cnx.row_factory = sqlite3.Row
            cnx.execute("PRAGMA foreign_keys = ON")
            g.connexion_bd = cnx
        else:
            if pymysql is None:
                raise ErreurBase("Le pilote PyMySQL n'est pas installe.")
            try:
                g.connexion_bd = pymysql.connect(
                    host=current_app.config["DB_HOST"],
                    port=int(current_app.config["DB_PORT"]),
                    user=current_app.config["DB_USER"],
                    password=current_app.config["DB_PASSWORD"],
                    database=current_app.config["DB_NAME"],
                    charset="utf8mb4",
                    cursorclass=DictCursor,
                    autocommit=False,
                    connect_timeout=10,
                )
            except Exception as erreur:  # noqa: BLE001
                raise ErreurBase(str(erreur)) from erreur
    return g.connexion_bd


def fermer_connexion(_exception=None):
    cnx = g.pop("connexion_bd", None)
    if cnx is not None:
        try:
            cnx.close()
        except Exception:  # noqa: BLE001, S110
            pass


# ------------------------------------------------------------- dialecte
def _adapter(sql: str) -> str:
    """Traduit les marqueurs de parametres pour SQLite."""
    if moteur() == "sqlite":
        return sql.replace("%s", "?")
    return sql


def expression_age(colonne_naissance: str, date_reference: str) -> str:
    """
    Age en annees revolues, ecrit de facon portable.

    date_reference est un litteral SQL produit par l'application
    (par exemple "'2026-12-21'"), jamais une saisie d'utilisateur.
    L'age n'etant jamais stocke (RG16), il est toujours calcule ainsi.
    """
    n, r = colonne_naissance, date_reference
    # MySQL n'accepte pas INTEGER comme cible de CAST : il faut SIGNED.
    entier = "INTEGER" if moteur() == "sqlite" else "SIGNED"
    return (f"(CAST(SUBSTR({r}, 1, 4) AS {entier})"
            f" - CAST(SUBSTR({n}, 1, 4) AS {entier})"
            f" - (CASE WHEN SUBSTR({r}, 6, 5) < SUBSTR({n}, 6, 5)"
            f" THEN 1 ELSE 0 END))")


def maintenant_sql() -> str:
    """Horodatage courant, selon le moteur."""
    return "DATETIME('now','localtime')" if moteur() == "sqlite" else "NOW()"


def aujourdhui_sql() -> str:
    return "DATE('now','localtime')" if moteur() == "sqlite" else "CURDATE()"


# ---------------------------------------------------------- interrogation
def _normaliser(valeur):
    """
    Ramene les valeurs du pilote MySQL a des types Python ordinaires.

    PyMySQL rend les colonnes DECIMAL, et le resultat de SUM() ou de
    ROUND(), sous forme de decimal.Decimal. Or un Decimal ne se multiplie
    pas par un float et ne se serialise pas en JSON : sans cette
    conversion, une page de statistiques tombe en TypeError alors que la
    meme requete passe sur SQLite, qui rend des flottants.

    La conversion se fait ici, au seul endroit ou les lignes entrent dans
    l'application, plutot qu'au cas par cas dans chaque calcul.
    """
    if isinstance(valeur, decimal.Decimal):
        if valeur == valeur.to_integral_value():
            return int(valeur)
        return float(valeur)
    return valeur


def _lignes(curseur):
    return [{cle: _normaliser(val) for cle, val in dict(ligne).items()}
            for ligne in curseur.fetchall()]


def interroger(sql: str, parametres=()):
    """Renvoie toutes les lignes, sous forme de liste de dictionnaires."""
    cnx = connexion()
    curseur = cnx.cursor()
    try:
        curseur.execute(_adapter(sql), tuple(parametres))
        return _lignes(curseur)
    finally:
        curseur.close()


def une_ligne(sql: str, parametres=()):
    """Renvoie la premiere ligne, ou None."""
    lignes = interroger(sql, parametres)
    return lignes[0] if lignes else None


def une_valeur(sql: str, parametres=(), defaut=None):
    ligne = une_ligne(sql, parametres)
    if not ligne:
        return defaut
    return next(iter(ligne.values()))


def executer(sql: str, parametres=()):
    """Execute un ordre d'ecriture et renvoie le nombre de lignes touchees."""
    cnx = connexion()
    curseur = cnx.cursor()
    try:
        curseur.execute(_adapter(sql), tuple(parametres))
        return curseur.rowcount
    finally:
        curseur.close()


def dernier_identifiant():
    cnx = connexion()
    if moteur() == "sqlite":
        return cnx.execute("SELECT last_insert_rowid()").fetchone()[0]
    curseur = cnx.cursor()
    try:
        curseur.execute("SELECT LAST_INSERT_ID() AS id")
        return curseur.fetchone()["id"]
    finally:
        curseur.close()


@contextmanager
def transaction():
    """
    Bloc transactionnel : tout reussit, ou rien n'est ecrit.

        with transaction():
            executer(...)
            executer(...)

    Utilise par exemple pour la mutation d'un praticien (cloture de
    l'affectation en cours puis ouverture de la nouvelle), ou pour
    l'enregistrement d'une consultation avec ses diagnostics.
    """
    cnx = connexion()
    try:
        yield cnx
        cnx.commit()
    except Exception:
        cnx.rollback()
        raise


# ------------------------------------------------------------- diagnostic
def etat_base() -> dict:
    """Renvoie un petit etat de sante de la base, pour la page /sante."""
    try:
        une_valeur("SELECT 1")
    except Exception as erreur:  # noqa: BLE001
        return {"accessible": False, "message": str(erreur)}
    return {
        "accessible": True,
        "moteur": moteur(),
        "patients": une_valeur("SELECT COUNT(*) AS n FROM PATIENT", defaut=0),
        "consultations": une_valeur(
            "SELECT COUNT(*) AS n FROM CONSULTATION", defaut=0),
    }


def chemin_sqlite_par_defaut() -> str:
    racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(racine, "demo.sqlite")

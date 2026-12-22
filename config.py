# -*- coding: utf-8 -*-
"""
Configuration de l'application, lue dans les variables d'environnement.

Aucun identifiant de connexion n'est ecrit dans le code : en local ils
viennent du fichier .env (ignore par Git), en ligne des variables
d'environnement de Render. C'est exactement ce que demande l'enonce.
"""
import os
from pathlib import Path

RACINE = Path(__file__).resolve().parent


def _charger_env():
    """
    Lit .env sans dependance supplementaire. Une variable deja presente
    dans l'environnement n'est jamais ecrasee : en production, c'est
    Render qui decide.
    """
    fichier = RACINE / ".env"
    if not fichier.exists():
        return
    for ligne in fichier.read_text(encoding="utf-8").splitlines():
        ligne = ligne.strip()
        if not ligne or ligne.startswith("#") or "=" not in ligne:
            continue
        cle, _, valeur = ligne.partition("=")
        cle, valeur = cle.strip(), valeur.strip().strip('"').strip("'")
        os.environ.setdefault(cle, valeur)


_charger_env()


def _booleen(nom, defaut=False):
    return os.environ.get(nom, str(defaut)).strip().lower() in ("1", "true", "oui", "yes")


class Configuration:
    # --- securite
    SECRET_KEY = os.environ.get("SECRET_KEY", "cle-de-developpement-a-remplacer")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _booleen("COOKIE_SECURISE", not _booleen("FLASK_DEBUG"))
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 8  # 8 heures

    # --- base de donnees
    DB_ENGINE = os.environ.get("DB_ENGINE", "mysql")
    DB_HOST = os.environ.get("DB_HOST", "sql.freedb.tech")
    DB_PORT = os.environ.get("DB_PORT", "3306")
    DB_NAME = os.environ.get("DB_NAME", "")
    DB_USER = os.environ.get("DB_USER", "")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
    SQLITE_PATH = os.environ.get("SQLITE_PATH", str(RACINE / "demo.sqlite"))

    # --- application
    DEBUG = _booleen("FLASK_DEBUG")
    VERSION = "1.5"
    NOM_APPLICATION = "SuiviSante"
    SOUS_TITRE = "Suivi des consultations et des patients"
    ETABLISSEMENT = "ENSAE Senegal - ISE 2e annee - Bases de donnees 01"
    ENDPOINTS_SANS_CSRF = ()
    MAX_CONTENT_LENGTH = 1 * 1024 * 1024  # 1 Mo : aucun telechargement de fichier

    @staticmethod
    def configuration_incomplete():
        """Renvoie la liste des variables manquantes, pour la page /sante."""
        if os.environ.get("DB_ENGINE", "mysql").lower() == "sqlite":
            return []
        return [nom for nom in ("DB_NAME", "DB_USER", "DB_PASSWORD")
                if not os.environ.get(nom)]

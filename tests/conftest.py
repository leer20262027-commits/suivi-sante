# -*- coding: utf-8 -*-
"""
Socle des tests.

Les tests tournent sur une copie SQLite construite à partir des MEMES
scripts SQL que ceux importes dans phpMyAdmin. Tester sur le vrai
schéma, et non sur un schéma simplifie, est le seul moyen pour que les
tests prouvent quelque chose.
"""
import shutil
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(RACINE / "scripts"))

from suivisante import creer_application  # noqa: E402


@pytest.fixture(scope="session")
def base_modele(tmp_path_factory):
    """Construit une fois la base de démonstration, puis la recopie."""
    import demo_sqlite

    cible = tmp_path_factory.mktemp("bd") / "modele.sqlite"
    demo_sqlite.construire(cible)
    return cible


@pytest.fixture()
def application(base_modele, tmp_path):
    copie = tmp_path / "test.sqlite"
    shutil.copy(base_modele, copie)
    app = creer_application({
        "TESTING": True,
        "DB_ENGINE": "sqlite",
        "SQLITE_PATH": str(copie),
        "SECRET_KEY": "cle-de-test",
        "SESSION_COOKIE_SECURE": False,
        "WTF_CSRF_ENABLED": False,
    })
    return app


@pytest.fixture()
def client(application):
    return application.test_client()


@pytest.fixture()
def contexte(application):
    with application.app_context():
        yield application


def connecter(client, login, mot_de_passe):
    """Ouvre une session applicative et renvoie la réponse."""
    page = client.get("/connexion")
    jeton = _extraire_jeton(page.get_data(as_text=True))
    return client.post("/connexion", data={
        "login": login, "motDePasse": mot_de_passe, "jeton_csrf": jeton,
    }, follow_redirects=True)


def jeton_de(client, chemin):
    """Recupere le jeton anti-CSRF présent dans une page."""
    page = client.get(chemin)
    return _extraire_jeton(page.get_data(as_text=True))


def _extraire_jeton(html):
    marqueur = 'name="jeton_csrf" value="'
    debut = html.find(marqueur)
    if debut == -1:
        return ""
    debut += len(marqueur)
    return html[debut:html.find('"', debut)]


COMPTES = {
    "admin": ("admin", "Admin@2026"),
    "accueil": ("accueil.pikine", "Accueil@2026"),
    "praticien": ("dr.pikine", "Praticien@2026"),
    "labo": ("labo.pikine", "Labo@2026"),
    "responsable": ("resp.national", "Resp@2026"),
}

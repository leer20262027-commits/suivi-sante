# -*- coding: utf-8 -*-
"""Authentification, cloisonnement des profils et ecrans principaux."""
import pytest

from conftest import COMPTES, connecter, jeton_de


# ------------------------------------------------------- authentification
def test_page_connexion_accessible(client):
    reponse = client.get("/connexion")
    assert reponse.status_code == 200
    assert "Connexion" in reponse.get_data(as_text=True)


def test_sante_repond(client):
    reponse = client.get("/sante")
    assert reponse.status_code == 200
    assert reponse.get_json()["statut"] == "ok"


def test_acces_refuse_sans_session(client):
    reponse = client.get("/praticien/", follow_redirects=False)
    assert reponse.status_code == 302
    assert "/connexion" in reponse.headers["Location"]


def test_mot_de_passe_incorrect_refuse(client):
    reponse = connecter(client, "dr.pikine", "mauvais_mot_de_passe")
    assert "incorrect" in reponse.get_data(as_text=True).lower()


def test_login_inexistant_refuse(client):
    reponse = connecter(client, "personne.inconnue", "peu importe")
    assert "incorrect" in reponse.get_data(as_text=True).lower()


@pytest.mark.parametrize("profil", list(COMPTES))
def test_connexion_de_chaque_profil(client, profil):
    login, mot_de_passe = COMPTES[profil]
    reponse = connecter(client, login, mot_de_passe)
    assert reponse.status_code == 200
    assert "Se deconnecter" in reponse.get_data(as_text=True)


def test_deconnexion(client):
    connecter(client, *COMPTES["admin"])
    jeton = jeton_de(client, "/administration/")
    reponse = client.post("/deconnexion", data={"jeton_csrf": jeton},
                          follow_redirects=True)
    assert "Connexion" in reponse.get_data(as_text=True)


# ------------------------------------------------------------- CSRF
def test_post_sans_jeton_csrf_refuse(client):
    connecter(client, *COMPTES["accueil"])
    reponse = client.post("/accueil/patients/nouveau", data={
        "nom": "Test", "prenom": "Test", "sexe": "M",
        "dateNaissance": "2000-01-01", "codeDepartement": "0104",
    })
    assert reponse.status_code == 400


# ------------------------------------------- cloisonnement des profils
CLOISONNEMENT = [
    ("accueil", "/praticien/", 403),
    ("accueil", "/laboratoire/", 403),
    ("accueil", "/statistiques/", 403),
    ("accueil", "/administration/", 403),
    ("praticien", "/laboratoire/", 403),
    ("praticien", "/administration/utilisateurs", 403),
    ("labo", "/praticien/", 403),
    ("labo", "/administration/", 403),
    ("responsable", "/accueil/patients", 403),
    ("responsable", "/praticien/", 403),
    ("responsable", "/laboratoire/", 403),
]


@pytest.mark.parametrize("profil,chemin,attendu", CLOISONNEMENT)
def test_profil_sans_acces(client, profil, chemin, attendu):
    connecter(client, *COMPTES[profil])
    assert client.get(chemin).status_code == attendu


ACCES_AUTORISES = [
    ("accueil", "/accueil/patients"),
    ("accueil", "/accueil/patients/nouveau"),
    ("praticien", "/praticien/"),
    ("praticien", "/praticien/patients"),
    ("praticien", "/praticien/consultations"),
    ("labo", "/laboratoire/"),
    ("labo", "/laboratoire/historique"),
    ("responsable", "/statistiques/"),
    ("responsable", "/statistiques/morbidite"),
    ("responsable", "/statistiques/activite"),
    ("admin", "/administration/"),
    ("admin", "/administration/structures"),
    ("admin", "/administration/praticiens"),
    ("admin", "/administration/referentiels"),
    ("admin", "/administration/utilisateurs"),
    ("admin", "/administration/qualite"),
    ("admin", "/statistiques/"),
]


@pytest.mark.parametrize("profil,chemin", ACCES_AUTORISES)
def test_ecran_accessible(client, profil, chemin):
    connecter(client, *COMPTES[profil])
    reponse = client.get(chemin)
    assert reponse.status_code == 200, f"{chemin} a renvoye {reponse.status_code}"


# ------------------------------------------------------------- recherche
def test_recherche_patient(client):
    connecter(client, *COMPTES["accueil"])
    reponse = client.get("/accueil/patients?q=Di")
    assert reponse.status_code == 200


def test_export_csv(client):
    connecter(client, *COMPTES["responsable"])
    reponse = client.get("/statistiques/export.csv")
    assert reponse.status_code == 200
    assert "text/csv" in reponse.headers["Content-Type"]
    assert "region;maladie;nb_cas" in reponse.get_data(as_text=True)


def test_page_introuvable(client):
    connecter(client, *COMPTES["admin"])
    assert client.get("/administration/structures/INEXISTANT").status_code == 404

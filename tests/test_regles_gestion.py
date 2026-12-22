# -*- coding: utf-8 -*-
"""
Les regles de gestion, verifiees une par une.

Ces tests sont la piece la plus utile du projet : ils transforment le
dossier de modelisation en quelque chose de verifiable. Chaque test
porte le numero de la regle qu'il controle.
"""
import datetime as dt

import pytest

from conftest import COMPTES, connecter, jeton_de
from suivisante import bd, regles, requetes


# =====================================================================
#  Regles verifiees par la couche applicative
# =====================================================================
def test_rg08_doublon_de_patient_refuse(contexte):
    """Un patient deja enregistre ne peut pas l'etre une seconde fois."""
    with contexte.test_request_context():
        existant = requetes.rechercher_patients(limite=1)[0]
        erreurs = regles.valider_patient({
            "nom": existant["nomPatient"],
            "prenom": existant["prenomPatient"],
            "sexe": existant["sexePatient"],
            "dateNaissance": str(existant["dateNaissPatient"])[:10],
            "codeDepartement": "0104",
        })
    assert any("existe" in erreur and "deja" in erreur for erreur in erreurs)


def test_rg09_departement_obligatoire(contexte):
    with contexte.test_request_context():
        erreurs = regles.valider_patient({
            "nom": "Sarr", "prenom": "Awa", "sexe": "F",
            "dateNaissance": "1995-04-12", "codeDepartement": "",
        }, verifier_doublon=False)
    assert any("departement de residence" in erreur for erreur in erreurs)


def test_date_de_naissance_future_refusee(contexte):
    demain = (dt.date.today() + dt.timedelta(days=1)).isoformat()
    with contexte.test_request_context():
        erreurs = regles.valider_patient({
            "nom": "Ba", "prenom": "Modou", "sexe": "M",
            "dateNaissance": demain, "codeDepartement": "0104",
        }, verifier_doublon=False)
    assert any("futur" in erreur for erreur in erreurs)


def test_rg19_praticien_non_affecte_refuse(contexte):
    """
    Le praticien d'une consultation doit etre affecte au service a la
    date de l'acte. On prend un praticien et un service qui ne vont pas
    ensemble.
    """
    with contexte.test_request_context():
        affectation = bd.une_ligne(
            "SELECT * FROM V_AFFECTATION_COURANTE LIMIT 1")
        autre_service = bd.une_ligne(
            """SELECT codeStructure, codeService FROM SERVICE
                WHERE NOT (codeStructure = %s AND codeService = %s) LIMIT 1""",
            (affectation["codeStructure"], affectation["codeService"]))
        erreurs = regles.valider_consultation({
            "idPatient": "PAT0000001",
            "matricule": affectation["matricule"],
            "codeStructure": autre_service["codeStructure"],
            "codeService": autre_service["codeService"],
            "type": "SUIVI", "motif": "Essai RG19",
            "dateHeure": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        })
    assert any("pas affecte a ce service" in erreur for erreur in erreurs)


def test_rg19_praticien_affecte_accepte(contexte):
    with contexte.test_request_context():
        affectation = bd.une_ligne(
            "SELECT * FROM V_AFFECTATION_COURANTE LIMIT 1")
        erreurs = regles.valider_consultation({
            "idPatient": "PAT0000001",
            "matricule": affectation["matricule"],
            "codeStructure": affectation["codeStructure"],
            "codeService": affectation["codeService"],
            "type": "SUIVI", "motif": "Essai RG19 valide",
            "dateHeure": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        })
    assert erreurs == []


def test_rg12_un_seul_diagnostic_principal(contexte):
    with contexte.test_request_context():
        consultation = bd.une_ligne(
            """SELECT idConsultation FROM DIAGNOSTIC
                WHERE typeDiagnostic = 'PRINCIPAL' LIMIT 1""")
        erreurs = regles.valider_diagnostic(
            consultation["idConsultation"], "I10", "PRINCIPAL", "SIMPLE")
    assert any("deja un diagnostic principal" in erreur for erreur in erreurs)


def test_rg07_affectations_sans_chevauchement(contexte):
    with contexte.test_request_context():
        affectation = bd.une_ligne(
            "SELECT * FROM V_AFFECTATION_COURANTE LIMIT 1")
        erreurs = regles.valider_affectation(
            affectation["matricule"], affectation["codeStructure"],
            affectation["codeService"], dt.date.today().isoformat())
    assert any("chevauche" in erreur for erreur in erreurs)


def test_rg15_interpretation_hors_liste_refusee(contexte):
    with contexte.test_request_context():
        erreurs = regles.valider_resultat_examen(2.5, "PEUT_ETRE", "g/dl")
    assert any("liste" in erreur for erreur in erreurs)


def test_domaine_temperature_hors_bornes(contexte):
    with contexte.test_request_context():
        donnees = {
            "idPatient": "PAT0000001", "matricule": "MAT10001",
            "codeStructure": "STR001", "codeService": "S01",
            "type": "SUIVI", "motif": "Essai", "temperature": "52",
            "dateHeure": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        erreurs = regles.valider_consultation(donnees,
                                              controler_affectation=False)
    assert any("temperature" in erreur for erreur in erreurs)


def test_tension_incoherente_refusee(contexte):
    with contexte.test_request_context():
        erreurs = regles.valider_consultation({
            "idPatient": "PAT0000001", "matricule": "MAT10001",
            "codeStructure": "STR001", "codeService": "S01",
            "type": "SUIVI", "motif": "Essai",
            "tensionSyst": "70", "tensionDiast": "120",
            "dateHeure": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }, controler_affectation=False)
    assert any("systolique" in erreur for erreur in erreurs)


# =====================================================================
#  Regles verifiees par la BASE elle-meme
# =====================================================================
def test_rg17_suppression_patient_avec_consultations_refusee(contexte):
    """Integrite referentielle ON DELETE RESTRICT."""
    with contexte.test_request_context():
        patient = bd.une_ligne(
            "SELECT idPatient FROM CONSULTATION LIMIT 1")
        with pytest.raises(Exception):
            with bd.transaction():
                requetes.supprimer_patient(patient["idPatient"])


def test_integrite_referentielle_departement_inexistant(contexte):
    with contexte.test_request_context():
        with pytest.raises(Exception):
            with bd.transaction():
                requetes.creer_patient({
                    "nom": "Test", "prenom": "Test", "sexe": "M",
                    "dateNaissance": "2000-01-01", "codeDepartement": "9999",
                })


def test_rg12_index_unique_bloque_second_principal(contexte):
    """
    Meme en contournant la couche applicative, la base refuse un second
    diagnostic principal : c'est l'index unique sur la colonne generee.
    """
    with contexte.test_request_context():
        consultation = bd.une_ligne(
            """SELECT idConsultation FROM DIAGNOSTIC
                WHERE typeDiagnostic = 'PRINCIPAL' LIMIT 1""")
        deja = bd.une_ligne(
            "SELECT codeCIM FROM DIAGNOSTIC WHERE idConsultation = %s",
            (consultation["idConsultation"],))
        autre = bd.une_ligne(
            "SELECT codeCIM FROM MALADIE WHERE codeCIM <> %s LIMIT 1",
            (deja["codeCIM"],))
        with pytest.raises(Exception):
            with bd.transaction():
                requetes.ajouter_diagnostic(
                    consultation["idConsultation"], autre["codeCIM"],
                    "PRINCIPAL", "SIMPLE")


def test_rg14_medicament_en_double_refuse(contexte):
    with contexte.test_request_context():
        ligne = bd.une_ligne(
            "SELECT idConsultation, codeMedicament FROM PRESCRIPTION LIMIT 1")
        with pytest.raises(Exception):
            with bd.transaction():
                requetes.ajouter_prescription(
                    ligne["idConsultation"], ligne["codeMedicament"],
                    "1 comprime", 5, 10)


def test_rg20_deux_consultations_meme_horodatage_refusees(contexte):
    with contexte.test_request_context():
        existante = bd.une_ligne(
            """SELECT idPatient, dateHeureConsult, matricule, codeStructure,
                      codeService
                 FROM CONSULTATION LIMIT 1""")
        with pytest.raises(Exception):
            with bd.transaction():
                requetes.creer_consultation({
                    "dateHeure": str(existante["dateHeureConsult"]),
                    "type": "SUIVI", "motif": "Doublon horaire",
                    "idPatient": existante["idPatient"],
                    "matricule": existante["matricule"],
                    "codeStructure": existante["codeStructure"],
                    "codeService": existante["codeService"],
                })


# =====================================================================
#  Controles de qualite sur le jeu de donnees livre
# =====================================================================
def test_tous_les_controles_qualite_sont_a_zero(contexte):
    """Le jeu de donnees livre respecte toutes les regles de gestion."""
    with contexte.test_request_context():
        controles = requetes.controles_qualite()
    anomalies = {c["libelle"]: c["anomalies"] for c in controles}
    assert all(valeur == 0 for valeur in anomalies.values()), anomalies


def test_age_et_imc_ne_sont_pas_stockes(contexte):
    """RG16 : aucune colonne age ou imc dans le schema."""
    with contexte.test_request_context():
        colonnes = bd.interroger("SELECT * FROM PATIENT LIMIT 1")[0].keys()
    assert not any(nom.lower().startswith("age") for nom in colonnes)
    with contexte.test_request_context():
        colonnes = bd.interroger("SELECT * FROM CONSULTATION LIMIT 1")[0].keys()
    assert not any("imc" in nom.lower() for nom in colonnes)


# =====================================================================
#  Parcours complet : accueil -> praticien -> laboratoire
# =====================================================================
def test_parcours_complet_du_patient(client, contexte):
    """
    Scenario de bout en bout, celui de la soutenance :
      1. l'agent d'accueil enregistre un patient ;
      2. le praticien le recoit, pose un diagnostic, prescrit, demande
         un examen ;
      3. le laboratoire saisit le resultat ;
      4. le praticien voit le resultat.
    """
    # 1. enregistrement par l'accueil
    connecter(client, *COMPTES["accueil"])
    jeton = jeton_de(client, "/accueil/patients/nouveau")
    reponse = client.post("/accueil/patients/nouveau", data={
        "jeton_csrf": jeton, "nom": "Testeur", "prenom": "Fatou",
        "sexe": "F", "dateNaissance": "1992-07-14",
        "telephone": "770000001", "adresse": "Quartier Test, Pikine",
        "codeDepartement": "0104",
    }, follow_redirects=True)
    assert reponse.status_code == 200
    page = reponse.get_data(as_text=True)
    assert "Testeur" in page

    with contexte.test_request_context():
        patient = bd.une_ligne(
            "SELECT idPatient FROM PATIENT WHERE nomPatient = 'Testeur'")
    assert patient is not None
    id_patient = patient["idPatient"]

    # 2. consultation par le praticien
    client2 = contexte.test_client()
    connecter(client2, *COMPTES["praticien"])
    chemin = f"/praticien/patients/{id_patient}/consulter"
    jeton = jeton_de(client2, chemin)
    reponse = client2.post(chemin, data={
        "jeton_csrf": jeton,
        "dateHeure": dt.datetime.now().strftime("%Y-%m-%dT%H:%M"),
        "type": "PREMIERE_VISITE", "motif": "Fievre depuis deux jours",
        "temperature": "39.1", "poids": "62", "taille": "1.65",
        "tensionSyst": "120", "tensionDiast": "80", "cout": "1000",
        "observation": "Etat general conserve.",
    }, follow_redirects=True)
    assert reponse.status_code == 200

    with contexte.test_request_context():
        consultation = bd.une_ligne(
            "SELECT idConsultation FROM CONSULTATION WHERE idPatient = %s",
            (id_patient,))
    assert consultation is not None
    id_consultation = consultation["idConsultation"]
    base = f"/praticien/consultations/{id_consultation}"

    # diagnostic principal
    jeton = jeton_de(client2, base)
    client2.post(f"{base}/diagnostic", data={
        "jeton_csrf": jeton, "codeCIM": "B50.9",
        "typeDiagnostic": "PRINCIPAL", "stadeGravite": "SIMPLE",
    }, follow_redirects=True)

    # prescription
    jeton = jeton_de(client2, base)
    client2.post(f"{base}/prescription", data={
        "jeton_csrf": jeton, "codeMedicament": "MED0001",
        "posologie": "1 comprime matin et soir", "dureeTraitement": "3",
        "quantitePrescrite": "6",
    }, follow_redirects=True)

    # demande d'examen
    jeton = jeton_de(client2, base)
    client2.post(f"{base}/examen", data={
        "jeton_csrf": jeton, "codeExamen": "EXA001",
    }, follow_redirects=True)

    with contexte.test_request_context():
        assert requetes.a_deja_un_principal(id_consultation)
        assert len(requetes.prescriptions(id_consultation)) == 1
        examens = requetes.examens_de_la_consultation(id_consultation)
    assert len(examens) == 1
    assert examens[0]["statutExamen"] == "EN_ATTENTE"

    # 3. saisie du resultat par le laboratoire
    client3 = contexte.test_client()
    connecter(client3, *COMPTES["labo"])
    saisie = f"/laboratoire/saisir/{id_consultation}/EXA001"
    jeton = jeton_de(client3, saisie)
    reponse = client3.post(saisie, data={
        "jeton_csrf": jeton, "valeurResultat": "", "interpretation": "POSITIF",
    }, follow_redirects=True)
    assert reponse.status_code == 200

    # 4. le praticien voit le resultat
    with contexte.test_request_context():
        examens = requetes.examens_de_la_consultation(id_consultation)
    assert examens[0]["statutExamen"] == "REALISE"
    assert examens[0]["interpretation"] == "POSITIF"

    page = client2.get(base).get_data(as_text=True)
    assert "Positif" in page

    # l'ordonnance s'affiche
    assert client2.get(f"{base}/ordonnance").status_code == 200

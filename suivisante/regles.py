# -*- coding: utf-8 -*-
"""
Règles de gestion vérifiées par l'application.

Trois couches protègent les données, et c'est voulu :

  1. la BASE : clés, clés etrangeres, CHECK, index uniques. C'est la
     couche qui ne peut pas être contournée, même en se connectant
     directement avec phpMyAdmin ;
  2. les DECLENCHEURS (sql/04_declencheurs.sql) pour les trois règles
     qu'une contrainte déclarative ne sait pas exprimer ;
  3. cette COUCHE APPLICATIVE, qui vérifie les mêmes règles avant
     d'écrire, pour rendre un message clair à l'utilisateur plutôt
     qu'une erreur SQL, et pour garantir les règles 1 et 2 même quand
     l'hébergement gratuit refuse les déclencheurs (erreur #1419).

Chaque fonction renvoie une liste de messages d'erreur. Liste vide =
la saisie est acceptable.
"""
import datetime as dt

from . import requetes

TYPES_CONSULTATION = ("PREMIERE_VISITE", "SUIVI", "URGENCE")
TYPES_DIAGNOSTIC = ("PRINCIPAL", "SECONDAIRE", "SUSPICION")
STADES_GRAVITE = ("SIMPLE", "GRAVE", "TRES_GRAVE")
INTERPRETATIONS = ("POSITIF", "NEGATIF", "NORMAL", "ANORMAL", "NON_CONCLUANT")
SEXES = ("M", "F")


def _decimal(valeur, nom, mini, maxi, erreurs, obligatoire=False):
    """Contrôle d'intégrité de domaine, cote application."""
    if valeur in (None, ""):
        if obligatoire:
            erreurs.append(f"Le champ {nom} est obligatoire.")
        return None
    try:
        nombre = float(str(valeur).replace(",", "."))
    except ValueError:
        erreurs.append(f"Le champ {nom} doit être un nombre.")
        return None
    if not (mini <= nombre <= maxi):
        erreurs.append(f"Le champ {nom} doit être compris entre {mini} et {maxi}.")
        return None
    return nombre


def _entier(valeur, nom, mini, maxi, erreurs, obligatoire=False):
    if valeur in (None, ""):
        if obligatoire:
            erreurs.append(f"Le champ {nom} est obligatoire.")
        return None
    try:
        nombre = int(valeur)
    except ValueError:
        erreurs.append(f"Le champ {nom} doit être un nombre entier.")
        return None
    if not (mini <= nombre <= maxi):
        erreurs.append(f"Le champ {nom} doit être compris entre {mini} et {maxi}.")
        return None
    return nombre


# ---------------------------------------------------------------- patient
def valider_patient(donnees, verifier_doublon=True):
    """RG08, RG09 et intégrité de domaine sur PATIENT."""
    erreurs = []
    if not donnees.get("nom", "").strip():
        erreurs.append("Le nom du patient est obligatoire.")
    if not donnees.get("prenom", "").strip():
        erreurs.append("Le prénom du patient est obligatoire.")
    if donnees.get("sexe") not in SEXES:
        erreurs.append("Le sexe doit être M ou F.")
    naissance = donnees.get("dateNaissance")
    if not naissance:
        erreurs.append("La date de naissance est obligatoire.")
    else:
        try:
            jour = dt.date.fromisoformat(naissance)
        except ValueError:
            erreurs.append("La date de naissance est invalide.")
        else:
            if jour > dt.date.today():
                erreurs.append("La date de naissance ne peut pas être dans le futur.")
            if jour < dt.date(1900, 1, 1):
                erreurs.append("La date de naissance est trop ancienne.")
    if not donnees.get("codeDepartement"):
        erreurs.append("Le département de résidence est obligatoire.")
    telephone = (donnees.get("telephone") or "").strip()
    if telephone and not telephone.replace(" ", "").replace("+", "").isdigit():
        erreurs.append("Le téléphone ne doit contenir que des chiffres.")

    if not erreurs and verifier_doublon:
        doublons = requetes.doublons_possibles(
            donnees["nom"].strip(), donnees["prenom"].strip(), naissance)
        if doublons:
            identifiants = ", ".join(d["idPatient"] for d in doublons)
            erreurs.append(
                "Un patient portant ces nom, prénom et date de naissance existe "
                f"déjà ({identifiants}). Ouvrez sa fiche plutôt que d'en créer "
                "une seconde.")
    return erreurs


# ----------------------------------------------------------- consultation
def valider_consultation(donnees, controler_affectation=True):
    """
    Intégrité de domaine sur CONSULTATION, plus la RG19 et la RG20.
    Les valeurs numériques sont renvoyées converties dans données.
    """
    erreurs = []
    if not donnees.get("idPatient"):
        erreurs.append("Le patient est obligatoire.")
    if not donnees.get("matricule"):
        erreurs.append("Le praticien est obligatoire.")
    if not donnees.get("codeStructure") or not donnees.get("codeService"):
        erreurs.append("Le service de réalisation est obligatoire.")
    if donnees.get("type") not in TYPES_CONSULTATION:
        erreurs.append("Le type de consultation est invalide.")
    if not (donnees.get("motif") or "").strip():
        erreurs.append("Le motif de consultation est obligatoire.")

    donnees["temperature"] = _decimal(donnees.get("temperature"),
                                      "temperature", 30, 45, erreurs)
    donnees["poids"] = _decimal(donnees.get("poids"), "poids", 0.5, 300, erreurs)
    donnees["taille"] = _decimal(donnees.get("taille"), "taille", 0.30, 2.50, erreurs)
    donnees["tensionSyst"] = _entier(donnees.get("tensionSyst"),
                                     "tension systolique", 50, 300, erreurs)
    donnees["tensionDiast"] = _entier(donnees.get("tensionDiast"),
                                      "tension diastolique", 30, 200, erreurs)
    donnees["cout"] = _decimal(donnees.get("cout"), "cout", 0, 1000000, erreurs) or 0
    if (donnees["tensionSyst"] is not None and donnees["tensionDiast"] is not None
            and donnees["tensionSyst"] <= donnees["tensionDiast"]):
        erreurs.append("La tension systolique doit être supérieure à la diastolique.")

    horodatage = donnees.get("dateHeure")
    if not horodatage:
        erreurs.append("La date et l'heure de la consultation sont obligatoires.")
    else:
        try:
            moment = dt.datetime.fromisoformat(horodatage.replace("T", " "))
        except ValueError:
            erreurs.append("La date et l'heure de la consultation sont invalides.")
        else:
            if moment > dt.datetime.now() + dt.timedelta(minutes=5):
                erreurs.append("Une consultation ne peut pas être enregistrée "
                               "dans le futur.")
            donnees["dateHeure"] = moment.strftime("%Y-%m-%d %H:%M:%S")
            if controler_affectation and not erreurs:
                if not requetes.est_affecte_a_la_date(
                        donnees["matricule"], donnees["codeStructure"],
                        donnees["codeService"], moment.date().isoformat()):
                    erreurs.append(
                        "Ce praticien n'est pas affecté à ce service à la date de "
                        "la consultation. Vérifiez son affectation avant "
                        "d'enregistrer l'acte.")
    return erreurs


def valider_diagnostic(id_consultation, code_cim, type_diagnostic, gravite):
    """RG12 : au plus un diagnostic principal par consultation."""
    erreurs = []
    if not code_cim:
        erreurs.append("La maladie est obligatoire.")
    if type_diagnostic not in TYPES_DIAGNOSTIC:
        erreurs.append("Le type de diagnostic est invalide.")
    if gravite not in STADES_GRAVITE:
        erreurs.append("Le stade de gravite est invalide.")
    if (not erreurs and type_diagnostic == "PRINCIPAL"
            and requetes.a_deja_un_principal(id_consultation)):
        erreurs.append(
            "Cette consultation a déjà un diagnostic principal. "
            "Enregistrez celui-ci comme secondaire, ou retirez l'autre.")
    return erreurs


def valider_prescription(posologie, duree, quantite):
    """RG14 et intégrité de domaine sur PRESCRIPTION."""
    erreurs = []
    if not (posologie or "").strip():
        erreurs.append("La posologie est obligatoire.")
    _entier(duree, "durée du traitement", 1, 365, erreurs, obligatoire=True)
    _entier(quantite, "quantité prescrite", 1, 500, erreurs, obligatoire=True)
    return erreurs


def valider_resultat_examen(valeur, interpretation, unite_attendue):
    """RG15 : un examen réalisé porte une interpretation de la liste fermée."""
    erreurs = []
    if interpretation not in INTERPRETATIONS:
        erreurs.append("L'interpretation doit être choisie dans la liste.")
    if unite_attendue and valeur in (None, ""):
        erreurs.append(f"Cet examen attend une valeur chiffrée en {unite_attendue}.")
    if valeur not in (None, ""):
        try:
            float(str(valeur).replace(",", "."))
        except ValueError:
            erreurs.append("La valeur du résultat doit être un nombre.")
    return erreurs


def valider_affectation(matricule, code_structure, code_service, debut, fin=None):
    """RG07 : pas de chevauchement de périodes pour un même praticien."""
    erreurs = []
    if not matricule:
        erreurs.append("Le praticien est obligatoire.")
    if not code_structure or not code_service:
        erreurs.append("Le service d'affectation est obligatoire.")
    try:
        jour_debut = dt.date.fromisoformat(debut)
    except (TypeError, ValueError):
        erreurs.append("La date de début est invalide.")
        return erreurs
    if fin:
        try:
            jour_fin = dt.date.fromisoformat(fin)
        except ValueError:
            erreurs.append("La date de fin est invalide.")
            return erreurs
        if jour_fin < jour_debut:
            erreurs.append("La date de fin précède la date de début.")
            return erreurs
    if not erreurs:
        chevauchements = requetes.affectations_qui_chevauchent(
            matricule, jour_debut.isoformat(), fin)
        if chevauchements:
            erreurs.append(
                "Cette période chevauche une affectation existante "
                f"(à partir du {chevauchements[0]['dateDebutAffect']}). "
                "Clôturez d'abord l'affectation en cours.")
    return erreurs


def valider_utilisateur(donnees, profils_valides):
    """Cohérence profil / rattachement, et robustesse du mot de passe."""
    erreurs = []
    login = (donnees.get("login") or "").strip()
    if len(login) < 4:
        erreurs.append("Le login doit comporter au moins 4 caractères.")
    if not (donnees.get("nomComplet") or "").strip():
        erreurs.append("Le nom complet est obligatoire.")
    if donnees.get("codeProfil") not in profils_valides:
        erreurs.append("Le profil est invalide.")
    mot_de_passe = donnees.get("motDePasse") or ""
    if len(mot_de_passe) < 8:
        erreurs.append("Le mot de passe doit comporter au moins 8 caractères.")
    elif mot_de_passe.isalpha() or mot_de_passe.isdigit():
        erreurs.append("Le mot de passe doit mélanger lettres et chiffres.")
    if donnees.get("codeProfil") in ("PRAT", "LABO") and not donnees.get("matricule"):
        erreurs.append("Un compte praticien ou laboratoire doit être rattaché "
                       "à un praticien.")
    if (donnees.get("codeProfil") in ("PRAT", "LABO", "ACCU")
            and not donnees.get("codeStructure")):
        erreurs.append("Ce profil doit être rattaché à un service.")
    return erreurs

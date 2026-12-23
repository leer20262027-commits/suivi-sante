# -*- coding: utf-8 -*-
"""
Profil "agent d'accueil".

Périmètre : l'identité administrative du patient, et rien d'autre. Un
agent d'accueil n'à accès ni aux motifs, ni aux diagnostics, ni aux
prescriptions. C'est la traduction applicative du principe de moindre
privilège : chaque profil ne voit que ce dont son métier a besoin.
"""
from flask import (Blueprint, abort, flash, redirect, render_template, request,
                   url_for)

from .. import bd, regles, requetes, securite

bp = Blueprint("accueil", __name__, url_prefix="/accueil")


@bp.route("/patients")
@securite.profils(securite.ACCUEIL, securite.ADMIN)
def liste_patients():
    terme = (request.args.get("q") or "").strip()
    patients = requetes.rechercher_patients(terme)
    return render_template("accueil/patients.html", patients=patients,
                           terme=terme, titre="Patients enregistres")


@bp.route("/patients/nouveau", methods=["GET", "POST"])
@securite.profils(securite.ACCUEIL, securite.ADMIN)
def nouveau_patient():
    erreurs, donnees = [], {}
    if request.method == "POST":
        donnees = _formulaire_patient()
        erreurs = regles.valider_patient(donnees)
        if not erreurs:
            try:
                with bd.transaction():
                    id_patient = requetes.creer_patient(donnees)
            except Exception as erreur:  # noqa: BLE001
                erreurs.append(_message_sql(erreur))
            else:
                flash(f"Patient {id_patient} enregistre.", "succes")
                return redirect(url_for("accueil.fiche_patient",
                                        id_patient=id_patient))

    return render_template("accueil/patient_formulaire.html",
                           donnees=donnees, erreurs=erreurs,
                           departements=requetes.departements(),
                           prochain_id=requetes.prochain_id_patient(),
                           titre="Nouveau patient", mode="creation")


@bp.route("/patients/<id_patient>")
@securite.profils(securite.ACCUEIL, securite.ADMIN)
def fiche_patient(id_patient):
    patient = requetes.fiche_patient(id_patient)
    if patient is None:
        abort(404)
    return render_template(
        "accueil/patient_fiche.html", patient=patient,
        nb_consultations=requetes.nb_consultations_patient(id_patient),
        titre=f"{patient['prenomPatient']} {patient['nomPatient']}")


@bp.route("/patients/<id_patient>/modifier", methods=["GET", "POST"])
@securite.profils(securite.ACCUEIL, securite.ADMIN)
def modifier_patient(id_patient):
    patient = requetes.fiche_patient(id_patient)
    if patient is None:
        abort(404)
    erreurs = []
    donnees = {
        "nom": patient["nomPatient"], "prenom": patient["prenomPatient"],
        "sexe": patient["sexePatient"],
        "dateNaissance": str(patient["dateNaissPatient"])[:10],
        "telephone": patient["telPatient"] or "",
        "adresse": patient["adressePatient"] or "",
        "codeDepartement": patient["codeDepartement"],
    }
    if request.method == "POST":
        donnees = _formulaire_patient()
        erreurs = regles.valider_patient(donnees, verifier_doublon=False)
        if not erreurs:
            try:
                with bd.transaction():
                    requetes.modifier_patient(id_patient, donnees)
            except Exception as erreur:  # noqa: BLE001
                erreurs.append(_message_sql(erreur))
            else:
                flash("Fiche patient mise à jour.", "succes")
                return redirect(url_for("accueil.fiche_patient",
                                        id_patient=id_patient))

    return render_template("accueil/patient_formulaire.html",
                           donnees=donnees, erreurs=erreurs,
                           departements=requetes.departements(),
                           prochain_id=id_patient, patient=patient,
                           titre="Modifier la fiche", mode="modification")


@bp.route("/patients/<id_patient>/supprimer", methods=["POST"])
@securite.profils(securite.ACCUEIL, securite.ADMIN)
def supprimer_patient(id_patient):
    """
    La suppression est tentée, puis refusée par la BASE si le patient a
    des consultations (clé etrangere ON DELETE RESTRICT, RG17). On ne
    double pas le contrôle en Python : on laisse le SGBD trancher et on
    traduit son refus en message lisible. C'est la démonstration la plus
    nette de l'intérêt de l'intégrité référentielle.
    """
    patient = requetes.fiche_patient(id_patient)
    if patient is None:
        abort(404)
    try:
        with bd.transaction():
            requetes.supprimer_patient(id_patient)
    except Exception:  # noqa: BLE001
        nombre = requetes.nb_consultations_patient(id_patient)
        flash(
            f"Suppression impossible : ce patient a {nombre} consultation(s) "
            "enregistrée(s). Un dossier médical ne peut pas être efface.", "erreur")
        return redirect(url_for("accueil.fiche_patient", id_patient=id_patient))
    flash(f"Patient {id_patient} supprime.", "succes")
    return redirect(url_for("accueil.liste_patients"))


# ------------------------------------------------------------ utilitaires
def _formulaire_patient():
    return {
        "nom": (request.form.get("nom") or "").strip(),
        "prenom": (request.form.get("prenom") or "").strip(),
        "sexe": request.form.get("sexe"),
        "dateNaissance": request.form.get("dateNaissance"),
        "telephone": (request.form.get("telephone") or "").strip(),
        "adresse": (request.form.get("adresse") or "").strip(),
        "codeDepartement": request.form.get("codeDepartement"),
    }


def _message_sql(erreur) -> str:
    """Traduit une erreur du SGBD en phrase compréhensible."""
    texte = str(erreur)
    if "ck_patient" in texte or "CHECK" in texte.upper():
        return "Une des valeurs saisies sort des limites autorisées."
    if "foreign key" in texte.lower() or "1452" in texte:
        return "Le département indique n'existe pas."
    if "Duplicate" in texte or "1062" in texte or "UNIQUE" in texte.upper():
        return "Cet enregistrement existe déjà."
    return "L'enregistrement n'à pas pu être effectué. Réessayez, et "\
           "signalez le problème s'il persiste."

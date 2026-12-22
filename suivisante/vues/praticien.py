# -*- coding: utf-8 -*-
"""
Profil "praticien".

C'est le coeur metier : realiser une consultation, poser les
diagnostics, prescrire, demander des examens. Toutes les ecritures
passent par suivisante/regles.py avant d'atteindre la base, et la base
refait les memes controles de son cote.
"""
import datetime as dt

from flask import (Blueprint, abort, flash, redirect, render_template, request,
                   url_for)

from .. import bd, regles, requetes, securite

bp = Blueprint("praticien", __name__, url_prefix="/praticien")

PROFILS_SOIGNANTS = (securite.PRATICIEN, securite.ADMIN)


def _affectation():
    """
    Affectation en cours du praticien connecte. Sans elle, aucune
    consultation ne peut etre enregistree (RG19).
    """
    compte = securite.utilisateur_courant()
    if not compte or not compte.get("matricule"):
        return None
    return requetes.affectation_courante(compte["matricule"])


@bp.route("/")
@securite.profils(*PROFILS_SOIGNANTS)
def tableau_bord():
    compte = securite.utilisateur_courant()
    affectation = _affectation()
    code_structure = (affectation or {}).get("codeStructure") or compte.get(
        "codeStructure")

    consultations = requetes.consultations_recentes(
        code_structure=code_structure, matricule=compte.get("matricule"),
        limite=12)
    aujourdhui = dt.date.today().isoformat()
    du_jour = [c for c in consultations
               if str(c["dateHeureConsult"]).startswith(aujourdhui)]
    return render_template(
        "praticien/tableau_bord.html",
        affectation=affectation,
        consultations=consultations,
        nb_du_jour=len(du_jour),
        indicateurs=requetes.indicateurs(code_structure),
        evolution=requetes.evolution_mensuelle(code_structure=code_structure),
        top_maladies=requetes.top_maladies(6, code_structure=code_structure),
        titre="Ma journee")


@bp.route("/patients")
@securite.profils(*PROFILS_SOIGNANTS)
def liste_patients():
    terme = (request.args.get("q") or "").strip()
    return render_template("praticien/patients.html",
                           patients=requetes.rechercher_patients(terme),
                           terme=terme, titre="Rechercher un patient")


@bp.route("/patients/<id_patient>")
@securite.profils(*PROFILS_SOIGNANTS)
def dossier_patient(id_patient):
    patient = requetes.fiche_patient(id_patient)
    if patient is None:
        abort(404)
    return render_template(
        "praticien/dossier_patient.html", patient=patient,
        consultations=requetes.consultations_du_patient(id_patient),
        affectation=_affectation(),
        titre=f"Dossier de {patient['prenomPatient']} {patient['nomPatient']}")


@bp.route("/consultations")
@securite.profils(*PROFILS_SOIGNANTS)
def mes_consultations():
    compte = securite.utilisateur_courant()
    return render_template(
        "praticien/consultations.html",
        consultations=requetes.consultations_recentes(
            matricule=compte.get("matricule"), limite=60),
        titre="Mes consultations")


@bp.route("/patients/<id_patient>/consulter", methods=["GET", "POST"])
@securite.profils(*PROFILS_SOIGNANTS)
def nouvelle_consultation(id_patient):
    patient = requetes.fiche_patient(id_patient)
    if patient is None:
        abort(404)
    compte = securite.utilisateur_courant()
    affectation = _affectation()
    erreurs, donnees = [], {
        "dateHeure": dt.datetime.now().strftime("%Y-%m-%dT%H:%M"),
        "type": "SUIVI" if requetes.nb_consultations_patient(id_patient)
                else "PREMIERE_VISITE",
    }

    if affectation is None:
        flash("Votre compte n'est rattache a aucune affectation en cours : "
              "l'enregistrement d'une consultation est impossible (RG19). "
              "Contactez l'administrateur.", "erreur")

    if request.method == "POST" and affectation is not None:
        donnees = {
            "dateHeure": request.form.get("dateHeure"),
            "type": request.form.get("type"),
            "motif": (request.form.get("motif") or "").strip(),
            "temperature": request.form.get("temperature"),
            "poids": request.form.get("poids"),
            "taille": request.form.get("taille"),
            "tensionSyst": request.form.get("tensionSyst"),
            "tensionDiast": request.form.get("tensionDiast"),
            "observation": (request.form.get("observation") or "").strip(),
            "cout": request.form.get("cout"),
            "idPatient": id_patient,
            "matricule": compte["matricule"],
            "codeStructure": affectation["codeStructure"],
            "codeService": affectation["codeService"],
        }
        erreurs = regles.valider_consultation(donnees)
        if not erreurs:
            try:
                with bd.transaction():
                    id_consultation = requetes.creer_consultation(donnees)
            except Exception as erreur:  # noqa: BLE001
                erreurs.append(_message_sql(erreur))
            else:
                flash("Consultation enregistree. Ajoutez maintenant le "
                      "diagnostic, les prescriptions et les examens.", "succes")
                return redirect(url_for("praticien.consultation",
                                        id_consultation=id_consultation))

    return render_template("praticien/consultation_formulaire.html",
                           patient=patient, donnees=donnees, erreurs=erreurs,
                           affectation=affectation,
                           types=regles.TYPES_CONSULTATION,
                           titre="Nouvelle consultation")


@bp.route("/consultations/<id_consultation>")
@securite.profils(*PROFILS_SOIGNANTS)
def consultation(id_consultation):
    fiche = requetes.fiche_consultation(id_consultation)
    if fiche is None:
        abort(404)
    return render_template(
        "praticien/consultation.html", c=fiche,
        diagnostics=requetes.diagnostics(id_consultation),
        prescriptions=requetes.prescriptions(id_consultation),
        examens=requetes.examens_de_la_consultation(id_consultation),
        maladies=requetes.maladies(),
        medicaments=requetes.medicaments(),
        types_examen=requetes.types_examen(),
        types_diagnostic=regles.TYPES_DIAGNOSTIC,
        stades=regles.STADES_GRAVITE,
        a_un_principal=requetes.a_deja_un_principal(id_consultation),
        titre=f"Consultation {id_consultation}")


# --------------------------------------------------------- diagnostics
@bp.route("/consultations/<id_consultation>/diagnostic", methods=["POST"])
@securite.profils(*PROFILS_SOIGNANTS)
def ajouter_diagnostic(id_consultation):
    if requetes.fiche_consultation(id_consultation) is None:
        abort(404)
    code_cim = request.form.get("codeCIM")
    type_diagnostic = request.form.get("typeDiagnostic")
    gravite = request.form.get("stadeGravite") or "SIMPLE"
    erreurs = regles.valider_diagnostic(id_consultation, code_cim,
                                        type_diagnostic, gravite)
    if erreurs:
        for message in erreurs:
            flash(message, "erreur")
    else:
        try:
            with bd.transaction():
                requetes.ajouter_diagnostic(id_consultation, code_cim,
                                            type_diagnostic, gravite)
        except Exception as erreur:  # noqa: BLE001
            flash(_message_sql(erreur), "erreur")
        else:
            flash("Diagnostic ajoute.", "succes")
    return redirect(url_for("praticien.consultation",
                            id_consultation=id_consultation) + "#diagnostics")


@bp.route("/consultations/<id_consultation>/diagnostic/<path:code_cim>/supprimer",
          methods=["POST"])
@securite.profils(*PROFILS_SOIGNANTS)
def supprimer_diagnostic(id_consultation, code_cim):
    with bd.transaction():
        requetes.supprimer_diagnostic(id_consultation, code_cim)
    flash("Diagnostic retire.", "info")
    return redirect(url_for("praticien.consultation",
                            id_consultation=id_consultation) + "#diagnostics")


# -------------------------------------------------------- prescriptions
@bp.route("/consultations/<id_consultation>/prescription", methods=["POST"])
@securite.profils(*PROFILS_SOIGNANTS)
def ajouter_prescription(id_consultation):
    if requetes.fiche_consultation(id_consultation) is None:
        abort(404)
    code_medicament = request.form.get("codeMedicament")
    posologie = (request.form.get("posologie") or "").strip()
    duree = request.form.get("dureeTraitement")
    quantite = request.form.get("quantitePrescrite")
    erreurs = regles.valider_prescription(posologie, duree, quantite)
    if not code_medicament:
        erreurs.append("Le medicament est obligatoire.")
    if erreurs:
        for message in erreurs:
            flash(message, "erreur")
    else:
        try:
            with bd.transaction():
                requetes.ajouter_prescription(id_consultation, code_medicament,
                                              posologie, int(duree), int(quantite))
        except Exception as erreur:  # noqa: BLE001
            texte = str(erreur)
            if "Duplicate" in texte or "1062" in texte or "UNIQUE" in texte.upper():
                flash("Ce medicament figure deja dans l'ordonnance de cette "
                      "consultation. Modifiez la ligne existante.", "erreur")
            else:
                flash(_message_sql(erreur), "erreur")
        else:
            flash("Prescription ajoutee.", "succes")
    return redirect(url_for("praticien.consultation",
                            id_consultation=id_consultation) + "#ordonnance")


@bp.route("/consultations/<id_consultation>/prescription/<code_medicament>/supprimer",
          methods=["POST"])
@securite.profils(*PROFILS_SOIGNANTS)
def supprimer_prescription(id_consultation, code_medicament):
    with bd.transaction():
        requetes.supprimer_prescription(id_consultation, code_medicament)
    flash("Ligne de prescription retiree.", "info")
    return redirect(url_for("praticien.consultation",
                            id_consultation=id_consultation) + "#ordonnance")


# --------------------------------------------------------------- examens
@bp.route("/consultations/<id_consultation>/examen", methods=["POST"])
@securite.profils(*PROFILS_SOIGNANTS)
def demander_examen(id_consultation):
    if requetes.fiche_consultation(id_consultation) is None:
        abort(404)
    code_examen = request.form.get("codeExamen")
    if not code_examen:
        flash("Choisissez un examen.", "erreur")
    else:
        try:
            with bd.transaction():
                requetes.demander_examen(id_consultation, code_examen)
        except Exception as erreur:  # noqa: BLE001
            texte = str(erreur)
            if "Duplicate" in texte or "1062" in texte or "UNIQUE" in texte.upper():
                flash("Cet examen a deja ete demande pour cette consultation.",
                      "erreur")
            else:
                flash(_message_sql(erreur), "erreur")
        else:
            flash("Examen demande : il apparait dans la file du laboratoire.",
                  "succes")
    return redirect(url_for("praticien.consultation",
                            id_consultation=id_consultation) + "#examens")


@bp.route("/consultations/<id_consultation>/examen/<code_examen>/annuler",
          methods=["POST"])
@securite.profils(*PROFILS_SOIGNANTS)
def annuler_examen(id_consultation, code_examen):
    with bd.transaction():
        modifiees = requetes.annuler_examen(id_consultation, code_examen)
    flash("Examen annule." if modifiees else
          "Cet examen est deja realise : il ne peut plus etre annule.",
          "info" if modifiees else "erreur")
    return redirect(url_for("praticien.consultation",
                            id_consultation=id_consultation) + "#examens")


# ------------------------------------------------------------ ordonnance
@bp.route("/consultations/<id_consultation>/ordonnance")
@securite.profils(*PROFILS_SOIGNANTS)
def ordonnance(id_consultation):
    fiche = requetes.fiche_consultation(id_consultation)
    if fiche is None:
        abort(404)
    return render_template(
        "praticien/ordonnance.html", c=fiche,
        prescriptions=requetes.prescriptions(id_consultation),
        diagnostics=requetes.diagnostics(id_consultation),
        titre=f"Ordonnance {id_consultation}")


def _message_sql(erreur) -> str:
    texte = str(erreur)
    if "RG19" in texte:
        return ("Le praticien n'est pas affecte a ce service a la date de "
                "cette consultation.")
    if "ck_consultation" in texte or "CHECK" in texte.upper():
        return "Une des constantes vitales sort des limites autorisees."
    if "uq_consultation_patient_date" in texte or "1062" in texte:
        return ("Une consultation existe deja pour ce patient a cette date et "
                "cette heure.")
    if "foreign key" in texte.lower() or "1452" in texte:
        return "Une des valeurs choisies n'existe plus. Rechargez la page."
    return ("L'enregistrement n'a pas pu etre effectue. Reessayez, et "
            "signalez le probleme s'il persiste.")

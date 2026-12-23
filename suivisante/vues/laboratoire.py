# -*- coding: utf-8 -*-
"""
Profil "technicien de laboratoire".

Périmètre : les examens demandes dans SA structure, et eux seuls. Le
filtre n'est pas seulement visuel, il est dans la clause WHERE des
requêtes (requêtes.file_attente_laboratoire).
"""
from flask import (Blueprint, abort, flash, redirect, render_template, request,
                   url_for)

from .. import bd, regles, requetes, securite

bp = Blueprint("laboratoire", __name__, url_prefix="/laboratoire")

PROFILS_LABO = (securite.LABORATOIRE, securite.ADMIN)


def _structure():
    compte = securite.utilisateur_courant()
    code = compte.get("codeStructure")
    if code is None and compte["codeProfil"] == securite.ADMIN:
        code = request.args.get("structure") or "STR003"
    return code


@bp.route("/")
@securite.profils(*PROFILS_LABO)
def file_attente():
    code_structure = _structure()
    if not code_structure:
        abort(403)
    return render_template(
        "laboratoire/file_attente.html",
        examens=requetes.file_attente_laboratoire(code_structure),
        structure=requetes.structure(code_structure),
        titre="Examens à réaliser")


@bp.route("/historique")
@securite.profils(*PROFILS_LABO)
def historique():
    code_structure = _structure()
    return render_template(
        "laboratoire/historique.html",
        examens=requetes.examens_realises(code_structure, limite=60),
        structure=requetes.structure(code_structure),
        titre="Résultats saisis")


@bp.route("/saisir/<id_consultation>/<code_examen>", methods=["GET", "POST"])
@securite.profils(*PROFILS_LABO)
def saisir(id_consultation, code_examen):
    examen = requetes.examen(id_consultation, code_examen)
    if examen is None:
        abort(404)

    compte = securite.utilisateur_courant()
    code_structure = _structure()
    if examen["codeStructure"] != code_structure:
        abort(403)

    erreurs = []
    if request.method == "POST":
        valeur = (request.form.get("valeurResultat") or "").strip()
        interpretation = request.form.get("interpretation")
        erreurs = regles.valider_resultat_examen(
            valeur or None, interpretation, examen["uniteMesure"])
        if examen["statutExamen"] != "EN_ATTENTE":
            erreurs.append("Ce résultat a déjà été saisi.")
        if not erreurs:
            try:
                with bd.transaction():
                    requetes.saisir_resultat(
                        id_consultation, code_examen,
                        float(valeur.replace(",", ".")) if valeur else None,
                        interpretation, compte.get("matricule"))
            except Exception as erreur:  # noqa: BLE001
                texte = str(erreur)
                if "RG15" in texte:
                    erreurs.append(
                        "Seul un technicien de laboratoire affecte à cette "
                        "structure peut enregistrer ce résultat.")
                else:
                    erreurs.append("Le résultat n'à pas pu être enregistré. Réessayez.")
            else:
                flash("Résultat enregistre. Le praticien le voit "
                      "immédiatement dans la consultation.", "succes")
                return redirect(url_for("laboratoire.file_attente"))

    return render_template("laboratoire/saisie.html", examen=examen,
                           erreurs=erreurs,
                           interpretations=regles.INTERPRETATIONS,
                           titre="Saisir un résultat")

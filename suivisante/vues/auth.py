# -*- coding: utf-8 -*-
"""Connexion, déconnexion et changement de mot de passe."""
from flask import (Blueprint, flash, redirect, render_template, request,
                   session, url_for)

from .. import bd, securite

bp = Blueprint("auth", __name__)


@bp.route("/", methods=["GET"])
def racine():
    compte = securite.utilisateur_courant()
    if compte is None:
        return redirect(url_for("auth.connexion"))
    return redirect(url_for(securite.ACCUEIL_PAR_PROFIL[compte["codeProfil"]]))


@bp.route("/connexion", methods=["GET", "POST"])
def connexion():
    if securite.utilisateur_courant() is not None:
        return redirect(url_for("auth.racine"))

    erreur = None
    if request.method == "POST":
        login = (request.form.get("login") or "").strip()
        mot_de_passe = request.form.get("motDePasse") or ""
        if not login or not mot_de_passe:
            erreur = "Renseignez votre identifiant et votre mot de passe."
        else:
            compte = securite.verifier_identifiants(login, mot_de_passe)
            if compte is None:
                erreur = ("Identifiant ou mot de passe incorrect, "
                          "ou compte désactive.")
            else:
                securite.ouvrir_session(compte)
                suite = request.args.get("suite")
                if suite and suite.startswith("/") and not suite.startswith("//"):
                    return redirect(suite)
                return redirect(
                    url_for(securite.ACCUEIL_PAR_PROFIL[compte["codeProfil"]]))

    return render_template("connexion.html", erreur=erreur,
                           profils=securite.LIBELLES), (401 if erreur else 200)


@bp.route("/deconnexion", methods=["POST"])
def deconnexion():
    securite.fermer_session()
    flash("Vous êtes déconnecte.", "info")
    return redirect(url_for("auth.connexion"))


@bp.route("/mon-compte", methods=["GET", "POST"])
@securite.connecte
def mon_compte():
    compte = securite.utilisateur_courant()
    erreurs = []
    if request.method == "POST":
        actuel = request.form.get("motDePasseActuel") or ""
        nouveau = request.form.get("nouveauMotDePasse") or ""
        confirmation = request.form.get("confirmation") or ""
        if securite.verifier_identifiants(compte["login"], actuel) is None:
            erreurs.append("Le mot de passe actuel est incorrect.")
        if len(nouveau) < 8:
            erreurs.append("Le nouveau mot de passe doit comporter au moins "
                           "8 caractères.")
        elif nouveau.isalpha() or nouveau.isdigit():
            erreurs.append("Le nouveau mot de passe doit mélanger lettres "
                           "et chiffres.")
        if nouveau != confirmation:
            erreurs.append("La confirmation ne correspond pas.")
        if not erreurs:
            securite.changer_mot_de_passe(compte["idUtilisateur"], nouveau)
            bd.connexion().commit()
            flash("Votre mot de passe a été modifié.", "succes")
            return redirect(url_for("auth.mon_compte"))

    derniere = bd.une_valeur(
        "SELECT derniereConnex AS d FROM UTILISATEUR WHERE idUtilisateur = %s",
        (compte["idUtilisateur"],))
    return render_template("mon_compte.html", erreurs=erreurs,
                           derniere_connexion=derniere,
                           profil_libelle=session.get("libelleProfil"))

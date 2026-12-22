# -*- coding: utf-8 -*-
"""
Profil "administrateur".

Gere l'offre de soins, le personnel, les referentiels et les comptes.
Contient aussi l'ecran "Qualite des donnees", qui rejoue en direct les
controles d'integrite de la section G de sql/05_requetes.sql : a la
soutenance, c'est la preuve que les regles de gestion tiennent sur les
donnees reelles, et pas seulement sur le papier.
"""
from flask import (Blueprint, abort, flash, redirect, render_template, request,
                   url_for)
from werkzeug.security import generate_password_hash

from .. import bd, regles, requetes, securite

bp = Blueprint("administration", __name__, url_prefix="/administration")


@bp.route("/")
@securite.profils(securite.ADMIN)
def tableau_bord():
    return render_template(
        "administration/tableau_bord.html",
        indicateurs=requetes.indicateurs(),
        volumetrie=requetes.volumetrie(),
        controles=requetes.controles_qualite(),
        evolution=requetes.evolution_mensuelle(),
        structures=requetes.activite_par_structure(),
        titre="Administration")


# ------------------------------------------------------------ structures
@bp.route("/structures")
@securite.profils(securite.ADMIN)
def liste_structures():
    return render_template("administration/structures.html",
                           structures=requetes.structures(),
                           titre="Structures sanitaires")


@bp.route("/structures/<code_structure>")
@securite.profils(securite.ADMIN)
def fiche_structure(code_structure):
    fiche = requetes.structure(code_structure)
    if fiche is None:
        abort(404)
    services = requetes.services(code_structure)
    equipes = {s["codeService"]: requetes.equipe_du_service(code_structure,
                                                            s["codeService"])
               for s in services}
    return render_template("administration/structure_fiche.html",
                           structure=fiche, services=services, equipes=equipes,
                           titre=fiche["nomStructure"])


# ------------------------------------------------------------- praticiens
@bp.route("/praticiens")
@securite.profils(securite.ADMIN)
def liste_praticiens():
    return render_template(
        "administration/praticiens.html",
        praticiens=requetes.praticiens(),
        sans_affectation=requetes.praticiens_sans_affectation(),
        titre="Personnel soignant")


@bp.route("/praticiens/<matricule>")
@securite.profils(securite.ADMIN)
def fiche_praticien(matricule):
    fiche = requetes.fiche_praticien(matricule)
    if fiche is None:
        abort(404)
    return render_template(
        "administration/praticien_fiche.html",
        praticien=fiche,
        specialites=requetes.specialites_du_praticien(matricule),
        affectations=requetes.affectations_du_praticien(matricule),
        structures=requetes.structures(),
        titre=f"{fiche['prenomPraticien']} {fiche['nomPraticien']}")


@bp.route("/praticiens/<matricule>/muter", methods=["POST"])
@securite.profils(securite.ADMIN)
def muter_praticien(matricule):
    """
    Mutation = cloture de l'affectation en cours + ouverture de la
    nouvelle, dans une seule transaction (R39). Si le second ordre
    echoue, le premier est annule : le praticien ne se retrouve jamais
    sans affectation.
    """
    if requetes.fiche_praticien(matricule) is None:
        abort(404)
    code_structure = request.form.get("codeStructure")
    code_service = request.form.get("codeService")
    date_debut = request.form.get("dateDebut")

    erreurs = regles.valider_affectation(matricule, code_structure,
                                         code_service, date_debut)
    # Le chevauchement avec l'affectation en cours est normal ici :
    # elle sera cloturee la veille dans la meme transaction.
    courante = requetes.affectation_courante(matricule)
    erreurs = [e for e in erreurs if not (courante and e.startswith("RG07"))]

    if erreurs:
        for message in erreurs:
            flash(message, "erreur")
    else:
        try:
            requetes.muter_praticien(matricule, code_structure, code_service,
                                     date_debut)
        except Exception as erreur:  # noqa: BLE001
            flash(f"Mutation annulee, rien n'a ete ecrit : {erreur}", "erreur")
        else:
            flash("Mutation enregistree : l'ancienne affectation est cloturee "
                  "et la nouvelle ouverte.", "succes")
    return redirect(url_for("administration.fiche_praticien",
                            matricule=matricule))


@bp.route("/services/<code_structure>")
@securite.profils(securite.ADMIN, securite.PRATICIEN)
def services_json(code_structure):
    """Liste des services d'une structure, pour les listes liees."""
    return {"services": requetes.services(code_structure)}


# ----------------------------------------------------------- referentiels
@bp.route("/referentiels")
@securite.profils(securite.ADMIN)
def referentiels():
    return render_template("administration/referentiels.html",
                           regions=requetes.regions(),
                           departements=requetes.departements(),
                           maladies=requetes.maladies(),
                           medicaments=requetes.medicaments(),
                           examens=requetes.types_examen(),
                           specialites=requetes.specialites(),
                           titre="Referentiels")


# ------------------------------------------------------------ utilisateurs
@bp.route("/utilisateurs")
@securite.profils(securite.ADMIN)
def liste_utilisateurs():
    return render_template("administration/utilisateurs.html",
                           utilisateurs=requetes.utilisateurs(),
                           profils=requetes.profils_disponibles(),
                           titre="Comptes utilisateurs")


@bp.route("/utilisateurs/nouveau", methods=["GET", "POST"])
@securite.profils(securite.ADMIN)
def nouvel_utilisateur():
    profils = requetes.profils_disponibles()
    codes = [p["codeProfil"] for p in profils]
    erreurs, donnees = [], {}
    if request.method == "POST":
        donnees = {
            "login": (request.form.get("login") or "").strip(),
            "nomComplet": (request.form.get("nomComplet") or "").strip(),
            "codeProfil": request.form.get("codeProfil"),
            "codeStructure": request.form.get("codeStructure") or None,
            "codeService": request.form.get("codeService") or None,
            "matricule": request.form.get("matricule") or None,
            "motDePasse": request.form.get("motDePasse") or "",
        }
        erreurs = regles.valider_utilisateur(donnees, codes)
        if not erreurs:
            try:
                with bd.transaction():
                    requetes.creer_utilisateur(
                        donnees,
                        generate_password_hash(donnees["motDePasse"],
                                               method="pbkdf2:sha256:260000"))
            except Exception as erreur:  # noqa: BLE001
                texte = str(erreur)
                if "Duplicate" in texte or "1062" in texte or "UNIQUE" in texte.upper():
                    erreurs.append("Ce login est deja utilise.")
                else:
                    erreurs.append(f"La base a refuse la creation : {texte}")
            else:
                flash(f"Compte {donnees['login']} cree.", "succes")
                return redirect(url_for("administration.liste_utilisateurs"))

    return render_template("administration/utilisateur_formulaire.html",
                           donnees=donnees, erreurs=erreurs, profils=profils,
                           structures=requetes.structures(),
                           praticiens=requetes.praticiens(),
                           titre="Nouveau compte")


@bp.route("/utilisateurs/<int:id_utilisateur>/basculer", methods=["POST"])
@securite.profils(securite.ADMIN)
def basculer_utilisateur(id_utilisateur):
    compte = securite.utilisateur_courant()
    if compte["idUtilisateur"] == id_utilisateur:
        flash("Vous ne pouvez pas desactiver votre propre compte.", "erreur")
    else:
        with bd.transaction():
            requetes.basculer_activation(id_utilisateur)
        flash("Statut du compte modifie.", "succes")
    return redirect(url_for("administration.liste_utilisateurs"))


# ---------------------------------------------------------------- qualite
@bp.route("/qualite")
@securite.profils(securite.ADMIN)
def qualite():
    controles = requetes.controles_qualite()
    return render_template("administration/qualite.html",
                           controles=controles,
                           volumetrie=requetes.volumetrie(),
                           anomalies_totales=sum(c["anomalies"] for c in controles),
                           titre="Qualite des donnees")

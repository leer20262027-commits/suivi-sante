# -*- coding: utf-8 -*-
"""
Authentification, jeton anti-CSRF et contrôle d'accès par profil.

Le contrôle d'accès repose sur deux idées :
  1. un décorateur @profils(...) place devant chaque route : une route
     non décorée n'existe pas, il n'y à donc pas d'oubli silencieux ;
  2. un périmètre de données. Un agent d'accueil, un praticien et un
     laborantin ne voient que LEUR structure. Le périmètre n'est pas
     seulement masque à l'écran : il est injecte dans la clause WHERE
     de chaque requête.
"""
import functools
import hmac
import secrets

from flask import (abort, current_app, flash, g, redirect, request, session,
                   url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from . import bd

# Profils applicatifs (table PROFIL)
ADMIN = "ADMI"
ACCUEIL = "ACCU"
PRATICIEN = "PRAT"
LABORATOIRE = "LABO"
RESPONSABLE = "RESP"

LIBELLES = {
    ADMIN: "Administrateur",
    ACCUEIL: "Agent d'accueil",
    PRATICIEN: "Praticien",
    LABORATOIRE: "Laboratoire",
    RESPONSABLE: "Responsable sanitaire",
}

# Page d'atterrissage apres connexion, par profil
ACCUEIL_PAR_PROFIL = {
    ADMIN: "administration.tableau_bord",
    ACCUEIL: "accueil.liste_patients",
    PRATICIEN: "praticien.tableau_bord",
    LABORATOIRE: "laboratoire.file_attente",
    RESPONSABLE: "statistiques.tableau_bord",
}


# --------------------------------------------------------------- compte
def verifier_identifiants(login: str, mot_de_passe: str):
    """
    Renvoie le compte si le couple est valide, sinon None.

    Le mot de passe n'est jamais comparé en clair : la base ne contient
    qu'une empreinte PBKDF2-SHA256.
    """
    compte = bd.une_ligne(
        """SELECT u.idUtilisateur, u.login, u.motDePasseHash, u.nomComplet,
                  u.codeProfil, u.codeStructure, u.codeService, u.matricule,
                  u.actif, p.libelleProfil
             FROM UTILISATEUR u
                  JOIN PROFIL p ON p.codeProfil = u.codeProfil
            WHERE u.login = %s""",
        (login,))
    if compte is None:
        # On calcule quand meme une empreinte : le temps de reponse ne
        # doit pas reveler si le login existe.
        generate_password_hash("mot_de_passe_factice")
        return None
    if not compte["actif"]:
        return None
    if not check_password_hash(compte["motDePasseHash"], mot_de_passe):
        return None
    return compte


def ouvrir_session(compte):
    session.clear()
    session["idUtilisateur"] = compte["idUtilisateur"]
    session["login"] = compte["login"]
    session["nomComplet"] = compte["nomComplet"]
    session["codeProfil"] = compte["codeProfil"]
    session["libelleProfil"] = compte["libelleProfil"]
    session["codeStructure"] = compte["codeStructure"]
    session["codeService"] = compte["codeService"]
    session["matricule"] = compte["matricule"]
    session["jeton_csrf"] = secrets.token_urlsafe(32)
    session.permanent = True
    try:
        bd.executer(
            f"UPDATE UTILISATEUR SET derniereConnex = {bd.maintenant_sql()} "
            "WHERE idUtilisateur = %s", (compte["idUtilisateur"],))
        bd.connexion().commit()
    except Exception:  # noqa: BLE001, S110
        pass


def fermer_session():
    session.clear()


def utilisateur_courant():
    if "idUtilisateur" not in session:
        return None
    return {
        "idUtilisateur": session["idUtilisateur"],
        "login": session["login"],
        "nomComplet": session["nomComplet"],
        "codeProfil": session["codeProfil"],
        "libelleProfil": session["libelleProfil"],
        "codeStructure": session.get("codeStructure"),
        "codeService": session.get("codeService"),
        "matricule": session.get("matricule"),
    }


def changer_mot_de_passe(id_utilisateur: int, nouveau: str):
    bd.executer("UPDATE UTILISATEUR SET motDePasseHash = %s WHERE idUtilisateur = %s",
                (generate_password_hash(nouveau, method="pbkdf2:sha256:260000"),
                 id_utilisateur))


# ----------------------------------------------------------- decorateurs
def profils(*codes_autorises):
    """
    Restreint une route a une liste de profils.

        @profils(sécurité.PRATICIEN, sécurité.ADMIN)
        def consulter(): ...
    """
    def decorateur(fonction):
        @functools.wraps(fonction)
        def enveloppe(*args, **kwargs):
            compte = utilisateur_courant()
            if compte is None:
                flash("Votre session a expire, reconnectez-vous.", "info")
                return redirect(url_for("auth.connexion", suite=request.path))
            if codes_autorises and compte["codeProfil"] not in codes_autorises:
                abort(403)
            g.compte = compte
            return fonction(*args, **kwargs)
        return enveloppe
    return decorateur


def connecte(fonction):
    """Route accessible à tout compte connecte, quel que soit son profil."""
    return profils()(fonction)


# ------------------------------------------------------------- perimetre
def structure_du_compte():
    """
    Structure à laquelle le compte est rattaché, ou None pour les profils
    nationaux (administrateur, responsable).
    """
    compte = utilisateur_courant() or {}
    if compte.get("codeProfil") in (ADMIN, RESPONSABLE):
        return None
    return compte.get("codeStructure")


def filtre_structure(alias: str = "c"):
    """
    Rend (fragment_sql, paramètrès) à ajouter à une clause WHERE pour
    limiter le résultat au périmètre du compte.
    """
    code = structure_du_compte()
    if code is None:
        return "", []
    return f" AND {alias}.codeStructure = %s ", [code]


# ------------------------------------------------------------------ CSRF
def jeton_csrf() -> str:
    if "jeton_csrf" not in session:
        session["jeton_csrf"] = secrets.token_urlsafe(32)
    return session["jeton_csrf"]


def verifier_csrf():
    """Appelé avant chaque POST. Un jeton absent ou faux = 400."""
    if request.method not in ("POST", "PUT", "PATCH", "DELETE"):
        return
    if request.endpoint in current_app.config.get("ENDPOINTS_SANS_CSRF", ()):
        return
    envoye = request.form.get("jeton_csrf", "")
    attendu = session.get("jeton_csrf", "")
    if not attendu or not hmac.compare_digest(envoye, attendu):
        abort(400, "Jeton de sécurité invalide : rechargez la page (F5).")

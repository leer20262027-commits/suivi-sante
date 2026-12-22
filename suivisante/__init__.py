# -*- coding: utf-8 -*-
"""
Fabrique de l'application SuiviSante.

Organisation du paquet :
    bd.py         acces a la base, requetes preparees, transactions
    securite.py   authentification, CSRF, controle d'acces par profil
    requetes.py   toutes les requetes SQL de l'application
    regles.py     regles de gestion verifiees avant ecriture
    vues/         un blueprint par profil utilisateur
"""
import datetime as dt

from flask import (Flask, g, jsonify, render_template, request, session,
                   url_for)

from config import Configuration  # noqa: F401

from . import bd, securite


def creer_application(config=None):
    application = Flask(__name__,
                        template_folder="../templates",
                        static_folder="../static")
    application.config.from_object(Configuration)
    if config:
        application.config.update(config)

    # --- cycle de vie de la connexion
    application.teardown_appcontext(bd.fermer_connexion)

    @application.before_request
    def _avant_requete():
        securite.verifier_csrf()
        g.compte = securite.utilisateur_courant()

    # --- blueprints
    from .vues import (accueil, administration, auth, laboratoire, praticien,
                       statistiques)
    application.register_blueprint(auth.bp)
    application.register_blueprint(accueil.bp)
    application.register_blueprint(praticien.bp)
    application.register_blueprint(laboratoire.bp)
    application.register_blueprint(statistiques.bp)
    application.register_blueprint(administration.bp)

    # --- outils disponibles dans tous les gabarits
    @application.context_processor
    def _contexte():
        return {
            "compte": securite.utilisateur_courant(),
            "jeton_csrf": securite.jeton_csrf,
            "PROFILS": securite,
            "nom_application": application.config["NOM_APPLICATION"],
            "version": application.config["VERSION"],
            "sous_titre": application.config["SOUS_TITRE"],
            "etablissement": application.config["ETABLISSEMENT"],
            "annee": dt.date.today().year,
            "menu": _menu_du_profil(),
        }

    application.jinja_env.filters["date_fr"] = _filtre_date
    application.jinja_env.filters["heure_fr"] = _filtre_heure
    application.jinja_env.filters["montant"] = _filtre_montant
    application.jinja_env.filters["lisible"] = _filtre_lisible

    # --- routes techniques
    @application.route("/sante")
    def sante():
        """Point de controle appele par Render (Health Check Path)."""
        if application.config.get("DB_ENGINE", "mysql").lower() == "sqlite":
            manquantes = []
        else:
            manquantes = [nom for nom in ("DB_NAME", "DB_USER", "DB_PASSWORD")
                          if not application.config.get(nom)]
        if manquantes:
            return jsonify({"statut": "configuration_incomplete",
                            "variables_manquantes": manquantes}), 503
        etat = bd.etat_base()
        if not etat["accessible"]:
            return jsonify({"statut": "base_indisponible"}), 503
        return jsonify({"statut": "ok",
                        "version": application.config["VERSION"], **etat})

    # --- pages d'erreur
    @application.errorhandler(400)
    def _erreur_400(erreur):
        return render_template("erreur.html", code=400,
                              titre="Demande invalide",
                              message=getattr(erreur, "description",
                                              "La demande n'a pas pu etre traitee.")), 400

    @application.errorhandler(403)
    def _erreur_403(_erreur):
        return render_template(
            "erreur.html", code=403, titre="Acces refuse",
            message="Votre profil ne donne pas acces a cette page. "
                    "Si vous pensez qu'il s'agit d'une erreur, "
                    "contactez l'administrateur de la base."), 403

    @application.errorhandler(404)
    def _erreur_404(_erreur):
        return render_template(
            "erreur.html", code=404, titre="Page introuvable",
            message="Cette adresse ne correspond a aucune page de l'application."), 404

    @application.errorhandler(bd.ErreurBase)
    def _erreur_base(erreur):
        return render_template(
            "erreur.html", code=503, titre="Base de donnees indisponible",
            message="L'application n'arrive pas a joindre la base de donnees. "
                    "Verifiez les variables DB_HOST, DB_NAME, DB_USER et "
                    "DB_PASSWORD, et que la base n'a pas expire.",
            detail=str(erreur)), 503

    @application.errorhandler(500)
    def _erreur_500(_erreur):
        return render_template(
            "erreur.html", code=500, titre="Erreur interne",
            message="Une erreur inattendue s'est produite. "
                    "Elle a ete enregistree dans les journaux."), 500

    return application


# ------------------------------------------------------------------ menu
def _menu_du_profil():
    """Entrees de navigation, selon le profil connecte."""
    compte = securite.utilisateur_courant()
    if compte is None:
        return []
    profil = compte["codeProfil"]
    entrees = []
    if profil == securite.ADMIN:
        entrees = [
            ("administration.tableau_bord", "Tableau de bord", "grille"),
            ("administration.liste_structures", "Structures", "hopital"),
            ("administration.liste_praticiens", "Praticiens", "equipe"),
            ("administration.referentiels", "Referentiels", "livre"),
            ("administration.liste_utilisateurs", "Utilisateurs", "cle"),
            ("administration.qualite", "Qualite des donnees", "bouclier"),
            ("statistiques.tableau_bord", "Statistiques", "graphique"),
        ]
    elif profil == securite.ACCUEIL:
        entrees = [
            ("accueil.liste_patients", "Patients", "personnes"),
            ("accueil.nouveau_patient", "Nouveau patient", "plus"),
        ]
    elif profil == securite.PRATICIEN:
        entrees = [
            ("praticien.tableau_bord", "Ma journee", "grille"),
            ("praticien.liste_patients", "Patients", "personnes"),
            ("praticien.mes_consultations", "Mes consultations", "dossier"),
        ]
    elif profil == securite.LABORATOIRE:
        entrees = [
            ("laboratoire.file_attente", "File d'attente", "fiole"),
            ("laboratoire.historique", "Resultats saisis", "dossier"),
        ]
    elif profil == securite.RESPONSABLE:
        entrees = [
            ("statistiques.tableau_bord", "Tableau de bord", "graphique"),
            ("statistiques.morbidite", "Morbidite", "virus"),
            ("statistiques.activite", "Activite des structures", "hopital"),
        ]
    return [{"url": url_for(point), "libelle": libelle, "icone": icone,
             "actif": request.endpoint == point}
            for point, libelle, icone in entrees]


# --------------------------------------------------------------- filtres
MOIS_FR = ["", "janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet",
           "aout", "septembre", "octobre", "novembre", "decembre"]


def _vers_datetime(valeur):
    if valeur is None or valeur == "":
        return None
    if isinstance(valeur, dt.datetime):
        return valeur
    if isinstance(valeur, dt.date):
        return dt.datetime.combine(valeur, dt.time())
    texte = str(valeur).strip().replace("T", " ")
    for format_essai in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return dt.datetime.strptime(texte, format_essai)
        except ValueError:
            continue
    return None


def _filtre_date(valeur, court=False):
    moment = _vers_datetime(valeur)
    if moment is None:
        return "-"
    if court:
        return moment.strftime("%d/%m/%Y")
    return f"{moment.day} {MOIS_FR[moment.month]} {moment.year}"


def _filtre_heure(valeur):
    moment = _vers_datetime(valeur)
    if moment is None:
        return "-"
    return moment.strftime("%d/%m/%Y a %Hh%M")


def _filtre_montant(valeur):
    if valeur in (None, ""):
        return "-"
    try:
        nombre = float(valeur)
    except (TypeError, ValueError):
        return str(valeur)
    return f"{nombre:,.0f}".replace(",", " ") + " FCFA"


def _filtre_lisible(valeur):
    """PREMIERE_VISITE -> Premiere visite, TECHNICIEN_LABO -> Technicien labo."""
    if valeur in (None, ""):
        return "-"
    texte = str(valeur).replace("_", " ").lower()
    return texte[:1].upper() + texte[1:]

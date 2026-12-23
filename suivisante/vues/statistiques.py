# -*- coding: utf-8 -*-
"""
Profil "responsable sanitaire".

Ce profil ne voit QUE des agrégats. Aucune requête de ce module ne
renvoie un nom de patient : les écrans s'appuient sur les vues agrégées
(V_MORBIDITE_MENSUELLE, V_ACTIVITE_STRUCTURE), ce qui illustre l'usage
des vues comme instrument de confidentialité. La même politique est
déclarée au niveau du SGBD dans sql/06_droits.sql, pour le compte
ss_statisticien.
"""
import csv
import datetime as dt
import io

from flask import (Blueprint, Response, render_template, request)

from .. import requetes, securite

bp = Blueprint("statistiques", __name__, url_prefix="/statistiques")

PROFILS_STATS = (securite.RESPONSABLE, securite.ADMIN)


def _periode():
    """Période demandée, par défaut l'année en cours."""
    aujourdhui = dt.date.today()
    debut = request.args.get("debut") or aujourdhui.replace(month=1, day=1).isoformat()
    fin = request.args.get("fin") or aujourdhui.isoformat()
    return debut, fin


@bp.route("/")
@securite.profils(*PROFILS_STATS)
def tableau_bord():
    debut, fin = _periode()
    evolution = requetes.evolution_mensuelle(debut, fin)
    maladies = requetes.top_maladies(8, debut, fin)
    positivite = requetes.taux_positivite_tdr(debut, fin)
    ages = requetes.repartition_age_sexe(debut, fin)

    return render_template(
        "statistiques/tableau_bord.html",
        indicateurs=requetes.indicateurs(),
        evolution=evolution,
        maladies=maladies,
        positivite=positivite,
        ages=ages,
        medicaments=requetes.top_medicaments(8, debut, fin),
        alertes=requetes.alertes_declaration_obligatoire(30),
        debut=debut, fin=fin,
        titre="Tableau de bord sanitaire")


@bp.route("/morbidite")
@securite.profils(*PROFILS_STATS)
def morbidite():
    debut, fin = _periode()
    lignes = requetes.morbidite_par_region(debut, fin)

    # Premiere cause par region (equivalent de la requete R23)
    premieres, vues = [], set()
    for ligne in lignes:
        if ligne["nomRegion"] not in vues:
            premieres.append(ligne)
            vues.add(ligne["nomRegion"])

    return render_template("statistiques/morbidite.html",
                           lignes=lignes, premieres=premieres,
                           maladies=requetes.top_maladies(15, debut, fin),
                           positivite=requetes.taux_positivite_tdr(debut, fin),
                           debut=debut, fin=fin,
                           titre="Morbidité par région")


@bp.route("/activite")
@securite.profils(*PROFILS_STATS)
def activite():
    debut, fin = _periode()
    return render_template("statistiques/activite.html",
                           structures=requetes.activite_par_structure(debut, fin),
                           recours=requetes.recours_hors_departement(debut, fin),
                           debut=debut, fin=fin,
                           titre="Activité des structures")


@bp.route("/export.csv")
@securite.profils(*PROFILS_STATS)
def export_csv():
    """
    Export du tableau de morbidité au format CSV : c'est la sortie que
    le statisticien attend, directement ouvrable dans un tableur.
    """
    debut, fin = _periode()
    tampon = io.StringIO()
    ecrivain = csv.writer(tampon, delimiter=";")
    ecrivain.writerow(["region", "maladie", "nb_cas", "periode_debut",
                       "periode_fin"])
    for ligne in requetes.morbidite_par_region(debut, fin):
        ecrivain.writerow([ligne["nomRegion"], ligne["libelleMaladie"],
                           ligne["nbCas"], debut, fin])
    nom = f"morbidité_{debut}_{fin}.csv"
    return Response(
        "\ufeff" + tampon.getvalue(),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{nom}"'})

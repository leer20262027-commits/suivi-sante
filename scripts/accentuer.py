#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Retablit les accents dans les textes francais des livrables.

Le contenu redactionnel a ete saisi sans accents. Ce script les remet,
mot par mot, en ne touchant qu'aux chaines de caracteres du code Python
et jamais aux identifiants : noms de tables et de colonnes, classes CSS,
balises HTML, champs de formatage.

    python3 scripts/accentuer.py --verifier   liste ce qui serait change
    python3 scripts/accentuer.py              applique les corrections
"""
import ast
import io
import re
import sys
import token
import tokenize
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent

def fichiers_a_traiter():
    """Tous les fichiers porteurs de texte francais destine a etre lu."""
    liste = []
    liste += sorted(RACINE.glob("scripts/*.py"))
    liste += sorted(RACINE.glob("tests/*.py"))
    liste += sorted(RACINE.glob("suivisante/*.py"))
    liste += sorted(RACINE.glob("suivisante/vues/*.py"))
    liste += sorted(RACINE.glob("templates/*.html"))
    liste += sorted(RACINE.glob("templates/*/*.html"))
    liste += sorted(RACINE.glob("static/js/*.js"))
    liste += sorted(RACINE.glob("static/css/*.css"))
    liste += [RACINE / "app.py", RACINE / "config.py"]
    # Ces scripts portent du code JavaScript ou SQL dans des chaines de
    # caracteres : y toucher renommerait des variables. Leur texte n'est
    # affiche que dans un terminal, il ne figure dans aucun livrable.
    outils = {"accentuer.py", "auditer.py", "verifier_interactions.py",
              "inspecter.py", "captures.py", "verifier_mysql.py",
              "mesurer_temps.py", "demo_sqlite.py", "verifier_requetes.py",
              "analyser_schema.py"}
    return [f for f in liste if f.exists() and f.name not in outils]

# --- mots a accentuer --------------------------------------------------
# Etabli en confrontant chaque mot du texte au dictionnaire francais de
# hunspell : ne sont retenues que les propositions qui different du mot
# d'origine par les seuls accents. Les formes ambigues (participe passe
# ou present) ont ete tranchees une a une d'apres leur contexte reel.
ACCENTS = {}


def _charger_table():
    """Construit la table des corrections, forme minuscule et capitale."""
    base = {
        # noms communs et termes du projet
        "acces": "accès", "accessibilite": "accessibilité",
        "activite": "activité", "affectee": "affectée",
        "affectes": "affectés", "agregat": "agrégat", "agregats": "agrégats",
        "agrege": "agrégé", "agregee": "agrégée", "agregees": "agrégées",
        "agreges": "agrégés", "ainsi": "ainsi", "annee": "année",
        "annees": "années", "anomalie": "anomalie", "apres": "après",
        "arrete": "arrêté", "arrive": "arrive", "aucune": "aucune",
        "calculee": "calculée", "calculees": "calculées",
        "cardinalite": "cardinalité", "cardinalites": "cardinalités",
        "categorie": "catégorie", "categories": "catégories",
        "chainage": "chaînage", "chaine": "chaîne", "chaines": "chaînes",
        "cle": "clé", "cles": "clés", "cloture": "clôture",
        "coherence": "cohérence", "coherent": "cohérent",
        "coherente": "cohérente", "commentee": "commentée",
        "commentees": "commentées", "completee": "complétée",
        "complete": "complète", "completes": "complètes",
        "concatenation": "concaténation", "concu": "conçu",
        "concue": "conçue", "concues": "conçues", "concus": "conçus",
        "conformement": "conformément", "considere": "considère",
        "consideree": "considérée", "controle": "contrôle",
        "controlee": "contrôlée", "controles": "contrôles",
        "cooperation": "coopération", "cout": "coût", "couts": "coûts",
        "creation": "création", "cree": "crée", "creee": "créée",
        "creees": "créées", "crees": "créés", "creer": "créer",
        "critere": "critère", "criteres": "critères",
        "decembre": "décembre", "decision": "décision",
        "decisions": "décisions", "declaration": "déclaration",
        "declarations": "déclarations", "declares": "déclarés",
        "declencheur": "déclencheur", "declencheurs": "déclencheurs",
        "decoule": "découle", "decoulent": "découlent",
        "decoupage": "découpage", "decoupe": "découpé",
        "defaut": "défaut", "defile": "défile", "defini": "défini",
        "definie": "définie", "definies": "définies", "definis": "définis",
        "definition": "définition", "definitions": "définitions",
        "degre": "degré", "delai": "délai", "delais": "délais",
        "deliberement": "délibérément", "demarche": "démarche",
        "demographie": "démographie", "demonstration": "démonstration",
        "denomination": "dénomination", "departement": "département",
        "departements": "départements", "dependance": "dépendance",
        "dependances": "dépendances", "dependant": "dépendant",
        "deploiement": "déploiement", "deployer": "déployer",
        "derive": "dérivé", "derivee": "dérivée", "derivees": "dérivées",
        "deroule": "déroule", "desormais": "désormais",
        "detaille": "détaille", "detaillee": "détaillée",
        "deuxieme": "deuxième", "developpement": "développement",
        "diese": "dièse", "different": "différent",
        "differente": "différente", "differentes": "différentes",
        "differents": "différents", "diplome": "diplôme",
        "donnee": "donnée", "donnees": "données", "duree": "durée",
        "echeance": "échéance", "echoue": "échoue", "ecran": "écran",
        "ecrans": "écrans", "ecrite": "écrite", "ecriture": "écriture",
        "ecritures": "écritures", "elargit": "élargit",
        "electronique": "électronique", "elementaire": "élémentaire",
        "elementaires": "élémentaires", "eleve": "élevé",
        "elevee": "élevée", "elimine": "élimine", "empeche": "empêche",
        "enonce": "énoncé", "enonces": "énoncés",
        "enregistre": "enregistre", "entierement": "entièrement",
        "entite": "entité", "entites": "entités", "equipe": "équipe",
        "etablissement": "établissement",
        "etablissements": "établissements", "etat": "état",
        "etats": "états", "ete": "été", "etre": "être",
        "etude": "étude", "evite": "évite", "evolution": "évolution",
        "evolutions": "évolutions", "execute": "exécute",
        "executee": "exécutée", "execution": "exécution",
        "exigee": "exigée", "experience": "expérience",
        "facon": "façon", "fevrier": "février", "fiabilite": "fiabilité",
        "generale": "générale", "generateur": "générateur",
        "generation": "génération", "genere": "génère",
        "generee": "générée", "generees": "générées", "generes": "générés",
        "gere": "gère", "gerer": "gérer", "hebergement": "hébergement",
        "hebergeur": "hébergeur", "hierarchie": "hiérarchie",
        "hierarchique": "hiérarchique", "identifiee": "identifiée",
        "identite": "identité", "immediatement": "immédiatement",
        "incoherence": "incohérence", "incoherences": "incohérences",
        "integre": "intègre", "integree": "intégrée",
        "integrite": "intégrité", "interessant": "intéressant",
        "interpretation": "interprétation",
        "interpretations": "interprétations", "intitule": "intitulé",
        "janvier": "janvier", "legende": "légende", "lie": "lié",
        "liee": "liée", "liees": "liées", "lies": "liés",
        "maillee": "maillée", "maillees": "maillées",
        "mecanisme": "mécanisme", "mecanismes": "mécanismes",
        "medecin": "médecin", "medecine": "médecine",
        "medical": "médical", "medicale": "médicale",
        "medicales": "médicales", "medicament": "médicament",
        "medicaments": "médicaments", "meme": "même", "memes": "mêmes",
        "merite": "mérite", "metier": "métier", "metiers": "métiers",
        "metres": "mètres", "modele": "modèle", "modeles": "modèles",
        "modelisation": "modélisation", "modelise": "modélise",
        "modelisee": "modélisée", "modelises": "modélisés",
        "molecule": "molécule", "morbidite": "morbidité",
        "necessaire": "nécessaire", "necessaires": "nécessaires",
        "necessite": "nécessite", "numero": "numéro",
        "numeros": "numéros", "numerote": "numéroté",
        "numerotee": "numérotée", "numerotees": "numérotées",
        "operation": "opération", "operations": "opérations",
        "operationnel": "opérationnel", "ordonnee": "ordonnée",
        "parametre": "paramètre", "parametres": "paramètres",
        "particuliere": "particulière", "periode": "période",
        "periodes": "périodes", "perimetre": "périmètre",
        "pese": "pèse", "portee": "portée", "portees": "portées",
        "positivite": "positivité", "possede": "possède",
        "possedent": "possèdent", "precedent": "précédent",
        "precedente": "précédente", "precis": "précis",
        "precise": "précise", "precisee": "précisée",
        "precises": "précises", "precision": "précision",
        "preference": "préférence", "premiere": "première",
        "premieres": "premières", "prenom": "prénom",
        "preparee": "préparée", "preparees": "préparées",
        "prescripteur": "prescripteur", "presence": "présence",
        "present": "présent", "presente": "présente",
        "presentee": "présentée", "presentes": "présentés",
        "presentation": "présentation", "prevue": "prévue",
        "prevues": "prévues", "privilege": "privilège",
        "privileges": "privilèges", "probleme": "problème",
        "problemes": "problèmes", "procede": "procède",
        "procedure": "procédure", "procedures": "procédures",
        "propriete": "propriété", "proprietes": "propriétés",
        "protege": "protège", "protegee": "protégée",
        "qualifie": "qualifié", "qualifiee": "qualifiée",
        "realise": "réalisé", "realisee": "réalisée",
        "realisees": "réalisées", "realises": "réalisés",
        "realisation": "réalisation", "recree": "recrée",
        "reference": "référence", "references": "références",
        "referentiel": "référentiel", "referentiels": "référentiels",
        "region": "région", "regions": "régions", "regle": "règle",
        "regles": "règles", "releve": "relève", "repartition": "répartition",
        "repere": "repère", "reperes": "repères",
        "represente": "représente", "representee": "représentée",
        "requete": "requête", "requetes": "requêtes",
        "reserve": "réservé", "reservee": "réservée",
        "reside": "réside", "residence": "résidence",
        "resultat": "résultat", "resultats": "résultats",
        "resume": "résumé", "retablit": "rétablit", "role": "rôle",
        "roles": "rôles", "sante": "santé", "schema": "schéma",
        "schemas": "schémas", "securite": "sécurité",
        "selectionne": "sélectionne", "separe": "séparé",
        "separee": "séparée", "serie": "série", "series": "séries",
        "severite": "sévérité", "specialite": "spécialité",
        "specialites": "spécialités", "specifique": "spécifique",
        "specifiques": "spécifiques", "stockee": "stockée",
        "stockees": "stockées", "systeme": "système",
        "systemes": "systèmes", "telephone": "téléphone",
        "temperature": "température", "temperatures": "températures",
        "tete": "tête", "theme": "thème", "themes": "thèmes",
        "traitee": "traitée", "troisieme": "troisième",
        "unite": "unité", "unites": "unités", "verifie": "vérifie",
        "verifiee": "vérifiée", "verification": "vérification",
        "verifications": "vérifications", "zero": "zéro",
        # complements releves sur l'application
        "accede": "accède",
        "agregent": "agrègent",
        "aigue": "aiguë",
        "ajoutee": "ajoutée",
        "amelioration": "amélioration",
        "anciennete": "ancienneté",
        "annoncait": "annonçait",
        "annoncee": "annoncée",
        "antipaludeen": "antipaludéen",
        "antipyretique": "antipyrétique",
        "aout": "août",
        "apparait": "apparaît",
        "appele": "appelé",
        "appetit": "appétit",
        "appuyee": "appuyée",
        "arrivee": "arrivée",
        "arterielle": "artérielle",
        "associee": "associée",
        "attractivite": "attractivité",
        "autorisees": "autorisées",
        "bibliotheque": "bibliothèque",
        "bouffees": "bouffées",
        "cafe": "café",
        "calee": "calée",
        "caracteres": "caractères",
        "centiemes": "centièmes",
        "centralisees": "centralisées",
        "chargee": "chargée",
        "chargees": "chargées",
        "chiffree": "chiffrée",
        "cloturee": "clôturée",
        "commodite": "commodité",
        "complementaires": "complémentaires",
        "composee": "composée",
        "comprehensible": "compréhensible",
        "concatenee": "concaténée",
        "confidentialite": "confidentialité",
        "confiee": "confiée",
        "confirmee": "confirmée",
        "constatees": "constatées",
        "contournee": "contournée",
        "cuillere": "cuillère",
        "cutanees": "cutanées",
        "cytobacteriologique": "cytobactériologique",
        "datee": "datée",
        "deborde": "déborde",
        "debordement": "débordement",
        "debut": "début",
        "decimal": "décimal",
        "declarative": "déclarative",
        "declenche": "déclenche",
        "declenchent": "déclenchent",
        "deconnecte": "déconnecte",
        "deconnecter": "déconnecter",
        "deconnexion": "déconnexion",
        "decorateur": "décorateur",
        "decoree": "décorée",
        "decoupes": "découpes",
        "dediee": "dédiée",
        "deduisent": "déduisent",
        "defilee": "défilée",
        "defilement": "défilement",
        "defilent": "défilent",
        "defiler": "défiler",
        "degres": "degrés",
        "demandee": "demandée",
        "demarrage": "démarrage",
        "demo": "démo",
        "denombrements": "dénombrements",
        "depart": "départ",
        "depend": "dépend",
        "dependent": "dépendent",
        "depot": "dépôt",
        "derniere": "dernière",
        "derriere": "derrière",
        "desactivation": "désactivation",
        "desactive": "désactive",
        "desactiver": "désactiver",
        "dessinees": "dessinées",
        "details": "détails",
        "detenir": "détenir",
        "detenue": "détenue",
        "detenues": "détenues",
        "determine": "détermine",
        "deterministe": "déterministe",
        "developpeur": "développeur",
        "diagnostiquee": "diagnostiquée",
        "diagnostiquees": "diagnostiquées",
        "differences": "différences",
        "discretes": "discrètes",
        "documentees": "documentées",
        "ecart": "écart",
        "echelle": "échelle",
        "ecrire": "écrire",
        "ecrit": "écrit",
        "ecrites": "écrites",
        "ecrits": "écrits",
        "element": "élément",
        "elements": "éléments",
        "email": "émail",
        "empilees": "empilées",
        "enregistree": "enregistrée",
        "entiere": "entière",
        "entree": "entrée",
        "epaisse": "épaisse",
        "errone": "erroné",
        "etaient": "étaient",
        "etait": "était",
        "etant": "étant",
        "etape": "étape",
        "eteindre": "éteindre",
        "etiquette": "étiquette",
        "etiree": "étirée",
        "etroit": "étroit",
        "etroite": "étroite",
        "eventuels": "éventuels",
        "executer": "exécuter",
        "exprimee": "exprimée",
        "exterieure": "extérieure",
        "fenetrage": "fenêtrage",
        "fermee": "fermée",
        "fixee": "fixée",
        "fixees": "fixées",
        "galenique": "galénique",
        "gelule": "gélule",
        "general": "général",
        "geographique": "géographique",
        "geographiques": "géographiques",
        "glycemie": "glycémie",
        "historisees": "historisées",
        "homogene": "homogène",
        "hopital": "hôpital",
        "hygiene": "hygiène",
        "icone": "icône",
        "icones": "icônes",
        "idees": "idées",
        "ignoree": "ignorée",
        "implantee": "implantée",
        "importees": "importées",
        "imposee": "imposée",
        "independamment": "indépendamment",
        "infectee": "infectée",
        "inferieure": "inférieure",
        "insecable": "insécable",
        "instantane": "instantané",
        "interet": "intérêt",
        "interieur": "intérieur",
        "intermediaire": "intermédiaire",
        "iterations": "itérations",
        "journee": "journée",
        "laterale": "latérale",
        "leger": "léger",
        "litteral": "littéral",
        "livree": "livrée",
        "maitre": "maître",
        "maternite": "maternité",
        "medicaux": "médicaux",
        "melangeant": "mélangeant",
        "melanger": "mélanger",
        "memorise": "mémorise",
        "mesuree": "mesurée",
        "metaboliques": "métaboliques",
        "modalites": "modalités",
        "modelisait": "modélisait",
        "moderee": "modérée",
        "negatif": "négatif",
        "negative": "négative",
        "numeriques": "numériques",
        "obesite": "obésité",
        "obstetricale": "obstétricale",
        "obstetrique": "obstétrique",
        "organisee": "organisée",
        "partagee": "partagée",
        "particularite": "particularité",
        "pediatrie": "pédiatrie",
        "pediatrique": "pédiatrique",
        "percue": "perçue",
        "peripherique": "périphérique",
        "pesee": "pesée",
        "petrole": "pétrole",
        "plutot": "plutôt",
        "ponderale": "pondérale",
        "posee": "posée",
        "presumee": "présumée",
        "privee": "privée",
        "protegent": "protègent",
        "puerperalite": "puerpéralité",
        "qualite": "qualité",
        "quantite": "quantité",
        "quantites": "quantités",
        "rangee": "rangée",
        "rappelee": "rappelée",
        "rattachee": "rattachée",
        "realisable": "réalisable",
        "realiser": "réaliser",
        "recoivent": "reçoivent",
        "recu": "reçu",
        "redactionnel": "rédactionnel",
        "redefinir": "redéfinir",
        "reduit": "réduit",
        "reel": "réel",
        "reelle": "réelle",
        "reellement": "réellement",
        "reelles": "réelles",
        "reels": "réels",
        "ref": "réf",
        "referentielle": "référentielle",
        "reflexive": "réflexive",
        "refusee": "refusée",
        "regional": "régional",
        "reglage": "réglage",
        "reglages": "réglages",
        "regroupees": "regroupées",
        "rehydratation": "réhydratation",
        "renvoye": "renvoyé",
        "renvoyees": "renvoyées",
        "reperer": "repérer",
        "repond": "répond",
        "reponde": "réponde",
        "repondent": "répondent",
        "repondu": "répondu",
        "reponse": "réponse",
        "reseau": "réseau",
        "responsabilite": "responsabilité",
        "restee": "restée",
        "retiree": "retirée",
        "reussie": "réussie",
        "reussite": "réussite",
        "revision": "révision",
        "revolues": "révolues",
        "semantiques": "sémantiques",
        "separateur": "séparateur",
        "separateurs": "séparateurs",
        "separation": "séparation",
        "serialise": "sérialise",
        "serree": "serrée",
        "situee": "située",
        "soulevent": "soulèvent",
        "specificite": "spécificité",
        "succes": "succès",
        "superieur": "supérieur",
        "superieure": "supérieure",
        "superieures": "supérieures",
        "supplementaire": "supplémentaire",
        "tentee": "tentée",
        "terminee": "terminée",
        "therapeutique": "thérapeutique",
        "tot": "tôt",
        "touchees": "touchées",
        "traitees": "traitées",
        "triee": "triée",
        "typhoide": "typhoïde",
        "utilisees": "utilisées",
        "verifier": "vérifier",
        "verite": "vérité",
        "visee": "visée",
        "volee": "volée",
        "Antidiabetique": "Antidiabétique",
        "Brulures": "Brûlures",
        "Capacite": "Capacité",
        "Cloturez": "Clôturez",
        "Coordonnees": "Coordonnées",
        "Demangeaisons": "Démangeaisons",
        "Dernieres": "Dernières",
        "Detail": "Détail",
        "Diabete": "Diabète",
        "Diarrhee": "Diarrhée",
        "Difficulte": "Difficulté",
        "Echographie": "Échographie",
        "Electrocardiogramme": "Électrocardiogramme",
        "Entrees": "Entrées",
        "Etiquettes": "Étiquettes",
        "Feminin": "Féminin",
        "Fievre": "Fièvre",
        "Fluidite": "Fluidité",
        "Gynecologie": "Gynécologie",
        "Ibuprofene": "Ibuprofène",
        "Leopold": "Léopold",
        "Liberte": "Liberté",
        "Medina": "Médina",
        "Metronidazole": "Métronidazole",
        "Numeration": "Numération",
        "Operationnelle": "Opérationnelle",
        "Paracetamol": "Paracétamol",
        "Reessayez": "Réessayez",
        "Republique": "République",
        "Retinol": "Rétinol",
        "Serologie": "Sérologie",
        "Symptomes": "Symptômes",
        "Thies": "Thiès",
        "Verifiez": "Vérifiez",
        "Volumetrie": "Volumétrie",
        "anemie": "anémie",
        "antianemique": "antianémique",
        "antiulcereux": "antiulcéreux",
        "coute": "coûte",
        "decide": "décide",
        "declarer": "déclarer",
        "decompte": "décompte",
        "decrit": "décrit",
        "definit": "définit",
        "degrade": "dégrade",
        "designent": "désignent",
        "detache": "détache",
        "documentee": "documentée",
        "echouer": "échouer",
        "ecrase": "écrase",
        "equipes": "équipes",
        "etes": "êtes",
        "etire": "étire",
        "executes": "exécutés",
        "fenetre": "fenêtre",
        "frequente": "fréquente",
        "insere": "insère",
        "piece": "pièce",
        "precede": "précède",
        "prefixe": "préfixe",
        "ramene": "ramène",
        "recoit": "reçoit",
        "redefinit": "redéfinit",
        "repetes": "répétés",
        "repliee": "repliée",
        "reussit": "réussit",
        "siege": "siège",
        "verifiable": "vérifiable",
        "verifies": "vérifiés",
        "Redige": "Rédigé",
        "abimer": "abîmer",
        "accelere": "accéléré",
        "adaptee": "adaptée",
        "agregations": "agrégations",
        "appliquees": "appliquées",
        "augmentee": "augmentée",
        "aupres": "auprès",
        "caractere": "caractère",
        "clarte": "clarté",
        "concernees": "concernées",
        "decomposables": "décomposables",
        "defense": "défense",
        "derivable": "dérivable",
        "detail": "détail",
        "detection": "détection",
        "disparait": "disparaît",
        "disparaitre": "disparaître",
        "dissimulee": "dissimulée",
        "eliminant": "éliminant",
        "employe": "employé",
        "epreuve": "épreuve",
        "etapes": "étapes",
        "evitement": "évitement",
        "exposee": "exposée",
        "exterieur": "extérieur",
        "livrees": "livrées",
        "maniabilite": "maniabilité",
        "numerotation": "numérotation",
        "pedagogique": "pédagogique",
        "pretendre": "prétendre",
        "prevus": "prévus",
        "rappelees": "rappelées",
        "rassemblees": "rassemblées",
        "rejouees": "rejouées",
        "resument": "résument",
        "supprimee": "supprimée",
        "unicite": "unicité",
        "verifient": "vérifient",
        "affichee": "affichée",
        "annulee": "annulée",
        "autorisee": "autorisée",
        "calculees": "calculées",
        "changees": "changées",
        "cloturee": "clôturée",
        "conservees": "conservées",
        "corrigee": "corrigée",
        "creee": "créée",
        "creees": "créées",
        "declaree": "déclarée",
        "decoupee": "découpée",
        "delivree": "délivrée",
        "delivrees": "délivrées",
        "desactivees": "désactivées",
        "detectee": "détectée",
        "documentees": "documentées",
        "echappee": "échappée",
        "ecrasee": "écrasée",
        "entree": "entrée",
        "entrees": "entrées",
        "expiree": "expirée",
        "fermees": "fermées",
        "hebergee": "hébergée",
        "modifiees": "modifiées",
        "passee": "passée",
        "precedee": "précédée",
        "rattrapee": "rattrapée",
        "referencees": "référencées",
        "repliee": "repliée",
        "triee": "triée",
        "triees": "triées",
        "verifiees": "vérifiées",
        # noms propres
        "senegal": "Sénégal", "senegalais": "sénégalais",
        "senegalaise": "sénégalaise", "ecole": "École",
        "ministere": "Ministère", "economie": "Économie",
        "economique": "économique", "deja": "déjà", "tres": "très",
        "ou": "où",          # traite a part, voir MOTS_CONTEXTE
    }
    # « ou » ne prend un accent que lorsqu'il signifie le lieu ou le temps.
    # Trop risque a automatiser : on le retire de la table generale.
    base.pop("ou", None)
    # « entete » n'apparait que dans des noms de classes CSS.
    base.pop("entete", None)

    table = {}
    for sans, avec in base.items():
        table[sans] = avec
        table[sans.capitalize()] = avec[0].upper() + avec[1:]
    return table


ACCENTS = _charger_table()

# --- tirets longs ------------------------------------------------------
# Le tiret cadratin et le tiret demi-cadratin sont remplaces par des
# signes courants : tiret simple, deux-points ou parentheses selon le cas.
TIRETS = {"\u2014": "-", "\u2013": "-", "\u2012": "-", "\u2212": "-"}

# --- protections -------------------------------------------------------
IDENTIFIANTS = set()


def _charger_identifiants():
    """Colonnes ecrites entierement en minuscules.

    Les noms de tables sont en capitales et les autres colonnes en
    casse melangee : le masque general les protege deja. Restent les
    colonnes comme « interpretation » ou « temperature », qui sont
    aussi des mots francais : on les laisse telles quelles pour ne pas
    casser les renvois au schema.
    """
    fichier = RACINE / "sql" / "01_schema.sql"
    noms = set()
    if fichier.exists():
        texte = fichier.read_text(encoding="utf-8")
        for ligne in texte.split("\n"):
            m = re.match(r"\s{2,}([a-z][a-z0-9]*)\s+[A-Z]", ligne)
            if m:
                noms.add(m.group(1))
    return noms


IDENTIFIANTS = _charger_identifiants()

# Fragments a ne jamais toucher : balises, champs de format, classes CSS,
# code entre accents graves, entites HTML, mots en MAJUSCULES, camelCase.
MASQUE = re.compile(
    r"\{\{.*?\}\}"                                        # {{ Jinja }}
    r"|\{%.*?%\}"                                           # {% Jinja %}
    r"|\{#.*?#\}"                                           # {# Jinja #}
    r"|<[^>]*>"
    r"|\{[^{}]*\}"
    r"|`[^`]*`"
    r"|&[a-zA-Z]+;"
    r"|\b[A-Za-z_][A-Za-z0-9_]*(?:_[A-Za-z0-9_]+)+\b"      # avec souligne
    r"|\b[a-z]+[A-Z][A-Za-z0-9]*\b"                        # camelCase
    r"|\b[A-Z]{2,}\b"                                      # MAJUSCULES
    r"|\b[a-z-]+-[a-z-]+\b"                                # mots composes
    r"|\b\w+\.(?:py|sql|html|css|js|pdf|png|svg|txt|md|sqlite|json|env)\b"
    r"|\b[a-z][a-z0-9]*\.[a-z][a-z0-9.]*\b"              # identifiants pointes
    r"|https?://\S+"                                      # adresses web
)

MOT = re.compile(r"[A-Za-z]+")

# --- le cas « a » / « à » ---------------------------------------------
# Le dictionnaire ne peut pas trancher : « a » est a la fois le verbe
# avoir et la preposition privee de son accent. On decide d'apres ce qui
# entoure le mot.
PRONOMS = {"il", "elle", "on", "qui", "y", "ne", "n", "ca", "ça", "cela",
           "c", "celui", "celle", "quiconque", "chacun", "chacune"}
DETERMINANTS = {"un", "une", "le", "la", "l", "chaque", "ce", "cet", "cette",
                "tout", "toute", "aucun", "aucune", "son", "sa", "leur",
                "notre", "votre", "mon", "ma", "nul"}
PARTICIPE = re.compile(r"[a-zà-ÿ]{4,}(?:é|és|ée|ées|is|it|us|ue|ues)$")
#: Mots courts qui se terminent comme un participe sans en etre un.
FAUX_PARTICIPES = {"au", "aux", "du", "des", "eu", "ou", "qui", "lui", "ici",
                   "ainsi", "aussi", "puis", "depuis", "soit", "parmi",
                   "celui", "demi", "suivi", "appui", "ennui", "abri",
                   "produit", "circuit", "fruit", "bruit", "nuit", "huit",
                   "gratuit", "conduit", "lit", "dit", "petit"}
VERBE_SUIVANT = {"été", "ete", "eu", "fait", "donné", "donne", "permis"}

OCCURRENCE_A = re.compile(
    r"(?P<avant>(?:[\wÀ-ÿ'’-]+\s+){0,2})\ba\s+(?P<apres>[\wÀ-ÿ'’-]+)")


def _est_le_verbe_avoir(avant, apres):
    """Vrai si « a » est le verbe, faux si c'est la preposition « à »."""
    mots = [m.strip("'’").lower() for m in avant.split()]
    if mots and mots[-1] in PRONOMS:
        return True
    # « un praticien a plusieurs affectations » : determinant puis nom.
    if len(mots) >= 2 and mots[-2] in DETERMINANTS and mots[-1].isalpha():
        return True
    suivant = apres.lower()
    if suivant in VERBE_SUIVANT:
        return True
    if PARTICIPE.match(suivant) and suivant not in FAUX_PARTICIPES:
        return True
    return False


#: Participes passes ecrits sans accent. Hors de la tournure « etre +
#: participe », les memes lettres forment un verbe conjugue au present
#: (« il calcule »), qui ne prend pas d'accent : on ne corrige donc que
#: dans cette tournure.
PARTICIPES = {
    "rattache": "rattaché", "affecte": "affecté", "annule": "annulé",
    "conserve": "conservé", "enregistre": "enregistré", "calcule": "calculé",
    "effectue": "effectué", "souligne": "souligné", "supprime": "supprimé",
    "renseigne": "renseigné", "compare": "comparé", "stocke": "stocké",
    "recopie": "recopié", "refuse": "refusé", "demande": "demandé",
    "porte": "porté", "livre": "livré", "decoupe": "découpé",
    "declare": "déclaré", "genere": "généré", "modifie": "modifié",
    "verifie": "vérifié", "ajoute": "ajouté", "retire": "retiré",
    "applique": "appliqué", "utilise": "utilisé", "charge": "chargé",
    "place": "placé", "limite": "limité", "separe": "séparé",
    "associe": "associé", "concerne": "concerné", "code": "codé",
    "repete": "répété", "elimine": "éliminé", "signale": "signalé",
}
ETRE = re.compile(
    r"\b(est|sont|été|ete|être|etre|soit|seront|étaient|etaient|était|etait)"
    r"(\s+(?:pas\s+|jamais\s+|toujours\s+|deja\s+|déjà\s+)?)"
    r"([a-z]{4,})\b")


def corriger_participes(fragment):
    """Accentue le participe passe dans la tournure « etre + participe »."""
    def remplacer(m):
        mot = m.group(3)
        if mot in PARTICIPES:
            return m.group(1) + m.group(2) + PARTICIPES[mot]
        return m.group(0)
    return ETRE.sub(remplacer, fragment)


def corriger_a(fragment):
    """Remplace « a » par « à » la ou il s'agit de la preposition."""
    def remplacer(m):
        if _est_le_verbe_avoir(m.group("avant"), m.group("apres")):
            return m.group(0)
        return m.group(0).replace(" a ", " à ", 1) if m.group("avant") \
            else "à " + m.group("apres")
    return OCCURRENCE_A.sub(remplacer, fragment)


def corriger_texte(texte):
    """Accentue un texte en laissant le code intact."""
    morceaux, position = [], 0
    for masque in MASQUE.finditer(texte):
        morceaux.append(("texte", texte[position:masque.start()]))
        morceaux.append(("code", masque.group(0)))
        position = masque.end()
    morceaux.append(("texte", texte[position:]))

    sortie = []
    for genre, fragment in morceaux:
        if genre == "code":
            sortie.append(fragment)
            continue
        for ancien, nouveau in TIRETS.items():
            fragment = fragment.replace(ancien, nouveau)
        fragment = corriger_participes(fragment)
        fragment = corriger_a(fragment)
        fragment = MOT.sub(
            lambda m: (ACCENTS[m.group(0)]
                       if m.group(0) in ACCENTS
                       and m.group(0) not in IDENTIFIANTS
                       else m.group(0)),
            fragment)
        sortie.append(fragment)
    return "".join(sortie)


#: Cles de dictionnaires manipulees par le code : ce sont des etiquettes
#: techniques, pas du texte affiche, et les accentuer casse les acces.
CLES_TECHNIQUES = set()


def _relever_cles(chemin):
    """Releve les chaines utilisees comme cle d'acces dans un module."""
    try:
        arbre = ast.parse(chemin.read_text(encoding="utf-8"))
    except (SyntaxError, UnicodeDecodeError):
        return
    for noeud in ast.walk(arbre):
        if isinstance(noeud, ast.Subscript) and \
           isinstance(noeud.slice, ast.Constant) and \
           isinstance(noeud.slice.value, str):
            CLES_TECHNIQUES.add(noeud.slice.value)
        if isinstance(noeud, ast.Call) and isinstance(noeud.func, ast.Attribute) \
           and noeud.func.attr in ("get", "setdefault", "pop") and noeud.args \
           and isinstance(noeud.args[0], ast.Constant) \
           and isinstance(noeud.args[0].value, str):
            CLES_TECHNIQUES.add(noeud.args[0].value)


def corriger_python(chemin, appliquer):
    """Reecrit les chaines de caracteres d'un fichier Python."""
    source = chemin.read_text(encoding="utf-8")
    jetons = list(tokenize.generate_tokens(io.StringIO(source).readline))
    nouveaux, changements = [], 0
    # Depuis Python 3.12, une chaine formatee n'est plus un jeton STRING :
    # elle est decoupee en FSTRING_START, FSTRING_MIDDLE et FSTRING_END.
    # Sans ce second cas, tout le HTML genere par f-string echappait a la
    # correction.
    milieu = getattr(token, "FSTRING_MIDDLE", None)
    for jeton in jetons:
        if milieu is not None and jeton.type == milieu:
            corrige = corriger_texte(jeton.string)
            if corrige != jeton.string:
                changements += 1
                jeton = jeton._replace(string=corrige)
            nouveaux.append(jeton)
            continue
        if jeton.type == token.STRING:
            corps = jeton.string.strip("\"'")
            # Une chaine sans espace est du code, pas une phrase : chemin
            # d'URL, nom de gabarit, cle de session, point d'entree. Les
            # accentuer casse l'application en silence.
            if corps in CLES_TECHNIQUES or not re.search(r"\s", corps):
                nouveaux.append(jeton)
                continue
            corrige = corriger_texte(jeton.string)
            if corrige != jeton.string:
                changements += 1
                jeton = jeton._replace(string=corrige)
        nouveaux.append(jeton)
    if changements and appliquer:
        chemin.write_text(tokenize.untokenize(nouveaux), encoding="utf-8")
    return changements


def corriger_gabarit(chemin, appliquer):
    """Un gabarit HTML : le masque protege deja balises et expressions."""
    source = chemin.read_text(encoding="utf-8")
    corrige = corriger_texte(source)
    if corrige != source and appliquer:
        chemin.write_text(corrige, encoding="utf-8")
    return 1 if corrige != source else 0


#: Dans un script de navigateur, seuls les commentaires et les chaines
#: affichees contiennent du francais ; le reste est du code.
JS_TEXTE = re.compile(
    r"/\*.*?\*/"                     # commentaire sur plusieurs lignes
    r"|//[^\n]*"                      # commentaire de fin de ligne
    r'|"(?:[^"\\\n]|\\.)*"'          # chaine entre guillemets
    r"|'(?:[^'\\\n]|\\.)*'",         # chaine entre apostrophes
    re.S)


def corriger_script(chemin, appliquer):
    """Un fichier .js ou .css : commentaires et chaines seulement."""
    source = chemin.read_text(encoding="utf-8")
    corrige = JS_TEXTE.sub(lambda m: corriger_texte(m.group(0)), source)
    if corrige != source and appliquer:
        chemin.write_text(corrige, encoding="utf-8")
    return 1 if corrige != source else 0


def corriger_fichier(chemin, appliquer):
    if chemin.suffix == ".py":
        return corriger_python(chemin, appliquer)
    if chemin.suffix == ".html":
        return corriger_gabarit(chemin, appliquer)
    return corriger_script(chemin, appliquer)


def principal():
    appliquer = "--verifier" not in sys.argv
    fichiers = fichiers_a_traiter()
    for chemin in fichiers:
        if chemin.suffix == ".py":
            _relever_cles(chemin)
    total = 0
    for chemin in fichiers:
        n = corriger_fichier(chemin, appliquer)
        total += n
        if n:
            print(f"  {n:4d} corrections  {chemin.relative_to(RACINE)}")
    print(f"\n{total} chaines au total"
          f"{'' if appliquer else ' (aucune ecriture, mode verification)'}")
    return 0


if __name__ == "__main__":
    sys.exit(principal())

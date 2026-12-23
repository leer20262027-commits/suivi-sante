# -*- coding: utf-8 -*-
"""
Toutes les requêtes SQL de l'application, regroupées au même endroit.

Pourquoi un seul module : un correcteur, comme un développeur qui
reprend le projet, doit pouvoir lire le SQL sans ouvrir dix fichiers.
Les numéros Rnn renvoient à sql/05_requetes.sql, ou les mêmes requêtes
sont documentées et commentées pour l'équipe de développement.

Règle absolue : aucune valeur n'est concaténée dans une chaîne SQL. Les
seuls éléments interpolés sont des fragments produits par le code
lui-même (expression d'age, nom de fonction d'horodatage, filtre de
périmètre), jamais une donnée saisie par un utilisateur.
"""
import datetime as dt

from . import bd


def _ref_date() -> str:
    """Littéral SQL de la date du jour, pour les calculs d'age."""
    return "'" + dt.date.today().isoformat() + "'"


def age_patient_sql(colonne: str = "p.dateNaissPatient") -> str:
    return bd.expression_age(colonne, _ref_date())


# =====================================================================
#  A. REFERENTIELS
# =====================================================================
def regions():
    return bd.interroger(
        "SELECT codeRegion, nomRegion FROM REGION ORDER BY nomRegion")


def departements():
    return bd.interroger(
        """SELECT d.codeDepartement, d.nomDepartement, r.nomRegion
             FROM DEPARTEMENT d JOIN REGION r ON r.codeRegion = d.codeRegion
            ORDER BY r.nomRegion, d.nomDepartement""")


def structures():
    """R02 - arborescence de l'offre de soins."""
    return bd.interroger(
        """SELECT st.codeStructure, st.nomStructure, st.statutJuridique,
                  st.adresseStructure, st.telStructure, st.dateOuverture,
                  ts.libelleType, ts.niveauPyramide,
                  dp.nomDepartement, rg.nomRegion,
                  réf.nomStructure AS structureDeReference,
                  (SELECT COUNT(*) FROM SERVICE s
                    WHERE s.codeStructure = st.codeStructure) AS nbServices
             FROM STRUCTURE_SANITAIRE st
                  JOIN TYPE_STRUCTURE ts ON ts.codeType = st.codeType
                  JOIN DEPARTEMENT dp ON dp.codeDepartement = st.codeDepartement
                  JOIN REGION rg ON rg.codeRegion = dp.codeRegion
                  LEFT JOIN STRUCTURE_SANITAIRE réf
                         ON réf.codeStructure = st.codeStructureRef
            ORDER BY rg.nomRegion, ts.niveauPyramide DESC, st.nomStructure""")


def structure(code):
    return bd.une_ligne(
        """SELECT st.*, ts.libelleType, dp.nomDepartement, rg.nomRegion
             FROM STRUCTURE_SANITAIRE st
                  JOIN TYPE_STRUCTURE ts ON ts.codeType = st.codeType
                  JOIN DEPARTEMENT dp ON dp.codeDepartement = st.codeDepartement
                  JOIN REGION rg ON rg.codeRegion = dp.codeRegion
            WHERE st.codeStructure = %s""", (code,))


def services(code_structure):
    """R03"""
    return bd.interroger(
        """SELECT codeStructure, codeService, libelleService, capaciteAccueil
             FROM SERVICE WHERE codeStructure = %s ORDER BY codeService""",
        (code_structure,))


def specialites():
    return bd.interroger(
        "SELECT codeSpecialite, libelleSpecialite FROM SPECIALITE "
        "ORDER BY libelleSpecialite")


def maladies(recherche=None):
    if recherche:
        motif = f"%{recherche}%"
        return bd.interroger(
            """SELECT codeCIM, libelleMaladie, chapitreCIM, declarObligatoire
                 FROM MALADIE
                WHERE libelleMaladie LIKE %s OR codeCIM LIKE %s
                ORDER BY libelleMaladie LIMIT 40""", (motif, motif))
    return bd.interroger(
        """SELECT codeCIM, libelleMaladie, chapitreCIM, declarObligatoire
             FROM MALADIE ORDER BY chapitreCIM, libelleMaladie""")


def medicaments(essentiels_seuls=False):
    """R08"""
    if essentiels_seuls:
        return bd.interroger(
            """SELECT codeMedicament, dci, nomCommercial, formeGalenique,
                      dosage, classeTherap, medicEssentiel
                 FROM MEDICAMENT WHERE medicEssentiel = 1
                ORDER BY classeTherap, dci""")
    return bd.interroger(
        """SELECT codeMedicament, dci, nomCommercial, formeGalenique,
                  dosage, classeTherap, medicEssentiel
             FROM MEDICAMENT ORDER BY classeTherap, dci""")


def types_examen():
    return bd.interroger(
        """SELECT codeExamen, libelleExamen, categorieExamen, uniteMesure,
                  tarifExamen
             FROM TYPE_EXAMEN ORDER BY categorieExamen, libelleExamen""")


def profils_disponibles():
    return bd.interroger(
        "SELECT codeProfil, libelleProfil, descriptionP FROM PROFIL "
        "ORDER BY libelleProfil")


# =====================================================================
#  B. PATIENTS
# =====================================================================
def prochain_id_patient() -> str:
    """R05 - identifiant parlant, calcule et non devine."""
    dernier = bd.une_valeur(
        "SELECT MAX(idPatient) AS m FROM PATIENT WHERE idPatient LIKE 'PAT%'")
    numero = int(dernier[3:]) + 1 if dernier else 1
    return f"PAT{numero:07d}"


def rechercher_patients(terme="", limite=50):
    """R06"""
    sql = f"""SELECT p.idPatient, p.nomPatient, p.prenomPatient, p.sexePatient,
                     p.dateNaissPatient,
                     {age_patient_sql()} AS age,
                     p.telPatient, p.nomDepartement, p.nomRegion,
                     (SELECT COUNT(*) FROM CONSULTATION c
                       WHERE c.idPatient = p.idPatient) AS nbConsultations
                FROM V_PATIENT_LOCALISE p """
    parametres = []
    if terme:
        sql += (" WHERE p.nomPatient LIKE %s OR p.prenomPatient LIKE %s "
                "    OR p.idPatient = %s OR p.telPatient = %s ")
        motif = f"{terme}%"
        parametres = [motif, motif, terme, terme]
    sql += f" ORDER BY p.nomPatient, p.prenomPatient LIMIT {int(limite)}"
    return bd.interroger(sql, parametres)


def fiche_patient(id_patient):
    """R09"""
    return bd.une_ligne(
        f"""SELECT p.*, {age_patient_sql()} AS age
              FROM V_PATIENT_LOCALISE p WHERE p.idPatient = %s""", (id_patient,))


def doublons_possibles(nom, prenom, date_naissance):
    """R07, applique à la saisie en cours."""
    return bd.interroger(
        """SELECT idPatient, nomPatient, prenomPatient, dateNaissPatient
             FROM PATIENT
            WHERE nomPatient = %s AND prenomPatient = %s
              AND dateNaissPatient = %s""", (nom, prenom, date_naissance))


def creer_patient(donnees):
    """R04"""
    id_patient = prochain_id_patient()
    bd.executer(
        f"""INSERT INTO PATIENT (idPatient, nomPatient, prenomPatient,
                                 sexePatient, dateNaissPatient, telPatient,
                                 adressePatient, dateEnregistrement,
                                 codeDepartement)
            VALUES (%s, %s, %s, %s, %s, %s, %s, {bd.aujourdhui_sql()}, %s)""",
        (id_patient, donnees["nom"], donnees["prenom"], donnees["sexe"],
         donnees["dateNaissance"], donnees.get("telephone") or None,
         donnees.get("adresse") or None, donnees["codeDepartement"]))
    return id_patient


def modifier_patient(id_patient, donnees):
    return bd.executer(
        """UPDATE PATIENT
              SET nomPatient = %s, prenomPatient = %s, sexePatient = %s,
                  dateNaissPatient = %s, telPatient = %s, adressePatient = %s,
                  codeDepartement = %s
            WHERE idPatient = %s""",
        (donnees["nom"], donnees["prenom"], donnees["sexe"],
         donnees["dateNaissance"], donnees.get("telephone") or None,
         donnees.get("adresse") or None, donnees["codeDepartement"], id_patient))


def supprimer_patient(id_patient):
    """
    La suppression est volontairement confiée à la base : la clé
    etrangere ON DELETE RESTRICT de CONSULTATION la refuse si le patient
    a un historique (RG17). L'appelant intercepte l'erreur.
    """
    return bd.executer("DELETE FROM PATIENT WHERE idPatient = %s", (id_patient,))


def nb_consultations_patient(id_patient):
    return bd.une_valeur(
        "SELECT COUNT(*) AS n FROM CONSULTATION WHERE idPatient = %s",
        (id_patient,), defaut=0)


# =====================================================================
#  C. CONSULTATIONS
# =====================================================================
def prochain_id_consultation() -> str:
    dernier = bd.une_valeur(
        "SELECT MAX(idConsultation) AS m FROM CONSULTATION "
        "WHERE idConsultation LIKE 'CON%'")
    numero = int(dernier[3:]) + 1 if dernier else 1
    return f"CON{numero:09d}"


def consultations_du_patient(id_patient):
    """R10"""
    return bd.interroger(
        """SELECT c.idConsultation, c.dateHeureConsult, c.typeConsultation,
                  c.motifConsultation, c.temperature, c.coutConsultation,
                  c.nomPraticien, c.prenomPraticien, c.libelleService,
                  c.nomStructure,
                  (SELECT m.libelleMaladie
                     FROM DIAGNOSTIC d JOIN MALADIE m ON m.codeCIM = d.codeCIM
                    WHERE d.idConsultation = c.idConsultation
                      AND d.typeDiagnostic = 'PRINCIPAL'
                    LIMIT 1) AS diagnosticPrincipal
             FROM V_CONSULTATION_COMPLETE c
            WHERE c.idPatient = %s
            ORDER BY c.dateHeureConsult DESC""", (id_patient,))


def fiche_consultation(id_consultation):
    """R11 - l'IMC est calculé, jamais stocke."""
    return bd.une_ligne(
        """SELECT c.*,
                  CASE WHEN c.poids IS NOT NULL AND c.taille IS NOT NULL
                       THEN ROUND(c.poids / (c.taille * c.taille), 1)
                       END AS imc
             FROM V_CONSULTATION_COMPLETE c
            WHERE c.idConsultation = %s""", (id_consultation,))


def consultations_recentes(code_structure=None, matricule=None, limite=25):
    sql = """SELECT c.idConsultation, c.dateHeureConsult, c.typeConsultation,
                    c.motifConsultation, c.idPatient, c.nomPatient,
                    c.prenomPatient, c.sexePatient, c.libelleService,
                    c.nomStructure, c.nomPraticien, c.prenomPraticien
               FROM V_CONSULTATION_COMPLETE c WHERE 1 = 1 """
    parametres = []
    if code_structure:
        sql += " AND c.codeStructure = %s "
        parametres.append(code_structure)
    if matricule:
        sql += " AND c.matricule = %s "
        parametres.append(matricule)
    sql += f" ORDER BY c.dateHeureConsult DESC LIMIT {int(limite)}"
    return bd.interroger(sql, parametres)


def creer_consultation(donnees):
    id_consultation = prochain_id_consultation()
    bd.executer(
        """INSERT INTO CONSULTATION (idConsultation, dateHeureConsult,
               typeConsultation, motifConsultation, temperature, poids, taille,
               tensionSyst, tensionDiast, observation, coutConsultation,
               idPatient, matricule, codeStructure, codeService)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
        (id_consultation, donnees["dateHeure"], donnees["type"],
         donnees["motif"], donnees.get("temperature"), donnees.get("poids"),
         donnees.get("taille"), donnees.get("tensionSyst"),
         donnees.get("tensionDiast"), donnees.get("observation") or None,
         donnees.get("cout") or 0, donnees["idPatient"], donnees["matricule"],
         donnees["codeStructure"], donnees["codeService"]))
    return id_consultation


def modifier_consultation(id_consultation, donnees):
    return bd.executer(
        """UPDATE CONSULTATION
              SET motifConsultation = %s, temperature = %s, poids = %s,
                  taille = %s, tensionSyst = %s, tensionDiast = %s,
                  observation = %s, coutConsultation = %s
            WHERE idConsultation = %s""",
        (donnees["motif"], donnees.get("temperature"), donnees.get("poids"),
         donnees.get("taille"), donnees.get("tensionSyst"),
         donnees.get("tensionDiast"), donnees.get("observation") or None,
         donnees.get("cout") or 0, id_consultation))


# ------------------------------------------------------- diagnostics
def diagnostics(id_consultation):
    """R12"""
    return bd.interroger(
        """SELECT d.codeCIM, m.libelleMaladie, m.chapitreCIM,
                  m.declarObligatoire, d.typeDiagnostic, d.stadeGravite
             FROM DIAGNOSTIC d JOIN MALADIE m ON m.codeCIM = d.codeCIM
            WHERE d.idConsultation = %s
            ORDER BY CASE d.typeDiagnostic WHEN 'PRINCIPAL' THEN 1
                                           WHEN 'SECONDAIRE' THEN 2
                                           ELSE 3 END, m.libelleMaladie""",
        (id_consultation,))


def a_deja_un_principal(id_consultation):
    return bd.une_valeur(
        """SELECT COUNT(*) AS n FROM DIAGNOSTIC
            WHERE idConsultation = %s AND typeDiagnostic = 'PRINCIPAL'""",
        (id_consultation,), defaut=0) > 0


def ajouter_diagnostic(id_consultation, code_cim, type_diagnostic, gravite):
    return bd.executer(
        """INSERT INTO DIAGNOSTIC (idConsultation, codeCIM, typeDiagnostic,
                                   stadeGravite)
           VALUES (%s, %s, %s, %s)""",
        (id_consultation, code_cim, type_diagnostic, gravite))


def supprimer_diagnostic(id_consultation, code_cim):
    return bd.executer(
        "DELETE FROM DIAGNOSTIC WHERE idConsultation = %s AND codeCIM = %s",
        (id_consultation, code_cim))


# ------------------------------------------------------ prescriptions
def prescriptions(id_consultation):
    """R13"""
    return bd.interroger(
        """SELECT pr.codeMedicament, m.dci, m.nomCommercial, m.formeGalenique,
                  m.dosage, m.medicEssentiel, pr.posologie,
                  pr.dureeTraitement, pr.quantitePrescrite
             FROM PRESCRIPTION pr
                  JOIN MEDICAMENT m ON m.codeMedicament = pr.codeMedicament
            WHERE pr.idConsultation = %s
            ORDER BY m.dci""", (id_consultation,))


def ajouter_prescription(id_consultation, code_medicament, posologie,
                         duree, quantite):
    return bd.executer(
        """INSERT INTO PRESCRIPTION (idConsultation, codeMedicament, posologie,
                                     dureeTraitement, quantitePrescrite)
           VALUES (%s, %s, %s, %s, %s)""",
        (id_consultation, code_medicament, posologie, duree, quantite))


def supprimer_prescription(id_consultation, code_medicament):
    return bd.executer(
        "DELETE FROM PRESCRIPTION WHERE idConsultation = %s "
        "AND codeMedicament = %s", (id_consultation, code_medicament))


# ------------------------------------------------------------ examens
def examens_de_la_consultation(id_consultation):
    return bd.interroger(
        """SELECT e.codeExamen, e.libelleExamen, e.categorieExamen,
                  e.uniteMesure, e.tarifExamen, e.statutExamen,
                  e.dateRealisation, e.valeurResultat, e.interpretation,
                  e.matriculeLabo
             FROM V_EXAMEN_DETAIL e
            WHERE e.idConsultation = %s
            ORDER BY e.categorieExamen, e.libelleExamen""", (id_consultation,))


def demander_examen(id_consultation, code_examen):
    return bd.executer(
        """INSERT INTO EXAMEN (idConsultation, codeExamen, statutExamen)
           VALUES (%s, %s, 'EN_ATTENTE')""", (id_consultation, code_examen))


def annuler_examen(id_consultation, code_examen):
    return bd.executer(
        """UPDATE EXAMEN SET statutExamen = 'ANNULE'
            WHERE idConsultation = %s AND codeExamen = %s
              AND statutExamen = 'EN_ATTENTE'""", (id_consultation, code_examen))


def file_attente_laboratoire(code_structure):
    """R31"""
    return bd.interroger(
        f"""SELECT e.idConsultation, e.codeExamen, e.libelleExamen,
                   e.categorieExamen, e.uniteMesure, e.dateHeureConsult,
                   e.idPatient, e.nomPatient, e.prenomPatient, e.sexePatient,
                   {bd.expression_age('e.dateNaissPatient', _ref_date())} AS age
              FROM V_EXAMEN_DETAIL e
             WHERE e.statutExamen = 'EN_ATTENTE' AND e.codeStructure = %s
             ORDER BY e.dateHeureConsult""", (code_structure,))


def examens_realises(code_structure, limite=30):
    return bd.interroger(
        f"""SELECT e.idConsultation, e.codeExamen, e.libelleExamen,
                   e.dateRealisation, e.valeurResultat, e.uniteMesure,
                   e.interpretation, e.nomPatient, e.prenomPatient
              FROM V_EXAMEN_DETAIL e
             WHERE e.statutExamen = 'REALISE' AND e.codeStructure = %s
             ORDER BY e.dateRealisation DESC LIMIT {int(limite)}""",
        (code_structure,))


def examen(id_consultation, code_examen):
    return bd.une_ligne(
        """SELECT * FROM V_EXAMEN_DETAIL
            WHERE idConsultation = %s AND codeExamen = %s""",
        (id_consultation, code_examen))


def saisir_resultat(id_consultation, code_examen, valeur, interpretation,
                    matricule_labo):
    """R32"""
    return bd.executer(
        f"""UPDATE EXAMEN
               SET statutExamen = 'REALISE',
                   dateRealisation = {bd.maintenant_sql()},
                   valeurResultat = %s, interpretation = %s, matriculeLabo = %s
             WHERE idConsultation = %s AND codeExamen = %s""",
        (valeur, interpretation, matricule_labo, id_consultation, code_examen))


# =====================================================================
#  D. PERSONNEL
# =====================================================================
def praticiens(code_structure=None):
    sql = """SELECT pr.matricule, pr.nomPraticien, pr.prenomPraticien,
                    pr.sexePraticien, pr.categoriePrat, pr.telPraticien,
                    pr.emailPraticien, pr.dateRecrutement,
                    ac.nomStructure, ac.libelleService, ac.codeStructure,
                    (SELECT COUNT(*) FROM CONSULTATION c
                      WHERE c.matricule = pr.matricule) AS nbConsultations
               FROM PRATICIEN pr
                    LEFT JOIN V_AFFECTATION_COURANTE ac
                           ON ac.matricule = pr.matricule
              WHERE 1 = 1 """
    parametres = []
    if code_structure:
        sql += " AND ac.codeStructure = %s "
        parametres.append(code_structure)
    sql += " ORDER BY pr.nomPraticien, pr.prenomPraticien"
    return bd.interroger(sql, parametres)


def fiche_praticien(matricule):
    return bd.une_ligne(
        """SELECT pr.*,
                  (SELECT COUNT(*) FROM CONSULTATION c
                    WHERE c.matricule = pr.matricule) AS nbConsultations
             FROM PRATICIEN pr WHERE pr.matricule = %s""", (matricule,))


def specialites_du_praticien(matricule):
    """R37, pour un praticien."""
    return bd.interroger(
        """SELECT sp.codeSpecialite, sp.libelleSpecialite, de.dateObtention
             FROM DETENIR de
                  JOIN SPECIALITE sp ON sp.codeSpecialite = de.codeSpecialite
            WHERE de.matricule = %s ORDER BY sp.libelleSpecialite""",
        (matricule,))


def affectations_du_praticien(matricule):
    """R36 - l'historique est conservé, c'est tout l'intérêt de l'entité."""
    return bd.interroger(
        """SELECT a.idAffectation, a.codeStructure, a.codeService,
                  st.nomStructure, s.libelleService,
                  a.dateDebutAffect, a.dateFinAffect
             FROM AFFECTATION a
                  JOIN SERVICE s ON s.codeStructure = a.codeStructure
                               AND s.codeService = a.codeService
                  JOIN STRUCTURE_SANITAIRE st
                       ON st.codeStructure = a.codeStructure
            WHERE a.matricule = %s
            ORDER BY a.dateDebutAffect DESC""", (matricule,))


def affectation_courante(matricule):
    return bd.une_ligne(
        "SELECT * FROM V_AFFECTATION_COURANTE WHERE matricule = %s",
        (matricule,))


def equipe_du_service(code_structure, code_service):
    """R35"""
    return bd.interroger(
        """SELECT matricule, nomPraticien, prenomPraticien, categoriePrat,
                  dateDebutAffect
             FROM V_AFFECTATION_COURANTE
            WHERE codeStructure = %s AND codeService = %s
            ORDER BY categoriePrat, nomPraticien""",
        (code_structure, code_service))


def praticiens_sans_affectation():
    """R38 - anomalie de gestion."""
    return bd.interroger(
        """SELECT pr.matricule, pr.nomPraticien, pr.prenomPraticien,
                  pr.categoriePrat
             FROM PRATICIEN pr
            WHERE NOT EXISTS (SELECT 1 FROM AFFECTATION a
                               WHERE a.matricule = pr.matricule
                                 AND a.dateFinAffect IS NULL)
            ORDER BY pr.nomPraticien""")


def affectations_qui_chevauchent(matricule, debut, fin):
    """
    Contrôle applicatif de la RG07, indispensable quand l'hébergeur
    refuse les déclencheurs. Deux intervalles se chevauchent si
    début1 <= fin2 et début2 <= fin1, une fin vide valant l'infini.
    """
    return bd.interroger(
        """SELECT idAffectation, codeStructure, codeService,
                  dateDebutAffect, dateFinAffect
             FROM AFFECTATION
            WHERE matricule = %s
              AND %s <= COALESCE(dateFinAffect, '9999-12-31')
              AND dateDebutAffect <= COALESCE(%s, '9999-12-31')""",
        (matricule, debut, fin))


def muter_praticien(matricule, code_structure, code_service, date_debut):
    """
    R39 - clôture de l'affectation en cours et ouverture de la nouvelle,
    dans UNE SEULE transaction : les deux ordres reussissent ensemble ou
    echouent ensemble.
    """
    veille = (dt.date.fromisoformat(date_debut) - dt.timedelta(days=1)).isoformat()
    with bd.transaction():
        bd.executer(
            """UPDATE AFFECTATION SET dateFinAffect = %s
                WHERE matricule = %s AND dateFinAffect IS NULL""",
            (veille, matricule))
        bd.executer(
            """INSERT INTO AFFECTATION (matricule, codeStructure, codeService,
                                        dateDebutAffect, dateFinAffect)
               VALUES (%s, %s, %s, %s, NULL)""",
            (matricule, code_structure, code_service, date_debut))


def est_affecte_a_la_date(matricule, code_structure, code_service, date_jour):
    """
    Contrôle applicatif de la RG19 : le praticien doit être affecté au
    service à la date de la consultation.
    """
    return bd.une_valeur(
        """SELECT COUNT(*) AS n FROM AFFECTATION
            WHERE matricule = %s AND codeStructure = %s AND codeService = %s
              AND dateDebutAffect <= %s
              AND (dateFinAffect IS NULL OR dateFinAffect >= %s)""",
        (matricule, code_structure, code_service, date_jour, date_jour),
        defaut=0) > 0


# =====================================================================
#  E. STATISTIQUES
# =====================================================================
def indicateurs(code_structure=None):
    """R15 - compteurs du tableau de bord."""
    if code_structure:
        return bd.une_ligne(
            """SELECT (SELECT COUNT(*) FROM SERVICE WHERE codeStructure = %s)
                          AS nbServices,
                      (SELECT COUNT(*) FROM V_AFFECTATION_COURANTE
                        WHERE codeStructure = %s) AS nbPraticiens,
                      (SELECT COUNT(DISTINCT idPatient) FROM CONSULTATION
                        WHERE codeStructure = %s) AS nbPatients,
                      (SELECT COUNT(*) FROM CONSULTATION
                        WHERE codeStructure = %s) AS nbConsultations,
                      (SELECT COUNT(*) FROM EXAMEN e
                            JOIN CONSULTATION c
                                 ON c.idConsultation = e.idConsultation
                        WHERE e.statutExamen = 'EN_ATTENTE'
                          AND c.codeStructure = %s) AS nbExamensEnAttente""",
            (code_structure,) * 5)
    return bd.une_ligne(
        """SELECT (SELECT COUNT(*) FROM STRUCTURE_SANITAIRE) AS nbStructures,
                  (SELECT COUNT(*) FROM PRATICIEN)           AS nbPraticiens,
                  (SELECT COUNT(*) FROM PATIENT)             AS nbPatients,
                  (SELECT COUNT(*) FROM CONSULTATION)        AS nbConsultations,
                  (SELECT COUNT(*) FROM EXAMEN
                    WHERE statutExamen = 'EN_ATTENTE')       AS nbExamensEnAttente""")


def _periode(sql, parametres, debut, fin, alias="c"):
    if debut:
        sql += f" AND {alias}.dateHeureConsult >= %s "
        parametres.append(debut + " 00:00:00")
    if fin:
        sql += f" AND {alias}.dateHeureConsult <= %s "
        parametres.append(fin + " 23:59:59")
    return sql, parametres


def evolution_mensuelle(debut=None, fin=None, code_structure=None):
    """R17 - séries du graphique. SUBSTR est portable, DATE_FORMAT non."""
    sql = """SELECT SUBSTR(c.dateHeureConsult, 1, 7) AS mois,
                    COUNT(*) AS nbConsultations,
                    SUM(CASE WHEN c.typeConsultation = 'URGENCE'
                             THEN 1 ELSE 0 END) AS dontUrgences
               FROM CONSULTATION c WHERE 1 = 1 """
    parametres = []
    if code_structure:
        sql += " AND c.codeStructure = %s "
        parametres.append(code_structure)
    sql, parametres = _periode(sql, parametres, debut, fin)
    sql += " GROUP BY SUBSTR(c.dateHeureConsult, 1, 7) ORDER BY mois"
    return bd.interroger(sql, parametres)


def top_maladies(limite=10, debut=None, fin=None, code_structure=None):
    """R21"""
    sql = """SELECT m.codeCIM, m.libelleMaladie, m.chapitreCIM,
                    m.declarObligatoire, COUNT(*) AS nbCas
               FROM DIAGNOSTIC d
                    JOIN MALADIE m ON m.codeCIM = d.codeCIM
                    JOIN CONSULTATION c ON c.idConsultation = d.idConsultation
              WHERE d.typeDiagnostic = 'PRINCIPAL' """
    parametres = []
    if code_structure:
        sql += " AND c.codeStructure = %s "
        parametres.append(code_structure)
    sql, parametres = _periode(sql, parametres, debut, fin)
    sql += (" GROUP BY m.codeCIM, m.libelleMaladie, m.chapitreCIM, "
            " m.declarObligatoire ORDER BY nbCas DESC LIMIT " + str(int(limite)))
    return bd.interroger(sql, parametres)


def morbidite_par_region(debut=None, fin=None):
    """R22 / R23 - première cause par région."""
    sql = """SELECT rg.nomRegion, m.libelleMaladie, COUNT(*) AS nbCas
               FROM DIAGNOSTIC d
                    JOIN MALADIE m ON m.codeCIM = d.codeCIM
                    JOIN CONSULTATION c ON c.idConsultation = d.idConsultation
                    JOIN STRUCTURE_SANITAIRE st
                         ON st.codeStructure = c.codeStructure
                    JOIN DEPARTEMENT dp
                         ON dp.codeDepartement = st.codeDepartement
                    JOIN REGION rg ON rg.codeRegion = dp.codeRegion
              WHERE d.typeDiagnostic = 'PRINCIPAL' """
    parametres = []
    sql, parametres = _periode(sql, parametres, debut, fin)
    sql += (" GROUP BY rg.codeRegion, rg.nomRegion, m.codeCIM, m.libelleMaladie"
            " ORDER BY rg.nomRegion, nbCas DESC")
    return bd.interroger(sql, parametres)


def taux_positivite_tdr(debut=None, fin=None):
    """
    R24 - taux de positivité du TDR paludisme par mois.
    Calculable uniquement parce que interpretation est une liste fermée.
    """
    sql = """SELECT SUBSTR(e.dateRealisation, 1, 7) AS mois,
                    COUNT(*) AS nbTests,
                    SUM(CASE WHEN e.interpretation = 'POSITIF'
                             THEN 1 ELSE 0 END) AS nbPositifs
               FROM EXAMEN e
                    JOIN CONSULTATION c ON c.idConsultation = e.idConsultation
              WHERE e.codeExamen = 'EXA001' AND e.statutExamen = 'REALISE' """
    parametres = []
    sql, parametres = _periode(sql, parametres, debut, fin)
    sql += " GROUP BY SUBSTR(e.dateRealisation, 1, 7) ORDER BY mois"
    lignes = bd.interroger(sql, parametres)
    for ligne in lignes:
        ligne["tauxPositivite"] = (
            round(100.0 * (ligne["nbPositifs"] or 0) / ligne["nbTests"], 1)
            if ligne["nbTests"] else 0.0)
    return lignes


def repartition_age_sexe(debut=None, fin=None, code_structure=None):
    """R25 - tranches d'age des rapports sanitaires."""
    age = bd.expression_age("c.dateNaissPatient", "c.dateHeureConsult")
    sql = f"""SELECT CASE WHEN {age} < 5  THEN '00-04 ans'
                          WHEN {age} < 15 THEN '05-14 ans'
                          WHEN {age} < 50 THEN '15-49 ans'
                          ELSE '50 ans et plus' END AS trancheAge,
                     c.sexePatient, COUNT(*) AS nbConsultations
                FROM V_CONSULTATION_COMPLETE c WHERE 1 = 1 """
    parametres = []
    if code_structure:
        sql += " AND c.codeStructure = %s "
        parametres.append(code_structure)
    sql, parametres = _periode(sql, parametres, debut, fin)
    sql += " GROUP BY trancheAge, c.sexePatient ORDER BY trancheAge, c.sexePatient"
    return bd.interroger(sql, parametres)


def activite_par_structure(debut=None, fin=None):
    """R16"""
    sql = """SELECT c.codeStructure, c.nomStructure, c.libelleType, c.nomRegion,
                    COUNT(*) AS nbConsultations,
                    COUNT(DISTINCT c.idPatient) AS nbPatients,
                    SUM(c.coutConsultation) AS recette
               FROM V_CONSULTATION_COMPLETE c WHERE 1 = 1 """
    parametres = []
    sql, parametres = _periode(sql, parametres, debut, fin)
    sql += (" GROUP BY c.codeStructure, c.nomStructure, c.libelleType,"
            " c.nomRegion ORDER BY nbConsultations DESC")
    return bd.interroger(sql, parametres)


def top_medicaments(limite=12, debut=None, fin=None, code_structure=None):
    """R29"""
    sql = """SELECT m.dci, m.formeGalenique, m.classeTherap, m.medicEssentiel,
                    COUNT(*) AS nbPrescriptions,
                    SUM(p.quantitePrescrite) AS quantiteTotale
               FROM PRESCRIPTION p
                    JOIN MEDICAMENT m ON m.codeMedicament = p.codeMedicament
                    JOIN CONSULTATION c ON c.idConsultation = p.idConsultation
              WHERE 1 = 1 """
    parametres = []
    if code_structure:
        sql += " AND c.codeStructure = %s "
        parametres.append(code_structure)
    sql, parametres = _periode(sql, parametres, debut, fin)
    sql += (" GROUP BY m.codeMedicament, m.dci, m.formeGalenique,"
            " m.classeTherap, m.medicEssentiel"
            " ORDER BY nbPrescriptions DESC LIMIT " + str(int(limite)))
    return bd.interroger(sql, parametres)


def alertes_declaration_obligatoire(jours=30):
    """R26 - veille sanitaire."""
    depuis = (dt.date.today() - dt.timedelta(days=jours)).isoformat()
    return bd.interroger(
        """SELECT m.codeCIM, m.libelleMaladie, c.nomRegion, c.nomStructure,
                  COUNT(*) AS nbCas, MAX(c.dateHeureConsult) AS dernierCas
             FROM DIAGNOSTIC d
                  JOIN MALADIE m ON m.codeCIM = d.codeCIM
                  JOIN V_CONSULTATION_COMPLETE c
                       ON c.idConsultation = d.idConsultation
            WHERE m.declarObligatoire = 1 AND c.dateHeureConsult >= %s
            GROUP BY m.codeCIM, m.libelleMaladie, c.nomRegion, c.nomStructure
            ORDER BY nbCas DESC, dernierCas DESC""", (depuis + " 00:00:00",))


def recours_hors_departement(debut=None, fin=None):
    """R27"""
    sql = """SELECT c.nomRegion AS regionStructure, COUNT(*) AS nbConsultations,
                    SUM(CASE WHEN c.codeDepartement <> p.codeDepartement
                             THEN 1 ELSE 0 END) AS nbHorsDepartement
               FROM V_CONSULTATION_COMPLETE c
                    JOIN PATIENT p ON p.idPatient = c.idPatient
              WHERE 1 = 1 """
    parametres = []
    sql, parametres = _periode(sql, parametres, debut, fin)
    sql += " GROUP BY c.codeRegion, c.nomRegion ORDER BY nbConsultations DESC"
    lignes = bd.interroger(sql, parametres)
    for ligne in lignes:
        ligne["partHorsDepartement"] = (
            round(100.0 * (ligne["nbHorsDepartement"] or 0)
                  / ligne["nbConsultations"], 1)
            if ligne["nbConsultations"] else 0.0)
    return lignes


# =====================================================================
#  F. CONTROLES DE QUALITE (section G de 05_requetes.sql)
# =====================================================================
#: Les six controles d'integrite, avec le denombrement des anomalies que
#: chacun doit renvoyer a zero. Ils sont decrits ici une seule fois, puis
#: executes ensemble.
CONTROLES = [
    ("Consultations dont le praticien n'était pas affecté au service",
     """SELECT COUNT(*) FROM CONSULTATION c
         WHERE NOT EXISTS (
             SELECT 1 FROM AFFECTATION a
              WHERE a.matricule = c.matricule
                AND a.codeStructure = c.codeStructure
                AND a.codeService = c.codeService
                AND a.dateDebutAffect <= SUBSTR(c.dateHeureConsult, 1, 10)
                AND (a.dateFinAffect IS NULL
                     OR a.dateFinAffect >= SUBSTR(c.dateHeureConsult, 1, 10)))"""),
    ("Consultations avec plus d'un diagnostic principal",
     """SELECT COUNT(*) FROM (
            SELECT idConsultation FROM DIAGNOSTIC
             WHERE typeDiagnostic = 'PRINCIPAL'
             GROUP BY idConsultation HAVING COUNT(*) > 1) AS t1"""),
    ("Affectations qui se chevauchent pour un même praticien",
     """SELECT COUNT(*)
          FROM AFFECTATION a1
               JOIN AFFECTATION a2
                    ON a2.matricule = a1.matricule
                   AND a2.idAffectation > a1.idAffectation
         WHERE a1.dateDebutAffect <= COALESCE(a2.dateFinAffect, '9999-12-31')
           AND a2.dateDebutAffect <= COALESCE(a1.dateFinAffect, '9999-12-31')"""),
    ("Examens réalisés sans interpretation ni date",
     """SELECT COUNT(*) FROM EXAMEN
         WHERE statutExamen = 'REALISE'
           AND (interpretation IS NULL OR dateRealisation IS NULL)"""),
    ("Praticiens sans affectation en cours",
     """SELECT COUNT(*) FROM PRATICIEN pr
         WHERE NOT EXISTS (SELECT 1 FROM AFFECTATION a
                            WHERE a.matricule = pr.matricule
                              AND a.dateFinAffect IS NULL)"""),
    ("Fiches patients en doublon (nom, prénom, date de naissance)",
     """SELECT COUNT(*) FROM (
            SELECT nomPatient FROM PATIENT
             GROUP BY nomPatient, prenomPatient, dateNaissPatient
            HAVING COUNT(*) > 1) AS t2"""),
]


def controles_qualite():
    """
    Les six contrôles qui doivent tous renvoyer zéro. Affiches dans
    l'écran d'administration : c'est la preuve, à la soutenance, que les
    règles tiennent sur les données réelles.

    Les six dénombrements partent en une seule requête : sur une base
    distante, six allers-retours se voient à l'affichage.
    """
    colonnes = ", ".join(f"({sql}) AS c{rang}"
                         for rang, (_, sql) in enumerate(CONTROLES))
    ligne = bd.une_ligne(f"SELECT {colonnes}") or {}
    return [{"libelle": libelle, "anomalies": ligne.get(f"c{rang}", 0)}
            for rang, (libelle, _) in enumerate(CONTROLES)]


#: Ce que contient la base, en langage d'utilisateur.
CONTENU = [
    ("REGION", "Regions"),
    ("DEPARTEMENT", "Departements"),
    ("TYPE_STRUCTURE", "Types de structure"),
    ("STRUCTURE_SANITAIRE", "Structures sanitaires"),
    ("SERVICE", "Services"),
    ("SPECIALITE", "Spécialités médicales"),
    ("PRATICIEN", "Personnel soignant"),
    ("DETENIR", "Spécialités détenues"),
    ("AFFECTATION", "Affectations"),
    ("PATIENT", "Patients"),
    ("CONSULTATION", "Consultations"),
    ("MALADIE", "Maladies référencées"),
    ("DIAGNOSTIC", "Diagnostics poses"),
    ("MEDICAMENT", "Médicaments référencées"),
    ("PRESCRIPTION", "Lignes d'ordonnance"),
    ("TYPE_EXAMEN", "Types d'examen"),
    ("EXAMEN", "Examens demandes"),
    ("PROFIL", "Profils"),
    ("UTILISATEUR", "Comptes utilisateurs"),
]


def volumetrie():
    """Ce que contient la base, pour l'écran d'administration.

    Les dix-neuf dénombrements tiennent dans une seule requête, sous forme
    de sous-requetes scalaires. Avec une base hébergée à distance, chaque
    appel coûte un aller-retour réseau : en grouper dix-neuf en un seul
    fait passer l'affichage de la page de deux secondes a quelques
    centièmes.
    """
    colonnes = ", ".join(
        f"(SELECT COUNT(*) FROM {table}) AS c{rang}"
        for rang, (table, _) in enumerate(CONTENU))
    ligne = bd.une_ligne(f"SELECT {colonnes}") or {}
    return [{"libelle": libelle, "lignes": ligne.get(f"c{rang}", 0)}
            for rang, (_, libelle) in enumerate(CONTENU)]


# =====================================================================
#  G. COMPTES UTILISATEURS
# =====================================================================
def utilisateurs():
    return bd.interroger(
        """SELECT u.idUtilisateur, u.login, u.nomComplet, u.codeProfil,
                  p.libelleProfil, u.codeStructure, u.codeService,
                  u.matricule, u.actif, u.dateCreationCpt, u.derniereConnex,
                  st.nomStructure, s.libelleService
             FROM UTILISATEUR u
                  JOIN PROFIL p ON p.codeProfil = u.codeProfil
                  LEFT JOIN STRUCTURE_SANITAIRE st
                         ON st.codeStructure = u.codeStructure
                  LEFT JOIN SERVICE s ON s.codeStructure = u.codeStructure
                                     AND s.codeService = u.codeService
            ORDER BY p.libelleProfil, u.login""")


def creer_utilisateur(donnees, empreinte):
    bd.executer(
        f"""INSERT INTO UTILISATEUR (login, motDePasseHash, nomComplet,
                codeProfil, codeStructure, codeService, matricule, actif,
                dateCreationCpt)
            VALUES (%s, %s, %s, %s, %s, %s, %s, 1, {bd.maintenant_sql()})""",
        (donnees["login"], empreinte, donnees["nomComplet"],
         donnees["codeProfil"], donnees.get("codeStructure") or None,
         donnees.get("codeService") or None, donnees.get("matricule") or None))
    return bd.dernier_identifiant()


def basculer_activation(id_utilisateur):
    return bd.executer(
        "UPDATE UTILISATEUR SET actif = CASE WHEN actif = 1 THEN 0 ELSE 1 END "
        "WHERE idUtilisateur = %s", (id_utilisateur,))

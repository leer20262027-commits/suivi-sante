-- =====================================================================
--  SuiviSante - Script 05 : bibliotheque de requetes
--
--  A QUI S'ADRESSE CE FICHIER
--  A l'equipe de developpement. Chaque requete porte un numero (R01,
--  R02...), l'ecran ou le besoin metier qu'elle sert, et, pour les plus
--  structurantes, sa traduction en algebre relationnelle.
--  Les requetes R01 a R52 sont celles que l'application execute
--  reellement ou qui servent au pilotage du projet.
--
--  CONVENTIONS
--    :parametre   valeur fournie par l'application (requete preparee).
--                 Ne JAMAIS concatener une valeur dans une requete.
--    Algebre      pi = projection, sigma = restriction, |x| = jointure,
--                 gamma = agregation, rho = renommage.
--
--  NE PAS executer ce fichier d'un seul bloc : il contient en fin de
--  fichier des ordres volontairement refuses (section G) et une
--  transaction annulee. Copier les requetes une par une dans l'onglet
--  SQL de phpMyAdmin.
-- =====================================================================


-- #####################################################################
--  A. REFERENTIELS ET ECRANS DE SAISIE
-- #####################################################################

-- R01  Liste des regions avec leur nombre de departements.
--      Ecran : administration > referentiels.
--      Algebre : gamma[codeRegion; COUNT](DEPARTEMENT |x| REGION)
SELECT r.codeRegion,
       r.nomRegion,
       COUNT(d.codeDepartement) AS nbDepartements
FROM REGION r
     LEFT JOIN DEPARTEMENT d ON d.codeRegion = r.codeRegion
GROUP BY r.codeRegion, r.nomRegion
ORDER BY r.nomRegion;


-- R02  Arborescence de l'offre de soins : structure, type, lieu et
--      structure de reference (auto-jointure sur l'association
--      reflexive RATTACHER).
--      Ecran : administration > structures.
SELECT st.codeStructure,
       st.nomStructure,
       ts.libelleType,
       ts.niveauPyramide,
       dp.nomDepartement,
       rg.nomRegion,
       ref.nomStructure AS structureDeReference
FROM STRUCTURE_SANITAIRE st
     JOIN TYPE_STRUCTURE ts ON ts.codeType = st.codeType
     JOIN DEPARTEMENT    dp ON dp.codeDepartement = st.codeDepartement
     JOIN REGION         rg ON rg.codeRegion = dp.codeRegion
     LEFT JOIN STRUCTURE_SANITAIRE ref ON ref.codeStructure = st.codeStructureRef
ORDER BY rg.nomRegion, ts.niveauPyramide DESC, st.nomStructure;


-- R03  Services d'une structure donnee.
--      Ecran : tous les formulaires qui demandent un service.
SELECT s.codeService, s.libelleService, s.capaciteAccueil
FROM SERVICE s
WHERE s.codeStructure = :codeStructure
ORDER BY s.codeService;


-- R04  Creation d'un patient (le code est calcule par R05).
--      Ecran : accueil > nouveau patient.
INSERT INTO PATIENT (idPatient, nomPatient, prenomPatient, sexePatient,
                     dateNaissPatient, telPatient, adressePatient,
                     dateEnregistrement, codeDepartement)
VALUES (:idPatient, :nomPatient, :prenomPatient, :sexePatient,
        :dateNaissPatient, :telPatient, :adressePatient,
        CURDATE(), :codeDepartement);


-- R05  Prochain identifiant de patient (PAT0000001, PAT0000002...).
--      L'identifiant est "parlant" : il se lit et se dicte au guichet.
SELECT CONCAT('PAT', LPAD(IFNULL(MAX(CAST(SUBSTR(idPatient, 4) AS UNSIGNED)), 0) + 1,
                          7, '0')) AS prochainId
FROM PATIENT;


-- R06  Recherche d'un patient par nom, prenom ou identifiant.
--      Ecran : accueil > rechercher. L'index ix_patient_nom est utilise
--      lorsque la recherche porte sur un debut de nom.
SELECT p.idPatient, p.nomPatient, p.prenomPatient, p.sexePatient,
       p.dateNaissPatient, p.telPatient, p.nomDepartement, p.nomRegion
FROM V_PATIENT_LOCALISE p
WHERE p.nomPatient    LIKE CONCAT(:recherche, '%')
   OR p.prenomPatient LIKE CONCAT(:recherche, '%')
   OR p.idPatient      =    :recherche
ORDER BY p.nomPatient, p.prenomPatient
LIMIT 50;


-- R07  Doublons probables de patients : memes nom, prenom et date de
--      naissance. Controle qualite a l'enregistrement.
--      Algebre : sigma[COUNT > 1](gamma[nom, prenom, naissance; COUNT](PATIENT))
SELECT nomPatient, prenomPatient, dateNaissPatient,
       COUNT(*)                   AS nbFiches,
       GROUP_CONCAT(idPatient SEPARATOR ', ') AS identifiants
FROM PATIENT
GROUP BY nomPatient, prenomPatient, dateNaissPatient
HAVING COUNT(*) > 1
ORDER BY nbFiches DESC;


-- R08  Referentiel des medicaments essentiels, par classe therapeutique.
--      Ecran : praticien > prescrire.
SELECT codeMedicament, dci, nomCommercial, formeGalenique, dosage,
       classeTherap
FROM MEDICAMENT
WHERE medicEssentiel = 1
ORDER BY classeTherap, dci;


-- #####################################################################
--  B. PARCOURS DU PATIENT ET DOSSIER MEDICAL
-- #####################################################################

-- R09  Fiche administrative d'un patient, avec son age calcule.
--      L'age n'est PAS stocke : il se deduit de la date de naissance.
--      C'est l'application directe de la regle RG16.
SELECT p.idPatient, p.nomPatient, p.prenomPatient, p.sexePatient,
       p.dateNaissPatient,
       TIMESTAMPDIFF(YEAR, p.dateNaissPatient, CURDATE()) AS age,
       p.telPatient, p.adressePatient, p.nomDepartement, p.nomRegion,
       p.dateEnregistrement
FROM V_PATIENT_LOCALISE p
WHERE p.idPatient = :idPatient;


-- R10  Historique des consultations d'un patient.
--      Ecran : praticien > dossier du patient.
--      Algebre : pi[date, motif, praticien, structure](
--                  sigma[idPatient = x](V_CONSULTATION_COMPLETE))
SELECT c.idConsultation, c.dateHeureConsult, c.typeConsultation,
       c.motifConsultation, c.temperature,
       c.nomPraticien, c.prenomPraticien, c.libelleService, c.nomStructure
FROM V_CONSULTATION_COMPLETE c
WHERE c.idPatient = :idPatient
ORDER BY c.dateHeureConsult DESC;


-- R11  Detail clinique d'une consultation, avec l'indice de masse
--      corporelle calcule a la volee (autre donnee NON stockee).
SELECT c.idConsultation, c.dateHeureConsult, c.typeConsultation,
       c.motifConsultation, c.temperature, c.poids, c.taille,
       ROUND(c.poids / (c.taille * c.taille), 1) AS imc,
       c.tensionSyst, c.tensionDiast, c.observation, c.coutConsultation,
       c.nomPatient, c.prenomPatient, c.nomPraticien, c.prenomPraticien,
       c.libelleService, c.nomStructure
FROM V_CONSULTATION_COMPLETE c
WHERE c.idConsultation = :idConsultation;


-- R12  Diagnostics poses lors d'une consultation.
SELECT d.codeCIM, m.libelleMaladie, m.chapitreCIM,
       d.typeDiagnostic, d.stadeGravite, m.declarObligatoire
FROM DIAGNOSTIC d
     JOIN MALADIE m ON m.codeCIM = d.codeCIM
WHERE d.idConsultation = :idConsultation
ORDER BY CASE d.typeDiagnostic
             WHEN 'PRINCIPAL'  THEN 1
             WHEN 'SECONDAIRE' THEN 2
             ELSE 3 END;


-- R13  Ordonnance d'une consultation.
--      Ecran : praticien > ordonnance imprimable.
SELECT pr.codeMedicament, m.dci, m.nomCommercial, m.formeGalenique,
       m.dosage, pr.posologie, pr.dureeTraitement, pr.quantitePrescrite
FROM PRESCRIPTION pr
     JOIN MEDICAMENT m ON m.codeMedicament = pr.codeMedicament
WHERE pr.idConsultation = :idConsultation
ORDER BY m.dci;


-- R14  Patients jamais revenus apres leur premiere visite.
--      Utilise une sous-requete correlee avec NOT EXISTS.
SELECT p.idPatient, p.nomPatient, p.prenomPatient, p.nomDepartement
FROM V_PATIENT_LOCALISE p
WHERE EXISTS (SELECT 1 FROM CONSULTATION c
               WHERE c.idPatient = p.idPatient
                 AND c.typeConsultation = 'PREMIERE_VISITE')
  AND NOT EXISTS (SELECT 1 FROM CONSULTATION c
                   WHERE c.idPatient = p.idPatient
                     AND c.typeConsultation = 'SUIVI')
ORDER BY p.nomPatient;


-- #####################################################################
--  C. ACTIVITE ET PILOTAGE
-- #####################################################################

-- R15  Indicateurs de la page d'accueil (une seule requete, plusieurs
--      compteurs). Utilise des sous-requetes scalaires.
SELECT (SELECT COUNT(*) FROM STRUCTURE_SANITAIRE)             AS nbStructures,
       (SELECT COUNT(*) FROM PRATICIEN)                       AS nbPraticiens,
       (SELECT COUNT(*) FROM PATIENT)                         AS nbPatients,
       (SELECT COUNT(*) FROM CONSULTATION)                    AS nbConsultations,
       (SELECT COUNT(*) FROM EXAMEN WHERE statutExamen = 'EN_ATTENTE')
                                                              AS nbExamensEnAttente;


-- R16  Activite par structure sur une periode.
--      Ecran : responsable > statistiques.
SELECT c.nomStructure, c.libelleType, c.nomRegion,
       COUNT(*)                        AS nbConsultations,
       COUNT(DISTINCT c.idPatient)     AS nbPatients,
       ROUND(AVG(c.coutConsultation))  AS coutMoyen,
       SUM(c.coutConsultation)         AS recette
FROM V_CONSULTATION_COMPLETE c
WHERE c.dateHeureConsult BETWEEN :dateDebut AND :dateFin
GROUP BY c.codeStructure, c.nomStructure, c.libelleType, c.nomRegion
HAVING COUNT(*) > 0
ORDER BY nbConsultations DESC;


-- R17  Evolution mensuelle du nombre de consultations.
--      Alimente le graphique en barres du tableau de bord.
SELECT DATE_FORMAT(c.dateHeureConsult, '%Y-%m') AS mois,
       COUNT(*)                                 AS nbConsultations,
       SUM(CASE WHEN c.typeConsultation = 'URGENCE' THEN 1 ELSE 0 END)
                                                AS dontUrgences
FROM CONSULTATION c
GROUP BY DATE_FORMAT(c.dateHeureConsult, '%Y-%m')
ORDER BY mois;


-- R18  Charge de travail par praticien : nombre de consultations,
--      patients distincts et duree moyenne entre deux consultations.
SELECT pr.matricule, pr.nomPraticien, pr.prenomPraticien, pr.categoriePrat,
       COUNT(c.idConsultation)     AS nbConsultations,
       COUNT(DISTINCT c.idPatient) AS nbPatients
FROM PRATICIEN pr
     LEFT JOIN CONSULTATION c ON c.matricule = pr.matricule
GROUP BY pr.matricule, pr.nomPraticien, pr.prenomPraticien, pr.categoriePrat
ORDER BY nbConsultations DESC;


-- R19  Structures sans aucune consultation enregistree.
--      Jointure externe + test de nullite : typique du controle de
--      couverture.
--      Algebre : sigma[nbConsultations = 0](V_ACTIVITE_STRUCTURE)
SELECT v.codeStructure, v.nomStructure, v.libelleType, v.nomRegion
FROM V_ACTIVITE_STRUCTURE v
WHERE v.nbConsultations = 0
ORDER BY v.nomRegion, v.nomStructure;


-- R20  Repartition des consultations par jour de la semaine et par
--      tranche horaire : sert a dimensionner les equipes.
SELECT DAYOFWEEK(c.dateHeureConsult) AS jourSemaine,
       HOUR(c.dateHeureConsult)      AS heure,
       COUNT(*)                      AS nbConsultations
FROM CONSULTATION c
GROUP BY DAYOFWEEK(c.dateHeureConsult), HOUR(c.dateHeureConsult)
ORDER BY jourSemaine, heure;


-- #####################################################################
--  D. EPIDEMIOLOGIE ET STATISTIQUES
-- #####################################################################

-- R21  Les dix premieres causes de consultation (diagnostics
--      principaux), toutes structures confondues.
--      C'est le tableau que tout rapport sanitaire ouvre.
SELECT m.codeCIM, m.libelleMaladie, m.chapitreCIM,
       COUNT(*) AS nbCas,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM DIAGNOSTIC
                                  WHERE typeDiagnostic = 'PRINCIPAL'), 2)
            AS partPourcent
FROM DIAGNOSTIC d
     JOIN MALADIE m ON m.codeCIM = d.codeCIM
WHERE d.typeDiagnostic = 'PRINCIPAL'
GROUP BY m.codeCIM, m.libelleMaladie, m.chapitreCIM
ORDER BY nbCas DESC
LIMIT 10;


-- R22  Morbidite par region : la vue V_MORBIDITE_MENSUELLE fait le
--      travail de jointure, la requete ne fait plus que trier.
SELECT v.nomRegion, v.libelleMaladie, SUM(v.nbCas) AS nbCas
FROM V_MORBIDITE_MENSUELLE v
WHERE v.moisConsult BETWEEN :moisDebut AND :moisFin
GROUP BY v.nomRegion, v.codeCIM, v.libelleMaladie
ORDER BY v.nomRegion, nbCas DESC;


-- R23  Premiere cause de consultation DANS CHAQUE region.
--      Fonction de fenetrage : un classement par region, puis on garde
--      le rang 1. Sans fenetrage il faudrait une sous-requete correlee.
SELECT nomRegion, libelleMaladie, nbCas
FROM (SELECT v.nomRegion, v.libelleMaladie, SUM(v.nbCas) AS nbCas,
             RANK() OVER (PARTITION BY v.nomRegion ORDER BY SUM(v.nbCas) DESC)
                  AS rang
      FROM V_MORBIDITE_MENSUELLE v
      GROUP BY v.nomRegion, v.codeCIM, v.libelleMaladie) AS classement
WHERE rang = 1
ORDER BY nbCas DESC;


-- R24  Taux de positivite du test de diagnostic rapide du paludisme,
--      par mois. Ce calcul n'est possible que parce que la colonne
--      interpretation prend ses valeurs dans une LISTE FERMEE : avec un
--      texte libre, aucun taux n'aurait ete calculable.
SELECT DATE_FORMAT(e.dateRealisation, '%Y-%m')                  AS mois,
       COUNT(*)                                                 AS nbTests,
       SUM(CASE WHEN e.interpretation = 'POSITIF' THEN 1 ELSE 0 END)
                                                                AS nbPositifs,
       ROUND(100.0 * SUM(CASE WHEN e.interpretation = 'POSITIF' THEN 1 ELSE 0 END)
             / COUNT(*), 1)                                     AS tauxPositivite
FROM EXAMEN e
WHERE e.codeExamen = 'EXA001'
  AND e.statutExamen = 'REALISE'
GROUP BY DATE_FORMAT(e.dateRealisation, '%Y-%m')
ORDER BY mois;


-- R25  Repartition des diagnostics principaux par sexe et par tranche
--      d'age. Les tranches sont celles des rapports sanitaires :
--      moins de 5 ans, 5-14, 15-49, 50 et plus.
SELECT CASE
         WHEN TIMESTAMPDIFF(YEAR, c.dateNaissPatient, c.dateHeureConsult) < 5  THEN '00-04 ans'
         WHEN TIMESTAMPDIFF(YEAR, c.dateNaissPatient, c.dateHeureConsult) < 15 THEN '05-14 ans'
         WHEN TIMESTAMPDIFF(YEAR, c.dateNaissPatient, c.dateHeureConsult) < 50 THEN '15-49 ans'
         ELSE '50 ans et plus'
       END                               AS trancheAge,
       c.sexePatient,
       m.libelleMaladie,
       COUNT(*)                          AS nbCas
FROM DIAGNOSTIC d
     JOIN V_CONSULTATION_COMPLETE c ON c.idConsultation = d.idConsultation
     JOIN MALADIE m ON m.codeCIM = d.codeCIM
WHERE d.typeDiagnostic = 'PRINCIPAL'
GROUP BY trancheAge, c.sexePatient, m.codeCIM, m.libelleMaladie
ORDER BY trancheAge, nbCas DESC;


-- R26  Maladies a declaration obligatoire detectees sur les 30 derniers
--      jours : c'est l'alerte sanitaire du tableau de bord.
SELECT m.codeCIM, m.libelleMaladie, c.nomRegion, c.nomStructure,
       COUNT(*) AS nbCas, MAX(c.dateHeureConsult) AS dernierCas
FROM DIAGNOSTIC d
     JOIN MALADIE m ON m.codeCIM = d.codeCIM
     JOIN V_CONSULTATION_COMPLETE c ON c.idConsultation = d.idConsultation
WHERE m.declarObligatoire = 1
  AND c.dateHeureConsult >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
GROUP BY m.codeCIM, m.libelleMaladie, c.nomRegion, c.nomStructure
ORDER BY nbCas DESC;


-- R27  Part des consultations realisees hors du departement de
--      residence du patient : mesure du recours aux soins exterieurs.
SELECT c.nomRegion AS regionStructure,
       COUNT(*)    AS nbConsultations,
       SUM(CASE WHEN c.codeDepartement <> p.codeDepartement THEN 1 ELSE 0 END)
                   AS nbHorsDepartement,
       ROUND(100.0 * SUM(CASE WHEN c.codeDepartement <> p.codeDepartement
                              THEN 1 ELSE 0 END) / COUNT(*), 1)
                   AS partHorsDepartement
FROM V_CONSULTATION_COMPLETE c
     JOIN PATIENT p ON p.idPatient = c.idPatient
GROUP BY c.codeRegion, c.nomRegion
ORDER BY partHorsDepartement DESC;


-- R28  Comorbidites : couples de maladies diagnostiquees ensemble.
--      Auto-jointure de DIAGNOSTIC sur la meme consultation, avec
--      d1.codeCIM < d2.codeCIM pour ne compter chaque paire qu'une fois.
SELECT m1.libelleMaladie AS maladie1,
       m2.libelleMaladie AS maladie2,
       COUNT(*)          AS nbConsultations
FROM DIAGNOSTIC d1
     JOIN DIAGNOSTIC d2 ON d2.idConsultation = d1.idConsultation
                       AND d1.codeCIM < d2.codeCIM
     JOIN MALADIE m1 ON m1.codeCIM = d1.codeCIM
     JOIN MALADIE m2 ON m2.codeCIM = d2.codeCIM
GROUP BY m1.codeCIM, m1.libelleMaladie, m2.codeCIM, m2.libelleMaladie
HAVING COUNT(*) >= 3
ORDER BY nbConsultations DESC
LIMIT 20;


-- #####################################################################
--  E. PHARMACIE ET LABORATOIRE
-- #####################################################################

-- R29  Medicaments les plus prescrits, avec les quantites cumulees.
--      Base de l'estimation des besoins en approvisionnement.
SELECT m.codeMedicament, m.dci, m.formeGalenique, m.classeTherap,
       COUNT(*)                     AS nbPrescriptions,
       SUM(p.quantitePrescrite)     AS quantiteTotale,
       ROUND(AVG(p.dureeTraitement), 1) AS dureeMoyenne
FROM PRESCRIPTION p
     JOIN MEDICAMENT m ON m.codeMedicament = p.codeMedicament
GROUP BY m.codeMedicament, m.dci, m.formeGalenique, m.classeTherap
ORDER BY nbPrescriptions DESC;


-- R30  Medicaments du referentiel jamais prescrits.
--      Algebre : MEDICAMENT - pi[codeMedicament](PRESCRIPTION)
SELECT m.codeMedicament, m.dci, m.classeTherap, m.medicEssentiel
FROM MEDICAMENT m
WHERE m.codeMedicament NOT IN (SELECT p.codeMedicament FROM PRESCRIPTION p)
ORDER BY m.dci;


-- R31  File d'attente du laboratoire d'une structure.
--      Ecran : laboratoire > examens a saisir.
SELECT e.idConsultation, e.codeExamen, e.libelleExamen, e.categorieExamen,
       e.uniteMesure, e.dateHeureConsult,
       e.idPatient, e.nomPatient, e.prenomPatient, e.sexePatient
FROM V_EXAMEN_DETAIL e
WHERE e.statutExamen = 'EN_ATTENTE'
  AND e.codeStructure = :codeStructure
ORDER BY e.dateHeureConsult;


-- R32  Saisie d'un resultat d'examen.
--      Ecran : laboratoire > saisir un resultat.
UPDATE EXAMEN
SET statutExamen    = 'REALISE',
    dateRealisation = NOW(),
    valeurResultat  = :valeurResultat,
    interpretation  = :interpretation,
    matriculeLabo   = :matriculeLabo
WHERE idConsultation = :idConsultation
  AND codeExamen     = :codeExamen;


-- R33  Delai moyen entre la demande d'un examen et sa realisation,
--      par categorie d'examen et par structure.
SELECT e.codeStructure, e.categorieExamen,
       COUNT(*) AS nbExamens,
       ROUND(AVG(TIMESTAMPDIFF(HOUR, e.dateHeureConsult, e.dateRealisation)), 1)
            AS delaiMoyenHeures
FROM V_EXAMEN_DETAIL e
WHERE e.statutExamen = 'REALISE'
GROUP BY e.codeStructure, e.categorieExamen
ORDER BY delaiMoyenHeures DESC;


-- R34  Cout total des examens par structure (tarif du referentiel
--      multiplie par le nombre d'examens realises).
SELECT e.codeStructure, SUM(e.tarifExamen) AS montantExamens,
       COUNT(*) AS nbExamens
FROM V_EXAMEN_DETAIL e
WHERE e.statutExamen = 'REALISE'
GROUP BY e.codeStructure
ORDER BY montantExamens DESC;


-- #####################################################################
--  F. PERSONNEL ET AFFECTATIONS
-- #####################################################################

-- R35  Trombinoscope d'un service : qui y exerce aujourd'hui.
SELECT a.matricule, a.nomPraticien, a.prenomPraticien, a.categoriePrat,
       a.dateDebutAffect
FROM V_AFFECTATION_COURANTE a
WHERE a.codeStructure = :codeStructure
  AND a.codeService   = :codeService
ORDER BY a.categoriePrat, a.nomPraticien;


-- R36  Historique complet des affectations d'un praticien.
--      Ecran : administration > fiche praticien.
SELECT a.idAffectation, st.nomStructure, s.libelleService,
       a.dateDebutAffect, a.dateFinAffect,
       CASE WHEN a.dateFinAffect IS NULL THEN 'En cours' ELSE 'Terminee' END
            AS etat
FROM AFFECTATION a
     JOIN SERVICE s ON s.codeStructure = a.codeStructure
                   AND s.codeService   = a.codeService
     JOIN STRUCTURE_SANITAIRE st ON st.codeStructure = a.codeStructure
WHERE a.matricule = :matricule
ORDER BY a.dateDebutAffect DESC;


-- R37  Specialites detenues par chaque praticien, regroupees sur une
--      ligne.
SELECT pr.matricule, pr.nomPraticien, pr.prenomPraticien,
       GROUP_CONCAT(sp.libelleSpecialite SEPARATOR ' / ') AS specialites
FROM PRATICIEN pr
     LEFT JOIN DETENIR    de ON de.matricule      = pr.matricule
     LEFT JOIN SPECIALITE sp ON sp.codeSpecialite = de.codeSpecialite
GROUP BY pr.matricule, pr.nomPraticien, pr.prenomPraticien
ORDER BY pr.nomPraticien;


-- R38  Praticiens sans aucune affectation en cours : anomalie de
--      gestion a corriger.
SELECT pr.matricule, pr.nomPraticien, pr.prenomPraticien, pr.categoriePrat
FROM PRATICIEN pr
WHERE NOT EXISTS (SELECT 1 FROM AFFECTATION a
                   WHERE a.matricule = pr.matricule
                     AND a.dateFinAffect IS NULL);


-- R39  Cloture d'une affectation puis ouverture de la nouvelle :
--      les deux ordres doivent reussir ou echouer ENSEMBLE, d'ou la
--      transaction.
START TRANSACTION;

UPDATE AFFECTATION
SET dateFinAffect = :dateVeille
WHERE matricule = :matricule
  AND dateFinAffect IS NULL;

INSERT INTO AFFECTATION (matricule, codeStructure, codeService,
                         dateDebutAffect, dateFinAffect)
VALUES (:matricule, :codeStructure, :codeService, :dateDebut, NULL);

COMMIT;
-- En cas d'erreur entre les deux ordres : ROLLBACK;


-- #####################################################################
--  G. CONTROLES DE QUALITE ET D'INTEGRITE
-- #####################################################################

-- R40  RG19 - Consultations realisees par un praticien qui n'etait pas
--      affecte au service ce jour-la. Doit renvoyer ZERO ligne.
--      C'est le controle que le declencheur empeche a la source, et que
--      l'on relance apres tout import de donnees.
SELECT c.idConsultation, c.matricule, c.codeStructure, c.codeService,
       c.dateHeureConsult
FROM CONSULTATION c
WHERE NOT EXISTS (
        SELECT 1 FROM AFFECTATION a
         WHERE a.matricule     = c.matricule
           AND a.codeStructure = c.codeStructure
           AND a.codeService   = c.codeService
           AND a.dateDebutAffect <= DATE(c.dateHeureConsult)
           AND (a.dateFinAffect IS NULL
                OR a.dateFinAffect >= DATE(c.dateHeureConsult)));


-- R41  RG12 - Consultations ayant plus d'un diagnostic principal.
--      Doit renvoyer ZERO ligne : l'index unique sur la colonne generee
--      estPrincipal l'interdit a la source.
SELECT d.idConsultation, COUNT(*) AS nbPrincipaux
FROM DIAGNOSTIC d
WHERE d.typeDiagnostic = 'PRINCIPAL'
GROUP BY d.idConsultation
HAVING COUNT(*) > 1;


-- R42  RG07 - Affectations qui se chevauchent pour un meme praticien.
--      Doit renvoyer ZERO ligne.
SELECT a1.matricule, a1.idAffectation, a2.idAffectation,
       a1.dateDebutAffect, a1.dateFinAffect,
       a2.dateDebutAffect, a2.dateFinAffect
FROM AFFECTATION a1
     JOIN AFFECTATION a2 ON a2.matricule = a1.matricule
                        AND a2.idAffectation > a1.idAffectation
WHERE a1.dateDebutAffect <= IFNULL(a2.dateFinAffect, '9999-12-31')
  AND a2.dateDebutAffect <= IFNULL(a1.dateFinAffect, '9999-12-31');


-- R43  Examens declares realises mais sans interpretation.
--      Doit renvoyer ZERO ligne (contrainte ck_examen_coherence).
SELECT idConsultation, codeExamen, statutExamen, dateRealisation
FROM EXAMEN
WHERE statutExamen = 'REALISE'
  AND (interpretation IS NULL OR dateRealisation IS NULL);


-- R44  Consultations sans aucun diagnostic : ce n'est pas une erreur
--      (une visite de prevention peut n'en avoir aucun), mais le taux
--      doit rester faible. On le surveille.
SELECT COUNT(*) AS nbSansDiagnostic,
       (SELECT COUNT(*) FROM CONSULTATION) AS nbTotal,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM CONSULTATION), 1)
            AS partPourcent
FROM CONSULTATION c
WHERE NOT EXISTS (SELECT 1 FROM DIAGNOSTIC d
                   WHERE d.idConsultation = c.idConsultation);


-- R45  Verification de l'integrite referentielle declaree : liste des
--      cles etrangeres de la base et de leur regle de suppression.
SELECT kcu.TABLE_NAME, kcu.CONSTRAINT_NAME, kcu.COLUMN_NAME,
       kcu.REFERENCED_TABLE_NAME, rc.DELETE_RULE, rc.UPDATE_RULE
FROM information_schema.KEY_COLUMN_USAGE kcu
     JOIN information_schema.REFERENTIAL_CONSTRAINTS rc
          ON rc.CONSTRAINT_NAME   = kcu.CONSTRAINT_NAME
         AND rc.CONSTRAINT_SCHEMA = kcu.TABLE_SCHEMA
WHERE kcu.TABLE_SCHEMA = DATABASE()
  AND kcu.REFERENCED_TABLE_NAME IS NOT NULL
ORDER BY kcu.TABLE_NAME, kcu.CONSTRAINT_NAME;


-- #####################################################################
--  H. ORDRES VOLONTAIREMENT REFUSES (demonstration a la soutenance)
--     Chacun de ces trois ordres DOIT echouer. C'est la preuve que les
--     contraintes vivent dans la base, et pas seulement dans le code.
-- #####################################################################

-- R46  Integrite referentielle : supprimer un patient qui a des
--      consultations. Attendu : erreur #1451 (RESTRICT) - RG17.
-- DELETE FROM PATIENT WHERE idPatient = 'PAT0000001';

-- R47  Integrite de domaine : une temperature impossible.
--      Attendu : erreur #3819 (CHECK ck_consultation_temperature).
-- UPDATE CONSULTATION SET temperature = 52.0
--  WHERE idConsultation = 'CON000000001';

-- R48  Integrite de cle : deux diagnostics principaux.
--      Attendu : erreur #1062 (doublon sur uq_diagnostic_principal).
-- INSERT INTO DIAGNOSTIC (idConsultation, codeCIM, typeDiagnostic, stadeGravite)
-- SELECT idConsultation, 'I10', 'PRINCIPAL', 'SIMPLE'
--   FROM DIAGNOSTIC WHERE typeDiagnostic = 'PRINCIPAL' LIMIT 1;

-- R49  Transaction annulee : on modifie, on verifie, on annule.
-- START TRANSACTION;
-- UPDATE CONSULTATION SET coutConsultation = 99999
--  WHERE idConsultation = 'CON000000001';
-- SELECT coutConsultation FROM CONSULTATION WHERE idConsultation = 'CON000000001';
-- ROLLBACK;
-- SELECT coutConsultation FROM CONSULTATION WHERE idConsultation = 'CON000000001';
-- -- la valeur initiale est revenue


-- #####################################################################
--  I. PERFORMANCE
-- #####################################################################

-- R50  Plan d'execution d'une requete frequente : verifier que l'index
--      ix_consultation_patient est bien utilise (colonne "key").
EXPLAIN SELECT * FROM CONSULTATION WHERE idPatient = 'PAT0000001';


-- R51  Index de la base, avec leur cardinalite.
SELECT TABLE_NAME, INDEX_NAME, GROUP_CONCAT(COLUMN_NAME ORDER BY SEQ_IN_INDEX) AS colonnes,
       NON_UNIQUE
FROM information_schema.STATISTICS
WHERE TABLE_SCHEMA = DATABASE()
GROUP BY TABLE_NAME, INDEX_NAME, NON_UNIQUE
ORDER BY TABLE_NAME, INDEX_NAME;


-- R52  Volumetrie des tables : a joindre au rapport.
SELECT TABLE_NAME, TABLE_ROWS,
       ROUND((DATA_LENGTH + INDEX_LENGTH) / 1024) AS tailleKo
FROM information_schema.TABLES
WHERE TABLE_SCHEMA = DATABASE() AND TABLE_TYPE = 'BASE TABLE'
ORDER BY TABLE_ROWS DESC;

-- =====================================================================
--  Fin du script 05.
-- =====================================================================

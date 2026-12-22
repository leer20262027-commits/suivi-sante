-- =====================================================================
--  SuiviSante - Script 03 : vues
--
--  Les vues assurent l'INDEPENDANCE LOGIQUE : l'application et les
--  requetes statistiques s'appuient sur elles, de sorte qu'une
--  evolution du schema physique ne casse pas tout le code appelant.
--  Elles servent aussi de brique de securite : un profil "responsable"
--  peut recevoir le droit de lire V_ACTIVITE_STRUCTURE sans jamais
--  acceder a la table PATIENT.
--
--  Ces vues n'utilisent volontairement aucune fonction de date
--  specifique a MySQL : le mois est extrait avec SUBSTR, ce qui les
--  rend lisibles et portables.
-- =====================================================================

DROP VIEW IF EXISTS V_CONSULTATION_COMPLETE;
DROP VIEW IF EXISTS V_PATIENT_LOCALISE;
DROP VIEW IF EXISTS V_AFFECTATION_COURANTE;
DROP VIEW IF EXISTS V_MORBIDITE_MENSUELLE;
DROP VIEW IF EXISTS V_ACTIVITE_STRUCTURE;
DROP VIEW IF EXISTS V_EXAMEN_DETAIL;


-- ---------------------------------------------------------------------
-- V1. V_PATIENT_LOCALISE
--     Le patient avec sa chaine geographique complete. Evite de repeter
--     la double jointure PATIENT -> DEPARTEMENT -> REGION partout.
-- ---------------------------------------------------------------------
CREATE VIEW V_PATIENT_LOCALISE AS
SELECT p.idPatient,
       p.nomPatient,
       p.prenomPatient,
       p.sexePatient,
       p.dateNaissPatient,
       p.telPatient,
       p.adressePatient,
       p.dateEnregistrement,
       d.codeDepartement,
       d.nomDepartement,
       r.codeRegion,
       r.nomRegion
FROM PATIENT p
     JOIN DEPARTEMENT d ON d.codeDepartement = p.codeDepartement
     JOIN REGION      r ON r.codeRegion      = d.codeRegion;


-- ---------------------------------------------------------------------
-- V2. V_CONSULTATION_COMPLETE
--     Vue centrale de l'application : une consultation avec son patient,
--     son praticien et son lieu de realisation deduit du service.
-- ---------------------------------------------------------------------
CREATE VIEW V_CONSULTATION_COMPLETE AS
SELECT c.idConsultation,
       c.dateHeureConsult,
       SUBSTR(c.dateHeureConsult, 1, 7)  AS moisConsult,
       SUBSTR(c.dateHeureConsult, 1, 4)  AS anneeConsult,
       c.typeConsultation,
       c.motifConsultation,
       c.temperature,
       c.poids,
       c.taille,
       c.tensionSyst,
       c.tensionDiast,
       c.observation,
       c.coutConsultation,
       p.idPatient,
       p.nomPatient,
       p.prenomPatient,
       p.sexePatient,
       p.dateNaissPatient,
       pr.matricule,
       pr.nomPraticien,
       pr.prenomPraticien,
       pr.categoriePrat,
       s.codeStructure,
       s.codeService,
       s.libelleService,
       st.nomStructure,
       ts.libelleType,
       dp.codeDepartement,
       dp.nomDepartement,
       rg.codeRegion,
       rg.nomRegion
FROM CONSULTATION c
     JOIN PATIENT             p  ON p.idPatient      = c.idPatient
     JOIN PRATICIEN           pr ON pr.matricule     = c.matricule
     JOIN SERVICE             s  ON s.codeStructure  = c.codeStructure
                                AND s.codeService    = c.codeService
     JOIN STRUCTURE_SANITAIRE st ON st.codeStructure = s.codeStructure
     JOIN TYPE_STRUCTURE      ts ON ts.codeType      = st.codeType
     JOIN DEPARTEMENT         dp ON dp.codeDepartement = st.codeDepartement
     JOIN REGION              rg ON rg.codeRegion      = dp.codeRegion;


-- ---------------------------------------------------------------------
-- V3. V_AFFECTATION_COURANTE
--     Affectation en cours de chaque praticien (dateFinAffect NULL).
--     C'est elle qui permet de verifier la RG19 : le praticien d'une
--     consultation doit etre affecte au service concerne.
-- ---------------------------------------------------------------------
CREATE VIEW V_AFFECTATION_COURANTE AS
SELECT a.idAffectation,
       a.matricule,
       pr.nomPraticien,
       pr.prenomPraticien,
       pr.categoriePrat,
       a.codeStructure,
       a.codeService,
       s.libelleService,
       st.nomStructure,
       a.dateDebutAffect
FROM AFFECTATION a
     JOIN PRATICIEN           pr ON pr.matricule     = a.matricule
     JOIN SERVICE             s  ON s.codeStructure  = a.codeStructure
                                AND s.codeService    = a.codeService
     JOIN STRUCTURE_SANITAIRE st ON st.codeStructure = a.codeStructure
WHERE a.dateFinAffect IS NULL;


-- ---------------------------------------------------------------------
-- V4. V_MORBIDITE_MENSUELLE
--     Diagnostics principaux agreges par mois, region et maladie.
--     Brique de base des tableaux de morbidite.
-- ---------------------------------------------------------------------
CREATE VIEW V_MORBIDITE_MENSUELLE AS
SELECT SUBSTR(c.dateHeureConsult, 1, 7) AS moisConsult,
       rg.codeRegion,
       rg.nomRegion,
       m.codeCIM,
       m.libelleMaladie,
       m.chapitreCIM,
       m.declarObligatoire,
       COUNT(*) AS nbCas
FROM DIAGNOSTIC d
     JOIN CONSULTATION        c  ON c.idConsultation  = d.idConsultation
     JOIN MALADIE             m  ON m.codeCIM         = d.codeCIM
     JOIN STRUCTURE_SANITAIRE st ON st.codeStructure  = c.codeStructure
     JOIN DEPARTEMENT         dp ON dp.codeDepartement = st.codeDepartement
     JOIN REGION              rg ON rg.codeRegion      = dp.codeRegion
WHERE d.typeDiagnostic = 'PRINCIPAL'
GROUP BY SUBSTR(c.dateHeureConsult, 1, 7), rg.codeRegion, rg.nomRegion,
         m.codeCIM, m.libelleMaladie, m.chapitreCIM, m.declarObligatoire;


-- ---------------------------------------------------------------------
-- V5. V_ACTIVITE_STRUCTURE
--     Activite agregee par structure : aucune donnee nominative, donc
--     diffusable au profil "responsable sanitaire".
-- ---------------------------------------------------------------------
CREATE VIEW V_ACTIVITE_STRUCTURE AS
SELECT st.codeStructure,
       st.nomStructure,
       ts.libelleType,
       dp.nomDepartement,
       rg.nomRegion,
       COUNT(c.idConsultation)              AS nbConsultations,
       COUNT(DISTINCT c.idPatient)          AS nbPatients,
       COUNT(DISTINCT c.matricule)          AS nbPraticiensActifs,
       SUM(c.coutConsultation)              AS recetteConsultations
FROM STRUCTURE_SANITAIRE st
     JOIN TYPE_STRUCTURE ts ON ts.codeType = st.codeType
     JOIN DEPARTEMENT    dp ON dp.codeDepartement = st.codeDepartement
     JOIN REGION         rg ON rg.codeRegion      = dp.codeRegion
     LEFT JOIN CONSULTATION c ON c.codeStructure  = st.codeStructure
GROUP BY st.codeStructure, st.nomStructure, ts.libelleType,
         dp.nomDepartement, rg.nomRegion;


-- ---------------------------------------------------------------------
-- V6. V_EXAMEN_DETAIL
--     File d'attente et resultats du laboratoire.
-- ---------------------------------------------------------------------
CREATE VIEW V_EXAMEN_DETAIL AS
SELECT e.idConsultation,
       e.codeExamen,
       te.libelleExamen,
       te.categorieExamen,
       te.uniteMesure,
       te.tarifExamen,
       e.statutExamen,
       e.dateRealisation,
       e.valeurResultat,
       e.interpretation,
       e.matriculeLabo,
       c.dateHeureConsult,
       c.codeStructure,
       c.codeService,
       p.idPatient,
       p.nomPatient,
       p.prenomPatient,
       p.sexePatient,
       p.dateNaissPatient
FROM EXAMEN e
     JOIN TYPE_EXAMEN  te ON te.codeExamen     = e.codeExamen
     JOIN CONSULTATION c  ON c.idConsultation  = e.idConsultation
     JOIN PATIENT      p  ON p.idPatient       = c.idPatient;

-- =====================================================================
--  Fin du script 03. Controle :
--    SELECT TABLE_NAME FROM information_schema.VIEWS
--    WHERE TABLE_SCHEMA = DATABASE();
--  6 vues doivent apparaitre.
-- =====================================================================

-- =====================================================================
--  SuiviSante - Base de donnees de suivi des consultations et des
--  patients dans les structures de sante
--  ENSAE Senegal - ISE 2e annee - Bases de donnees 01 - B. D. DIACK
--
--  Script 01 : creation du schema relationnel (DDL)
--  SGBD cible : MySQL 8.x  (teste sur FreeDB / phpMyAdmin)
--
--  Ordre de creation : les referentiels d'abord, puis les tables qui
--  les referencent. L'ordre de suppression est exactement l'inverse.
-- =====================================================================

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

DROP TABLE IF EXISTS UTILISATEUR;
DROP TABLE IF EXISTS PROFIL;
DROP TABLE IF EXISTS EXAMEN;
DROP TABLE IF EXISTS PRESCRIPTION;
DROP TABLE IF EXISTS DIAGNOSTIC;
DROP TABLE IF EXISTS CONSULTATION;
DROP TABLE IF EXISTS AFFECTATION;
DROP TABLE IF EXISTS DETENIR;
DROP TABLE IF EXISTS PATIENT;
DROP TABLE IF EXISTS PRATICIEN;
DROP TABLE IF EXISTS SPECIALITE;
DROP TABLE IF EXISTS TYPE_EXAMEN;
DROP TABLE IF EXISTS MEDICAMENT;
DROP TABLE IF EXISTS MALADIE;
DROP TABLE IF EXISTS SERVICE;
DROP TABLE IF EXISTS STRUCTURE_SANITAIRE;
DROP TABLE IF EXISTS TYPE_STRUCTURE;
DROP TABLE IF EXISTS DEPARTEMENT;
DROP TABLE IF EXISTS REGION;

SET FOREIGN_KEY_CHECKS = 1;


-- ---------------------------------------------------------------------
-- 1. REGION  (referentiel geographique)
--    DF : codeRegion -> nomRegion
-- ---------------------------------------------------------------------
CREATE TABLE REGION (
    codeRegion  CHAR(2)      NOT NULL,
    nomRegion   VARCHAR(50)  NOT NULL,
    CONSTRAINT pk_region  PRIMARY KEY (codeRegion),
    CONSTRAINT uq_region_nom UNIQUE (nomRegion)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- ---------------------------------------------------------------------
-- 2. DEPARTEMENT
--    Issu de l'association CONTENIR : REGION (1,n) - DEPARTEMENT (1,1).
--    Cardinalite maximale 1 cote departement => migration de la cle.
--    Cardinalite minimale 1 => cle etrangere NOT NULL.
-- ---------------------------------------------------------------------
CREATE TABLE DEPARTEMENT (
    codeDepartement  CHAR(4)      NOT NULL,
    nomDepartement   VARCHAR(50)  NOT NULL,
    codeRegion       CHAR(2)      NOT NULL,
    CONSTRAINT pk_departement PRIMARY KEY (codeDepartement),
    CONSTRAINT fk_departement_region
        FOREIGN KEY (codeRegion) REFERENCES REGION (codeRegion)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX ix_departement_region ON DEPARTEMENT (codeRegion);


-- ---------------------------------------------------------------------
-- 3. TYPE_STRUCTURE  (referentiel : pyramide sanitaire)
-- ---------------------------------------------------------------------
CREATE TABLE TYPE_STRUCTURE (
    codeType        CHAR(3)      NOT NULL,
    libelleType     VARCHAR(40)  NOT NULL,
    niveauPyramide  SMALLINT     NOT NULL,
    CONSTRAINT pk_type_structure PRIMARY KEY (codeType),
    CONSTRAINT uq_type_libelle   UNIQUE (libelleType),
    CONSTRAINT ck_type_niveau    CHECK (niveauPyramide BETWEEN 1 AND 3)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- ---------------------------------------------------------------------
-- 4. STRUCTURE_SANITAIRE
--    Trois cles etrangeres :
--      - codeDepartement  (association SITUER,    1,1 -> NOT NULL)
--      - codeType         (association CLASSER,   1,1 -> NOT NULL)
--      - codeStructureRef (association reflexive RATTACHER, 0,1 -> NULL)
-- ---------------------------------------------------------------------
CREATE TABLE STRUCTURE_SANITAIRE (
    codeStructure     CHAR(6)        NOT NULL,
    nomStructure      VARCHAR(80)    NOT NULL,
    adresseStructure  VARCHAR(120)   NULL,
    telStructure      VARCHAR(20)    NULL,
    statutJuridique   VARCHAR(20)    NOT NULL DEFAULT 'PUBLIC',
    dateOuverture     DATE           NULL,
    latitude          DECIMAL(9,6)   NULL,
    longitude         DECIMAL(9,6)   NULL,
    codeDepartement   CHAR(4)        NOT NULL,
    codeType          CHAR(3)        NOT NULL,
    codeStructureRef  CHAR(6)        NULL,
    CONSTRAINT pk_structure PRIMARY KEY (codeStructure),
    CONSTRAINT ck_structure_statut
        CHECK (statutJuridique IN ('PUBLIC','PRIVE','CONFESSIONNEL')),
    CONSTRAINT ck_structure_latitude
        CHECK (latitude IS NULL OR latitude BETWEEN -90 AND 90),
    CONSTRAINT ck_structure_longitude
        CHECK (longitude IS NULL OR longitude BETWEEN -180 AND 180),
    -- RG04 : une structure ne peut pas etre sa propre structure de reference.
    -- Cette regle NE PEUT PAS s'ecrire ici en contrainte CHECK : MySQL 8
    -- interdit qu'une colonne soumise a une action referentielle
    -- (ici ON DELETE SET NULL sur codeStructureRef) figure dans un CHECK.
    -- L'erreur renvoyee serait :
    --   #3823 - Column 'codeStructureRef' cannot be used in a check
    --   constraint 'ck_structure_ref_differente': needed in a foreign key
    --   constraint 'fk_structure_reference' referential action.
    -- La regle est donc portee par le declencheur
    -- trg_structure_avant_insert de sql/04_declencheurs.sql, et verifiee
    -- par l'application.
    CONSTRAINT fk_structure_departement
        FOREIGN KEY (codeDepartement) REFERENCES DEPARTEMENT (codeDepartement)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_structure_type
        FOREIGN KEY (codeType) REFERENCES TYPE_STRUCTURE (codeType)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_structure_reference
        FOREIGN KEY (codeStructureRef) REFERENCES STRUCTURE_SANITAIRE (codeStructure)
        ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX ix_structure_departement ON STRUCTURE_SANITAIRE (codeDepartement);
CREATE INDEX ix_structure_type        ON STRUCTURE_SANITAIRE (codeType);


-- ---------------------------------------------------------------------
-- 5. SERVICE
--    Association ORGANISER avec lien identifiant (1,1 R) :
--    la cle etrangere codeStructure fait PARTIE de la cle primaire.
--    Un service n'existe pas sans sa structure -> ON DELETE CASCADE.
-- ---------------------------------------------------------------------
CREATE TABLE SERVICE (
    codeStructure    CHAR(6)      NOT NULL,
    codeService      CHAR(3)      NOT NULL,
    libelleService   VARCHAR(50)  NOT NULL,
    capaciteAccueil  SMALLINT     NULL,
    CONSTRAINT pk_service PRIMARY KEY (codeStructure, codeService),
    CONSTRAINT ck_service_capacite
        CHECK (capaciteAccueil IS NULL OR capaciteAccueil >= 0),
    CONSTRAINT fk_service_structure
        FOREIGN KEY (codeStructure) REFERENCES STRUCTURE_SANITAIRE (codeStructure)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- ---------------------------------------------------------------------
-- 6. SPECIALITE  (referentiel)
-- ---------------------------------------------------------------------
CREATE TABLE SPECIALITE (
    codeSpecialite     CHAR(4)      NOT NULL,
    libelleSpecialite  VARCHAR(50)  NOT NULL,
    CONSTRAINT pk_specialite PRIMARY KEY (codeSpecialite),
    CONSTRAINT uq_specialite_libelle UNIQUE (libelleSpecialite)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- ---------------------------------------------------------------------
-- 7. MALADIE  (referentiel CIM-10)
-- ---------------------------------------------------------------------
CREATE TABLE MALADIE (
    codeCIM            VARCHAR(7)    NOT NULL,
    libelleMaladie     VARCHAR(120)  NOT NULL,
    chapitreCIM        VARCHAR(60)   NOT NULL,
    declarObligatoire  TINYINT(1)    NOT NULL DEFAULT 0,
    CONSTRAINT pk_maladie PRIMARY KEY (codeCIM),
    CONSTRAINT ck_maladie_declaration CHECK (declarObligatoire IN (0,1))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX ix_maladie_chapitre ON MALADIE (chapitreCIM);


-- ---------------------------------------------------------------------
-- 8. MEDICAMENT  (referentiel)
-- ---------------------------------------------------------------------
CREATE TABLE MEDICAMENT (
    codeMedicament   CHAR(7)      NOT NULL,
    dci              VARCHAR(80)  NOT NULL,
    nomCommercial    VARCHAR(80)  NULL,
    formeGalenique   VARCHAR(30)  NOT NULL,
    dosage           VARCHAR(30)  NULL,
    classeTherap     VARCHAR(50)  NOT NULL,
    medicEssentiel   TINYINT(1)   NOT NULL DEFAULT 0,
    CONSTRAINT pk_medicament PRIMARY KEY (codeMedicament),
    CONSTRAINT ck_medicament_essentiel CHECK (medicEssentiel IN (0,1)),
    CONSTRAINT ck_medicament_forme
        CHECK (formeGalenique IN ('COMPRIME','SIROP','INJECTABLE','SUPPOSITOIRE',
                                  'POMMADE','GELULE','SACHET','GOUTTE'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX ix_medicament_classe ON MEDICAMENT (classeTherap);


-- ---------------------------------------------------------------------
-- 9. TYPE_EXAMEN  (referentiel)
-- ---------------------------------------------------------------------
CREATE TABLE TYPE_EXAMEN (
    codeExamen       CHAR(6)       NOT NULL,
    libelleExamen    VARCHAR(80)   NOT NULL,
    categorieExamen  VARCHAR(30)   NOT NULL,
    uniteMesure      VARCHAR(15)   NULL,
    tarifExamen      DECIMAL(8,2)  NOT NULL DEFAULT 0,
    CONSTRAINT pk_type_examen PRIMARY KEY (codeExamen),
    CONSTRAINT uq_examen_libelle UNIQUE (libelleExamen),
    CONSTRAINT ck_examen_categorie
        CHECK (categorieExamen IN ('BIOLOGIE','IMAGERIE','FONCTIONNEL','AUTRE')),
    CONSTRAINT ck_examen_tarif CHECK (tarifExamen >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- ---------------------------------------------------------------------
-- 10. PRATICIEN
-- ---------------------------------------------------------------------
CREATE TABLE PRATICIEN (
    matricule        CHAR(8)      NOT NULL,
    nomPraticien     VARCHAR(50)  NOT NULL,
    prenomPraticien  VARCHAR(50)  NOT NULL,
    sexePraticien    CHAR(1)      NOT NULL,
    dateNaissPrat    DATE         NOT NULL,
    categoriePrat    VARCHAR(25)  NOT NULL,
    telPraticien     VARCHAR(20)  NULL,
    emailPraticien   VARCHAR(80)  NULL,
    dateRecrutement  DATE         NOT NULL,
    CONSTRAINT pk_praticien PRIMARY KEY (matricule),
    CONSTRAINT uq_praticien_email UNIQUE (emailPraticien),
    CONSTRAINT ck_praticien_sexe CHECK (sexePraticien IN ('M','F')),
    CONSTRAINT ck_praticien_categorie
        CHECK (categoriePrat IN ('MEDECIN','SAGE_FEMME','INFIRMIER','TECHNICIEN_LABO')),
    -- Integrite entre colonnes : on ne recrute pas quelqu'un avant sa naissance
    CONSTRAINT ck_praticien_dates CHECK (dateRecrutement > dateNaissPrat)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- ---------------------------------------------------------------------
-- 11. DETENIR  (association maillee PRATICIEN n:m SPECIALITE)
--     Cle = concatenation des identifiants des entites participantes.
--     La propriete portee (dateObtention) depend du couple entier.
-- ---------------------------------------------------------------------
CREATE TABLE DETENIR (
    matricule       CHAR(8)  NOT NULL,
    codeSpecialite  CHAR(4)  NOT NULL,
    dateObtention   DATE     NOT NULL,
    CONSTRAINT pk_detenir PRIMARY KEY (matricule, codeSpecialite),
    CONSTRAINT fk_detenir_praticien
        FOREIGN KEY (matricule) REFERENCES PRATICIEN (matricule)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_detenir_specialite
        FOREIGN KEY (codeSpecialite) REFERENCES SPECIALITE (codeSpecialite)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- ---------------------------------------------------------------------
-- 12. AFFECTATION  (entite d'historisation)
--     Un praticien est affecte successivement a plusieurs services.
--     idAffectation est une cle technique : elle permet a l'application
--     de designer une affectation precise (cloture, correction) sans
--     manipuler une cle composee de quatre colonnes.
-- ---------------------------------------------------------------------
CREATE TABLE AFFECTATION (
    idAffectation    INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    matricule        CHAR(8)       NOT NULL,
    codeStructure    CHAR(6)       NOT NULL,
    codeService      CHAR(3)       NOT NULL,
    dateDebutAffect  DATE          NOT NULL,
    dateFinAffect    DATE          NULL,
    CONSTRAINT pk_affectation PRIMARY KEY (idAffectation),
    -- Cle candidate : un praticien ne commence qu'une fois le meme jour
    -- dans le meme service (RG07)
    CONSTRAINT uq_affectation_debut
        UNIQUE (matricule, codeStructure, codeService, dateDebutAffect),
    CONSTRAINT ck_affectation_periode
        CHECK (dateFinAffect IS NULL OR dateFinAffect >= dateDebutAffect),
    CONSTRAINT fk_affectation_praticien
        FOREIGN KEY (matricule) REFERENCES PRATICIEN (matricule)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_affectation_service
        FOREIGN KEY (codeStructure, codeService)
        REFERENCES SERVICE (codeStructure, codeService)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX ix_affectation_service ON AFFECTATION (codeStructure, codeService);
CREATE INDEX ix_affectation_courante ON AFFECTATION (dateFinAffect);


-- ---------------------------------------------------------------------
-- 13. PATIENT
--     Association RESIDER : PATIENT (1,1) - DEPARTEMENT (0,n).
--     L'age n'est PAS stocke : il se calcule depuis dateNaissPatient.
-- ---------------------------------------------------------------------
CREATE TABLE PATIENT (
    idPatient           CHAR(10)      NOT NULL,
    nomPatient          VARCHAR(50)   NOT NULL,
    prenomPatient       VARCHAR(50)   NOT NULL,
    sexePatient         CHAR(1)       NOT NULL,
    dateNaissPatient    DATE          NOT NULL,
    telPatient          VARCHAR(20)   NULL,
    adressePatient      VARCHAR(120)  NULL,
    dateEnregistrement  DATE          NOT NULL,
    codeDepartement     CHAR(4)       NOT NULL,
    CONSTRAINT pk_patient PRIMARY KEY (idPatient),
    CONSTRAINT ck_patient_sexe CHECK (sexePatient IN ('M','F')),
    CONSTRAINT ck_patient_dates
        CHECK (dateEnregistrement >= dateNaissPatient),
    CONSTRAINT fk_patient_departement
        FOREIGN KEY (codeDepartement) REFERENCES DEPARTEMENT (codeDepartement)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Index de recherche (ecran d'accueil) et detection des doublons
CREATE INDEX ix_patient_nom         ON PATIENT (nomPatient, prenomPatient);
CREATE INDEX ix_patient_departement ON PATIENT (codeDepartement);
CREATE INDEX ix_patient_doublon     ON PATIENT (nomPatient, prenomPatient, dateNaissPatient);


-- ---------------------------------------------------------------------
-- 14. CONSULTATION
--     Trois liens fonctionnels 1:n arrivent ici (RG10) :
--       - le patient         (CONCERNER)
--       - le praticien       (REALISER)
--       - le service         (ACCUEILLIR, cle composee)
--     La structure et le departement se DEDUISENT du service : ils ne
--     sont pas recopies ici (3FN).
-- ---------------------------------------------------------------------
CREATE TABLE CONSULTATION (
    idConsultation     CHAR(12)      NOT NULL,
    dateHeureConsult   DATETIME      NOT NULL,
    typeConsultation   VARCHAR(20)   NOT NULL,
    motifConsultation  VARCHAR(150)  NOT NULL,
    temperature        DECIMAL(4,1)  NULL,
    poids              DECIMAL(5,2)  NULL,
    taille             DECIMAL(4,2)  NULL,
    tensionSyst        SMALLINT      NULL,
    tensionDiast       SMALLINT      NULL,
    observation        TEXT          NULL,
    coutConsultation   DECIMAL(8,2)  NOT NULL DEFAULT 0,
    idPatient          CHAR(10)      NOT NULL,
    matricule          CHAR(8)       NOT NULL,
    codeStructure      CHAR(6)       NOT NULL,
    codeService        CHAR(3)       NOT NULL,
    CONSTRAINT pk_consultation PRIMARY KEY (idConsultation),
    -- RG20 : deux consultations d'un meme patient ne peuvent pas avoir
    -- la meme date-heure
    CONSTRAINT uq_consultation_patient_date UNIQUE (idPatient, dateHeureConsult),
    CONSTRAINT ck_consultation_type
        CHECK (typeConsultation IN ('PREMIERE_VISITE','SUIVI','URGENCE')),
    CONSTRAINT ck_consultation_temperature
        CHECK (temperature IS NULL OR temperature BETWEEN 30 AND 45),
    CONSTRAINT ck_consultation_poids
        CHECK (poids IS NULL OR poids BETWEEN 0.5 AND 300),
    CONSTRAINT ck_consultation_taille
        CHECK (taille IS NULL OR taille BETWEEN 0.30 AND 2.50),
    CONSTRAINT ck_consultation_tension
        CHECK (tensionSyst IS NULL OR tensionDiast IS NULL
               OR tensionSyst > tensionDiast),
    CONSTRAINT ck_consultation_cout CHECK (coutConsultation >= 0),
    CONSTRAINT fk_consultation_patient
        FOREIGN KEY (idPatient) REFERENCES PATIENT (idPatient)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_consultation_praticien
        FOREIGN KEY (matricule) REFERENCES PRATICIEN (matricule)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_consultation_service
        FOREIGN KEY (codeStructure, codeService)
        REFERENCES SERVICE (codeStructure, codeService)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX ix_consultation_patient   ON CONSULTATION (idPatient);
CREATE INDEX ix_consultation_praticien ON CONSULTATION (matricule);
CREATE INDEX ix_consultation_service   ON CONSULTATION (codeStructure, codeService);
CREATE INDEX ix_consultation_date      ON CONSULTATION (dateHeureConsult);


-- ---------------------------------------------------------------------
-- 15. DIAGNOSTIC  (association maillee CONSULTATION n:m MALADIE)
--
--     RG12 : au plus UN diagnostic principal par consultation.
--     Cette contrainte est obtenue sans declencheur, grace a une
--     colonne generee qui vaut 1 pour un diagnostic principal et NULL
--     sinon : un index UNIQUE ignore les valeurs NULL, donc la paire
--     (idConsultation, 1) ne peut apparaitre qu'une seule fois.
-- ---------------------------------------------------------------------
CREATE TABLE DIAGNOSTIC (
    idConsultation  CHAR(12)     NOT NULL,
    codeCIM         VARCHAR(7)   NOT NULL,
    typeDiagnostic  VARCHAR(12)  NOT NULL,
    stadeGravite    VARCHAR(12)  NOT NULL DEFAULT 'SIMPLE',
    estPrincipal    TINYINT(1)
        GENERATED ALWAYS AS (CASE WHEN typeDiagnostic = 'PRINCIPAL'
                                  THEN 1 ELSE NULL END) STORED,
    CONSTRAINT pk_diagnostic PRIMARY KEY (idConsultation, codeCIM),
    CONSTRAINT uq_diagnostic_principal UNIQUE (idConsultation, estPrincipal),
    CONSTRAINT ck_diagnostic_type
        CHECK (typeDiagnostic IN ('PRINCIPAL','SECONDAIRE','SUSPICION')),
    CONSTRAINT ck_diagnostic_gravite
        CHECK (stadeGravite IN ('SIMPLE','GRAVE','TRES_GRAVE')),
    CONSTRAINT fk_diagnostic_consultation
        FOREIGN KEY (idConsultation) REFERENCES CONSULTATION (idConsultation)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_diagnostic_maladie
        FOREIGN KEY (codeCIM) REFERENCES MALADIE (codeCIM)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX ix_diagnostic_maladie ON DIAGNOSTIC (codeCIM);


-- ---------------------------------------------------------------------
-- 16. PRESCRIPTION  (association maillee CONSULTATION n:m MEDICAMENT)
--     RG14 : un medicament ne figure qu'une fois par consultation,
--     ce qui est exactement ce qu'exprime la cle primaire.
-- ---------------------------------------------------------------------
CREATE TABLE PRESCRIPTION (
    idConsultation     CHAR(12)     NOT NULL,
    codeMedicament     CHAR(7)      NOT NULL,
    posologie          VARCHAR(80)  NOT NULL,
    dureeTraitement    SMALLINT     NOT NULL,
    quantitePrescrite  SMALLINT     NOT NULL,
    CONSTRAINT pk_prescription PRIMARY KEY (idConsultation, codeMedicament),
    CONSTRAINT ck_prescription_duree    CHECK (dureeTraitement BETWEEN 1 AND 365),
    CONSTRAINT ck_prescription_quantite CHECK (quantitePrescrite BETWEEN 1 AND 500),
    CONSTRAINT fk_prescription_consultation
        FOREIGN KEY (idConsultation) REFERENCES CONSULTATION (idConsultation)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_prescription_medicament
        FOREIGN KEY (codeMedicament) REFERENCES MEDICAMENT (codeMedicament)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX ix_prescription_medicament ON PRESCRIPTION (codeMedicament);


-- ---------------------------------------------------------------------
-- 17. EXAMEN  (association maillee CONSULTATION n:m TYPE_EXAMEN)
--     interpretation prend ses valeurs dans une LISTE FERMEE : c'est
--     ce qui rend calculable un taux de positivite (RG15).
--     matriculeLabo = technicien ayant saisi le resultat (0,1).
-- ---------------------------------------------------------------------
CREATE TABLE EXAMEN (
    idConsultation   CHAR(12)       NOT NULL,
    codeExamen       CHAR(6)        NOT NULL,
    statutExamen     VARCHAR(12)    NOT NULL DEFAULT 'EN_ATTENTE',
    dateRealisation  DATETIME       NULL,
    valeurResultat   DECIMAL(10,3)  NULL,
    interpretation   VARCHAR(14)    NULL,
    matriculeLabo    CHAR(8)        NULL,
    CONSTRAINT pk_examen PRIMARY KEY (idConsultation, codeExamen),
    CONSTRAINT ck_examen_statut
        CHECK (statutExamen IN ('EN_ATTENTE','REALISE','ANNULE')),
    CONSTRAINT ck_examen_interpretation
        CHECK (interpretation IS NULL OR interpretation IN
              ('POSITIF','NEGATIF','NORMAL','ANORMAL','NON_CONCLUANT')),
    -- Un examen realise porte forcement une date et une interpretation
    CONSTRAINT ck_examen_coherence
        CHECK (statutExamen <> 'REALISE'
               OR (dateRealisation IS NOT NULL AND interpretation IS NOT NULL)),
    CONSTRAINT fk_examen_consultation
        FOREIGN KEY (idConsultation) REFERENCES CONSULTATION (idConsultation)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_examen_type
        FOREIGN KEY (codeExamen) REFERENCES TYPE_EXAMEN (codeExamen)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_examen_laborantin
        FOREIGN KEY (matriculeLabo) REFERENCES PRATICIEN (matricule)
        ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX ix_examen_type   ON EXAMEN (codeExamen);
CREATE INDEX ix_examen_statut ON EXAMEN (statutExamen);


-- ---------------------------------------------------------------------
-- 18. PROFIL  (referentiel des profils applicatifs)
-- ---------------------------------------------------------------------
CREATE TABLE PROFIL (
    codeProfil     CHAR(4)       NOT NULL,
    libelleProfil  VARCHAR(40)   NOT NULL,
    descriptionP   VARCHAR(160)  NOT NULL,
    CONSTRAINT pk_profil PRIMARY KEY (codeProfil),
    CONSTRAINT uq_profil_libelle UNIQUE (libelleProfil)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- ---------------------------------------------------------------------
-- 19. UTILISATEUR
--     Le mot de passe n'est jamais stocke en clair : la colonne
--     contient une empreinte PBKDF2-SHA256 produite par l'application.
--     Un compte peut etre rattache a un praticien (profils PRAT et LABO)
--     et a un service (profils ACCU, PRAT, LABO).
-- ---------------------------------------------------------------------
CREATE TABLE UTILISATEUR (
    idUtilisateur    INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    login            VARCHAR(40)   NOT NULL,
    motDePasseHash   VARCHAR(255)  NOT NULL,
    nomComplet       VARCHAR(80)   NOT NULL,
    codeProfil       CHAR(4)       NOT NULL,
    codeStructure    CHAR(6)       NULL,
    codeService      CHAR(3)       NULL,
    matricule        CHAR(8)       NULL,
    actif            TINYINT(1)    NOT NULL DEFAULT 1,
    dateCreationCpt  DATETIME      NOT NULL,
    derniereConnex   DATETIME      NULL,
    CONSTRAINT pk_utilisateur PRIMARY KEY (idUtilisateur),
    CONSTRAINT uq_utilisateur_login UNIQUE (login),
    CONSTRAINT ck_utilisateur_actif CHECK (actif IN (0,1)),
    -- Un service se designe toujours par le couple (structure, service).
    -- Meme restriction de MySQL 8 que pour STRUCTURE_SANITAIRE ci-dessus :
    -- codeStructure et codeService sont soumis a ON DELETE SET NULL, donc
    -- ils ne peuvent pas figurer dans une contrainte CHECK (erreur #3823).
    -- La regle est portee par le declencheur trg_utilisateur_avant_insert
    -- et par la fonction valider_utilisateur de l'application.
    CONSTRAINT fk_utilisateur_profil
        FOREIGN KEY (codeProfil) REFERENCES PROFIL (codeProfil)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_utilisateur_service
        FOREIGN KEY (codeStructure, codeService)
        REFERENCES SERVICE (codeStructure, codeService)
        ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_utilisateur_praticien
        FOREIGN KEY (matricule) REFERENCES PRATICIEN (matricule)
        ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX ix_utilisateur_profil ON UTILISATEUR (codeProfil);

-- =====================================================================
--  Fin du script 01. Controle rapide :
--    SELECT TABLE_NAME, TABLE_ROWS FROM information_schema.TABLES
--    WHERE TABLE_SCHEMA = DATABASE() ORDER BY TABLE_NAME;
--  19 tables doivent apparaitre.
-- =====================================================================

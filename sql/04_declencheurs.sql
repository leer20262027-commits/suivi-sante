-- =====================================================================
--  SuiviSante - Script 04 : declencheurs (triggers)
--
--  POURQUOI CE SCRIPT EXISTE
--  Le modele Entite-Association ne sait pas exprimer toutes les regles
--  de gestion. Trois d'entre elles en sont la preuve :
--    RG19  le praticien doit etre affecte au service a la date de la
--          consultation ;
--    RG07b les periodes d'affectation d'un meme praticien ne doivent
--          pas se chevaucher ;
--    RG15b seul un technicien de laboratoire peut saisir un resultat.
--  Aucune de ces trois regles ne se dessine sur un MCD et aucune ne
--  s'ecrit avec une cle, un CHECK ou une cle etrangere : il faut un
--  declencheur, c'est-a-dire du code execute par le SGBD.
--
--  A SAVOIR AVANT D'EXECUTER
--  Sur un hebergement mutualise gratuit (FreeDB, db4free...), la
--  creation de declencheurs exige le privilege SUPER, qui n'est pas
--  accorde. L'erreur renvoyee est alors :
--      #1419 - You do not have the SUPER privilege and binary logging
--              is enabled
--  Ce n'est PAS une erreur de ce script, et la base n'est pas abimee :
--  les DROP TRIGGER qui precedent ne suppriment que des objets
--  inexistants. Dans ce cas, les trois regles restent garanties par la
--  couche applicative (voir suivisante/regles.py, et les tests
--  tests/test_regles_gestion.py qui le prouvent).
--
--  Dans phpMyAdmin : onglet SQL, coller ce fichier tel quel. Le mot-cle
--  DELIMITER est interprete par phpMyAdmin.
-- =====================================================================

DROP TRIGGER IF EXISTS trg_consultation_avant_insert;
DROP TRIGGER IF EXISTS trg_consultation_avant_update;
DROP TRIGGER IF EXISTS trg_affectation_avant_insert;
DROP TRIGGER IF EXISTS trg_affectation_avant_update;
DROP TRIGGER IF EXISTS trg_examen_avant_update;
DROP TRIGGER IF EXISTS trg_utilisateur_avant_insert;
DROP TRIGGER IF EXISTS trg_utilisateur_avant_update;
DROP TRIGGER IF EXISTS trg_structure_avant_insert;
DROP TRIGGER IF EXISTS trg_structure_avant_update;
DROP TRIGGER IF EXISTS trg_patient_avant_insert;

DELIMITER $$

-- ---------------------------------------------------------------------
-- RG19 - Le praticien d'une consultation doit etre affecte au service
--        ou elle a lieu, a la date ou elle a lieu.
-- ---------------------------------------------------------------------
CREATE TRIGGER trg_consultation_avant_insert
BEFORE INSERT ON CONSULTATION
FOR EACH ROW
BEGIN
    DECLARE v_nb INT DEFAULT 0;
    SELECT COUNT(*) INTO v_nb
      FROM AFFECTATION a
     WHERE a.matricule     = NEW.matricule
       AND a.codeStructure = NEW.codeStructure
       AND a.codeService   = NEW.codeService
       AND a.dateDebutAffect <= DATE(NEW.dateHeureConsult)
       AND (a.dateFinAffect IS NULL
            OR a.dateFinAffect >= DATE(NEW.dateHeureConsult));
    IF v_nb = 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'RG19 : ce praticien n''est pas affecte a ce service a cette date';
    END IF;
END$$

CREATE TRIGGER trg_consultation_avant_update
BEFORE UPDATE ON CONSULTATION
FOR EACH ROW
BEGIN
    DECLARE v_nb INT DEFAULT 0;
    IF NEW.matricule <> OLD.matricule
       OR NEW.codeStructure <> OLD.codeStructure
       OR NEW.codeService <> OLD.codeService
       OR NEW.dateHeureConsult <> OLD.dateHeureConsult THEN
        SELECT COUNT(*) INTO v_nb
          FROM AFFECTATION a
         WHERE a.matricule     = NEW.matricule
           AND a.codeStructure = NEW.codeStructure
           AND a.codeService   = NEW.codeService
           AND a.dateDebutAffect <= DATE(NEW.dateHeureConsult)
           AND (a.dateFinAffect IS NULL
                OR a.dateFinAffect >= DATE(NEW.dateHeureConsult));
        IF v_nb = 0 THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'RG19 : ce praticien n''est pas affecte a ce service a cette date';
        END IF;
    END IF;
END$$

-- ---------------------------------------------------------------------
-- RG07b - Deux affectations d'un meme praticien ne se chevauchent pas.
--         Deux intervalles [d1,f1] et [d2,f2] se chevauchent si
--         d1 <= f2 ET d2 <= f1, une fin NULL valant "infini".
-- ---------------------------------------------------------------------
CREATE TRIGGER trg_affectation_avant_insert
BEFORE INSERT ON AFFECTATION
FOR EACH ROW
BEGIN
    DECLARE v_nb INT DEFAULT 0;
    SELECT COUNT(*) INTO v_nb
      FROM AFFECTATION a
     WHERE a.matricule = NEW.matricule
       AND NEW.dateDebutAffect <= IFNULL(a.dateFinAffect, '9999-12-31')
       AND a.dateDebutAffect  <= IFNULL(NEW.dateFinAffect, '9999-12-31');
    IF v_nb > 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'RG07 : cette affectation chevauche une affectation existante';
    END IF;
END$$

CREATE TRIGGER trg_affectation_avant_update
BEFORE UPDATE ON AFFECTATION
FOR EACH ROW
BEGIN
    DECLARE v_nb INT DEFAULT 0;
    SELECT COUNT(*) INTO v_nb
      FROM AFFECTATION a
     WHERE a.matricule = NEW.matricule
       AND a.idAffectation <> NEW.idAffectation
       AND NEW.dateDebutAffect <= IFNULL(a.dateFinAffect, '9999-12-31')
       AND a.dateDebutAffect  <= IFNULL(NEW.dateFinAffect, '9999-12-31');
    IF v_nb > 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'RG07 : cette affectation chevauche une affectation existante';
    END IF;
END$$

-- ---------------------------------------------------------------------
-- RG15b - Le resultat d'un examen est saisi par un technicien de
--         laboratoire affecte a la structure de la consultation.
-- ---------------------------------------------------------------------
CREATE TRIGGER trg_examen_avant_update
BEFORE UPDATE ON EXAMEN
FOR EACH ROW
BEGIN
    DECLARE v_categorie VARCHAR(25);
    DECLARE v_structure CHAR(6);
    DECLARE v_nb INT DEFAULT 0;
    IF NEW.matriculeLabo IS NOT NULL THEN
        SELECT categoriePrat INTO v_categorie
          FROM PRATICIEN WHERE matricule = NEW.matriculeLabo;
        IF v_categorie <> 'TECHNICIEN_LABO' THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'RG15 : seul un technicien de laboratoire peut saisir un resultat';
        END IF;
        SELECT c.codeStructure INTO v_structure
          FROM CONSULTATION c WHERE c.idConsultation = NEW.idConsultation;
        SELECT COUNT(*) INTO v_nb
          FROM AFFECTATION a
         WHERE a.matricule = NEW.matriculeLabo
           AND a.codeStructure = v_structure
           AND a.dateFinAffect IS NULL;
        IF v_nb = 0 THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'RG15 : ce technicien n''exerce pas dans la structure de la consultation';
        END IF;
    END IF;
END$$

-- ---------------------------------------------------------------------
-- RG04 - Une structure n'est jamais sa propre structure de reference.
--        Cette regle ne peut pas s'ecrire en contrainte CHECK : MySQL 8
--        interdit qu'une colonne soumise a une action referentielle
--        figure dans un CHECK (erreur #3823). D'ou ce declencheur.
-- ---------------------------------------------------------------------
CREATE TRIGGER trg_structure_avant_insert
BEFORE INSERT ON STRUCTURE_SANITAIRE
FOR EACH ROW
BEGIN
    IF NEW.codeStructureRef IS NOT NULL
       AND NEW.codeStructureRef = NEW.codeStructure THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'RG04 : une structure ne peut pas etre sa propre structure de reference';
    END IF;
END$$

CREATE TRIGGER trg_structure_avant_update
BEFORE UPDATE ON STRUCTURE_SANITAIRE
FOR EACH ROW
BEGIN
    IF NEW.codeStructureRef IS NOT NULL
       AND NEW.codeStructureRef = NEW.codeStructure THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'RG04 : une structure ne peut pas etre sa propre structure de reference';
    END IF;
END$$

-- ---------------------------------------------------------------------
-- RG22 - Coherence profil / rattachement d'un compte utilisateur.
--        Le couple (codeStructure, codeService) est soumis a la meme
--        restriction MySQL que ci-dessus : son controle est ici.
-- ---------------------------------------------------------------------
CREATE TRIGGER trg_utilisateur_avant_insert
BEFORE INSERT ON UTILISATEUR
FOR EACH ROW
BEGIN
    IF (NEW.codeStructure IS NULL) <> (NEW.codeService IS NULL) THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Un service se designe par le couple structure et service, ou par aucun des deux';
    END IF;
    IF NEW.codeProfil IN ('PRAT', 'LABO') AND NEW.matricule IS NULL THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Un compte praticien ou laboratoire doit etre rattache a un matricule';
    END IF;
    IF NEW.codeProfil IN ('PRAT', 'LABO', 'ACCU') AND NEW.codeStructure IS NULL THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Ce profil doit etre rattache a un service';
    END IF;
END$$

CREATE TRIGGER trg_utilisateur_avant_update
BEFORE UPDATE ON UTILISATEUR
FOR EACH ROW
BEGIN
    IF (NEW.codeStructure IS NULL) <> (NEW.codeService IS NULL) THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Un service se designe par le couple structure et service, ou par aucun des deux';
    END IF;
END$$

-- ---------------------------------------------------------------------
-- Un patient ne peut pas etre ne dans le futur.
-- ---------------------------------------------------------------------
CREATE TRIGGER trg_patient_avant_insert
BEFORE INSERT ON PATIENT
FOR EACH ROW
BEGIN
    IF NEW.dateNaissPatient > CURDATE() THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'La date de naissance ne peut pas etre posterieure a aujourd''hui';
    END IF;
END$$

DELIMITER ;

-- =====================================================================
--  Controle (si le script a ete accepte) :
--    SHOW TRIGGERS;
--  7 declencheurs doivent apparaitre.
--
--  Essais de violation, a lancer un par un dans l'onglet SQL :
--    -- RG19 : praticien non affecte au service
--    INSERT INTO CONSULTATION (idConsultation, dateHeureConsult,
--      typeConsultation, motifConsultation, coutConsultation,
--      idPatient, matricule, codeStructure, codeService)
--    VALUES ('CONTEST00001', '2026-12-01 09:00:00', 'SUIVI', 'Essai RG19',
--            0, 'PAT0000001', 'MAT10001', 'STR009', 'S01');
--    -- attendu : RG19 : ce praticien n'est pas affecte a ce service...
-- =====================================================================

-- =====================================================================
--  SuiviSante - Script 06 : utilisateurs MySQL et droits d'acces
--
--  DEUX NIVEAUX DE SECURITE, A NE PAS CONFONDRE
--
--  1. Les PROFILS APPLICATIFS (table PROFIL, table UTILISATEUR) : ils
--     disent ce qu'un agent voit dans l'application. Ils sont portes
--     par les donnees et verifies par le code Python.
--
--  2. Les COMPTES MySQL ci-dessous : ils disent ce qu'une connexion a la
--     base a le droit de faire, meme si l'application est contournee.
--     C'est la deuxieme ligne de defense : si quelqu'un se connecte avec
--     le compte de lecture, aucun UPDATE ne passera, quel que soit le
--     code execute.
--
--  A SAVOIR : sur un hebergement mutualise gratuit (FreeDB), la
--  creation de comptes MySQL n'est pas autorisee. L'erreur attendue est
--  #1227 (acces refuse, privilege CREATE USER requis). Ce script fait
--  alors partie du dossier de conception sans etre execute : il montre
--  la politique de droits retenue. Sur un serveur ou l'on est
--  administrateur (MySQL local, XAMPP, WAMP), il s'execute tel quel.
--
--  Remplacer 'suivisante' par le nom reel de la base, et les mots de
--  passe par des mots de passe forts avant toute execution.
-- =====================================================================

-- ---------------------------------------------------------------------
-- 1. Creation des comptes
-- ---------------------------------------------------------------------
CREATE USER IF NOT EXISTS 'ss_app'@'%'
    IDENTIFIED BY 'a_remplacer_mot_de_passe_application';
CREATE USER IF NOT EXISTS 'ss_lecture'@'%'
    IDENTIFIED BY 'a_remplacer_mot_de_passe_lecture';
CREATE USER IF NOT EXISTS 'ss_statisticien'@'%'
    IDENTIFIED BY 'a_remplacer_mot_de_passe_stat';
CREATE USER IF NOT EXISTS 'ss_admin'@'localhost'
    IDENTIFIED BY 'a_remplacer_mot_de_passe_admin';


-- ---------------------------------------------------------------------
-- 2. ss_app : le compte utilise par l'application Flask.
--    Il peut lire et ecrire les donnees, mais ne peut PAS modifier le
--    schema : aucune application ne doit pouvoir supprimer une table.
-- ---------------------------------------------------------------------
GRANT SELECT, INSERT, UPDATE, DELETE ON suivisante.* TO 'ss_app'@'%';
REVOKE DROP, ALTER, CREATE ON suivisante.* FROM 'ss_app'@'%';

-- Les referentiels ne sont pas modifiables par l'application courante :
-- ils sont charges par l'administrateur. On retire donc l'ecriture.
REVOKE INSERT, UPDATE, DELETE ON suivisante.REGION         FROM 'ss_app'@'%';
REVOKE INSERT, UPDATE, DELETE ON suivisante.DEPARTEMENT    FROM 'ss_app'@'%';
REVOKE INSERT, UPDATE, DELETE ON suivisante.TYPE_STRUCTURE FROM 'ss_app'@'%';
REVOKE INSERT, UPDATE, DELETE ON suivisante.MALADIE        FROM 'ss_app'@'%';
REVOKE INSERT, UPDATE, DELETE ON suivisante.PROFIL         FROM 'ss_app'@'%';


-- ---------------------------------------------------------------------
-- 3. ss_statisticien : acces aux AGREGATS uniquement.
--    Ce compte ne voit jamais un nom de patient : il n'a de droit que
--    sur les vues agregees. C'est l'usage classique des vues comme
--    instrument de confidentialite.
-- ---------------------------------------------------------------------
GRANT SELECT ON suivisante.V_ACTIVITE_STRUCTURE   TO 'ss_statisticien'@'%';
GRANT SELECT ON suivisante.V_MORBIDITE_MENSUELLE  TO 'ss_statisticien'@'%';
GRANT SELECT ON suivisante.REGION                 TO 'ss_statisticien'@'%';
GRANT SELECT ON suivisante.DEPARTEMENT            TO 'ss_statisticien'@'%';
GRANT SELECT ON suivisante.MALADIE                TO 'ss_statisticien'@'%';
GRANT SELECT ON suivisante.TYPE_EXAMEN            TO 'ss_statisticien'@'%';
-- Verification attendue : cette requete doit etre REFUSEE pour ce compte
--   SELECT nomPatient FROM suivisante.PATIENT;


-- ---------------------------------------------------------------------
-- 4. ss_lecture : lecture seule complete, pour un audit ou une
--    sauvegarde logique.
-- ---------------------------------------------------------------------
GRANT SELECT, LOCK TABLES, SHOW VIEW ON suivisante.* TO 'ss_lecture'@'%';


-- ---------------------------------------------------------------------
-- 5. ss_admin : administration de la base, depuis la machine locale
--    seulement. Jamais depuis '%'.
-- ---------------------------------------------------------------------
GRANT ALL PRIVILEGES ON suivisante.* TO 'ss_admin'@'localhost' WITH GRANT OPTION;

FLUSH PRIVILEGES;


-- ---------------------------------------------------------------------
-- 6. Controles
-- ---------------------------------------------------------------------
SHOW GRANTS FOR 'ss_app'@'%';
SHOW GRANTS FOR 'ss_statisticien'@'%';

-- Retrait d'un droit accorde par erreur :
--   REVOKE DELETE ON suivisante.CONSULTATION FROM 'ss_app'@'%';
-- Suppression d'un compte :
--   DROP USER 'ss_lecture'@'%';

-- =====================================================================
--  SAUVEGARDE (a faire avant la suppression automatique de la base)
--
--  Depuis phpMyAdmin : selectionner la base > onglet Exporter >
--  methode Rapide > format SQL > Executer. Conserver le fichier obtenu :
--  il recree la base entiere en une seule importation.
--
--  En ligne de commande, si un client mysql est disponible :
--    mysqldump -h sql.freedb.tech -u <utilisateur> -p <base> > sauvegarde.sql
--    mysql    -h sql.freedb.tech -u <utilisateur> -p <base> < sauvegarde.sql
-- =====================================================================

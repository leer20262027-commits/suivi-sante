# -*- coding: utf-8 -*-
"""
Contenu rédactionnel du dossier de modélisation.

Ce module ne contient AUCUNE structure technique : les types, les clés,
les contraintes et les index sont lus directement dans sql/01_schema.sql
par scripts/analyser_schema.py. Ici ne figurent que les éléments qui
demandent un jugement humain : les commentaires fonctionnels, les règles
de gestion, la lecture des associations, les dépendances fonctionnelles
et les choix de conception.
"""

# =====================================================================
#  1. Role de chaque relation
# =====================================================================
ROLES = {
    "REGION": "Référentiel",
    "DEPARTEMENT": "Référentiel",
    "TYPE_STRUCTURE": "Référentiel",
    "STRUCTURE_SANITAIRE": "Opérationnelle",
    "SERVICE": "Opérationnelle (identification relative)",
    "SPECIALITE": "Référentiel",
    "MALADIE": "Référentiel (CIM-10)",
    "MEDICAMENT": "Référentiel",
    "TYPE_EXAMEN": "Référentiel",
    "PRATICIEN": "Opérationnelle",
    "DETENIR": "Association maillée n:m",
    "AFFECTATION": "Entité d'historisation",
    "PATIENT": "Opérationnelle",
    "CONSULTATION": "Opérationnelle (coeur du modèle)",
    "DIAGNOSTIC": "Association maillée n:m",
    "PRESCRIPTION": "Association maillée n:m",
    "EXAMEN": "Association maillée n:m",
    "PROFIL": "Référentiel applicatif",
    "UTILISATEUR": "Opérationnelle (sécurité)",
}

# =====================================================================
#  2. Dictionnaire des donnees : commentaires fonctionnels
#     Le cours impose quatre colonnes : nom, code, type, commentaire.
#     Le nom et le type viennent du schema, le commentaire est ici.
# =====================================================================
COMMENTAIRES = {
    # --- REGION
    "REGION.codeRegion": "Code officiel de la région, sur deux chiffres",
    "REGION.nomRegion": "Nom de la région, unique dans la base",
    # --- DEPARTEMENT
    "DEPARTEMENT.codeDepartement": "Code du département : les deux chiffres de la région suivis de deux chiffres",
    "DEPARTEMENT.nomDepartement": "Nom du département",
    "DEPARTEMENT.codeRegion": "Région d'appartenance (association CONTENIR)",
    # --- TYPE_STRUCTURE
    "TYPE_STRUCTURE.codeType": "Code du type de structure",
    "TYPE_STRUCTURE.libelleType": "Libelle : EPS niveaux 1 à 3, centre, poste ou case de santé",
    "TYPE_STRUCTURE.niveauPyramide": "Niveau dans la pyramide sanitaire : 1 périphérique, 2 intermédiaire, 3 central",
    # --- STRUCTURE_SANITAIRE
    "STRUCTURE_SANITAIRE.codeStructure": "Identifiant de la structure sanitaire",
    "STRUCTURE_SANITAIRE.nomStructure": "Nom usuel de l'établissement",
    "STRUCTURE_SANITAIRE.adresseStructure": "Quartier et ville d'implantation",
    "STRUCTURE_SANITAIRE.telStructure": "Téléphone de l'accueil",
    "STRUCTURE_SANITAIRE.statutJuridique": "Public, prive ou confessionnel",
    "STRUCTURE_SANITAIRE.dateOuverture": "Date d'ouverture de l'établissement",
    "STRUCTURE_SANITAIRE.latitude": "Latitude, pour la cartographie des indicateurs",
    "STRUCTURE_SANITAIRE.longitude": "Longitude, pour la cartographie des indicateurs",
    "STRUCTURE_SANITAIRE.codeDepartement": "Département d'implantation (association SITUER)",
    "STRUCTURE_SANITAIRE.codeType": "Type de structure (association CLASSER)",
    "STRUCTURE_SANITAIRE.codeStructureRef": "Structure de référence, vide au sommet de la pyramide (association réflexive RATTACHER)",
    # --- SERVICE
    "SERVICE.codeStructure": "Structure à laquelle le service appartient : fait partie de la clé",
    "SERVICE.codeService": "Code du service, unique seulement à l'intérieur de la structure",
    "SERVICE.libelleService": "Médecine générale, pédiatrie, maternité, laboratoire, urgences",
    "SERVICE.capaciteAccueil": "Nombre de places d'accueil du service",
    # --- SPECIALITE
    "SPECIALITE.codeSpecialite": "Code de la spécialité médicale",
    "SPECIALITE.libelleSpecialite": "Intitulé de la spécialité",
    # --- MALADIE
    "MALADIE.codeCIM": "Code de la classification internationale des maladies, 10e révision",
    "MALADIE.libelleMaladie": "Libelle officiel de la maladie",
    "MALADIE.chapitreCIM": "Chapitre de la classification, pour les regroupements statistiques",
    "MALADIE.declarObligatoire": "Vrai si la maladie est à déclaration obligatoire : déclenche l'alerte sanitaire",
    # --- MEDICAMENT
    "MEDICAMENT.codeMedicament": "Code interne du médicament",
    "MEDICAMENT.dci": "Dénomination commune internationale, le nom scientifique de la molécule",
    "MEDICAMENT.nomCommercial": "Nom de marque, facultatif",
    "MEDICAMENT.formeGalenique": "Comprime, sirop, injectable, suppositoire, pommade, gélule, sachet, goutte",
    "MEDICAMENT.dosage": "Dosage par unité de prise",
    "MEDICAMENT.classeTherap": "Classe thérapeutique : antipaludéen, antibiotique, antalgique...",
    "MEDICAMENT.medicEssentiel": "Vrai si le médicament figure sur la liste nationale des médicaments essentiels",
    # --- TYPE_EXAMEN
    "TYPE_EXAMEN.codeExamen": "Code du type d'examen",
    "TYPE_EXAMEN.libelleExamen": "Intitulé de l'examen",
    "TYPE_EXAMEN.categorieExamen": "Biologie, imagerie, fonctionnel ou autre",
    "TYPE_EXAMEN.uniteMesure": "Unité du résultat quand il est quantitatif ; vide pour un examen qualitatif",
    "TYPE_EXAMEN.tarifExamen": "Tarif courant de l'examen, en francs CFA",
    # --- PRATICIEN
    "PRATICIEN.matricule": "Matricule du personnel soignant",
    "PRATICIEN.nomPraticien": "Nom de famille",
    "PRATICIEN.prenomPraticien": "Prénom",
    "PRATICIEN.sexePraticien": "M ou F",
    "PRATICIEN.dateNaissPrat": "Date de naissance",
    "PRATICIEN.categoriePrat": "Médecin, sage-femme, infirmier ou technicien de laboratoire",
    "PRATICIEN.telPraticien": "Téléphone professionnel",
    "PRATICIEN.emailPraticien": "Courriel professionnel, unique s'il est renseigné",
    "PRATICIEN.dateRecrutement": "Date d'entrée en fonction",
    # --- DETENIR
    "DETENIR.matricule": "Praticien concerne",
    "DETENIR.codeSpecialite": "Spécialité détenue",
    "DETENIR.dateObtention": "Date d'obtention du diplôme : propriété portée par l'association",
    # --- AFFECTATION
    "AFFECTATION.idAffectation": "Clé technique de l'affectation, pour la designer sans manipuler quatre colonnes",
    "AFFECTATION.matricule": "Praticien affecte",
    "AFFECTATION.codeStructure": "Structure d'affectation",
    "AFFECTATION.codeService": "Service d'affectation",
    "AFFECTATION.dateDebutAffect": "Premier jour de l'affectation",
    "AFFECTATION.dateFinAffect": "Dernier jour ; vide signifie affectation en cours",
    # --- PATIENT
    "PATIENT.idPatient": "Identifiant attribue au patient lors de son enregistrement",
    "PATIENT.nomPatient": "Nom de famille",
    "PATIENT.prenomPatient": "Prénom",
    "PATIENT.sexePatient": "M ou F",
    "PATIENT.dateNaissPatient": "Date de naissance. L'age n'est jamais stocké : il se calcule (RG16)",
    "PATIENT.telPatient": "Téléphone du patient ou de son accompagnant",
    "PATIENT.adressePatient": "Adresse précise à l'intérieur du département de résidence",
    "PATIENT.dateEnregistrement": "Date de création de la fiche",
    "PATIENT.codeDepartement": "Département de résidence (association RESIDER)",
    # --- CONSULTATION
    "CONSULTATION.idConsultation": "Identifiant de la consultation",
    "CONSULTATION.dateHeureConsult": "Date et heure de l'acte",
    "CONSULTATION.typeConsultation": "Première visite, suivi ou urgence",
    "CONSULTATION.motifConsultation": "Plainte exprimée par le patient, en texte libre",
    "CONSULTATION.temperature": "Température en degrés Celsius, entre 30 et 45",
    "CONSULTATION.poids": "Poids en kilogrammes",
    "CONSULTATION.taille": "Taille en mètrès",
    "CONSULTATION.tensionSyst": "Tension systolique en mmHg",
    "CONSULTATION.tensionDiast": "Tension diastolique en mmHg, toujours inférieure à la systolique",
    "CONSULTATION.observation": "Compte rendu clinique du praticien",
    "CONSULTATION.coutConsultation": "Montant facture pour l'acte, en francs CFA",
    "CONSULTATION.idPatient": "Patient reçu (association CONCERNER)",
    "CONSULTATION.matricule": "Praticien ayant réalisé l'acte (association REALISER)",
    "CONSULTATION.codeStructure": "Structure du service d'accueil (association ACCUEILLIR)",
    "CONSULTATION.codeService": "Service d'accueil (association ACCUEILLIR)",
    # --- DIAGNOSTIC
    "DIAGNOSTIC.idConsultation": "Consultation au cours de laquelle le diagnostic est pose",
    "DIAGNOSTIC.codeCIM": "Maladie diagnostiquée",
    "DIAGNOSTIC.typeDiagnostic": "Principal, secondaire ou suspicion",
    "DIAGNOSTIC.stadeGravite": "Simple, grave ou très grave",
    "DIAGNOSTIC.estPrincipal": "Colonne générée : vaut 1 pour un diagnostic principal, NULL sinon. Sert uniquement à l'index unique qui garantit la RG12",
    # --- PRESCRIPTION
    "PRESCRIPTION.idConsultation": "Consultation qui porte l'ordonnance",
    "PRESCRIPTION.codeMedicament": "Médicament prescrit",
    "PRESCRIPTION.posologie": "Mode de prise, en clair sur l'ordonnance",
    "PRESCRIPTION.dureeTraitement": "Durée du traitement en jours, de 1 à 365",
    "PRESCRIPTION.quantitePrescrite": "Nombre d'unités délivrées, de 1 à 500",
    # --- EXAMEN
    "EXAMEN.idConsultation": "Consultation à l'origine de la demande",
    "EXAMEN.codeExamen": "Type d'examen demande",
    "EXAMEN.statutExamen": "En attente, réalisé ou annule",
    "EXAMEN.dateRealisation": "Date et heure de réalisation au laboratoire",
    "EXAMEN.valeurResultat": "Valeur mesurée, pour un examen quantitatif",
    "EXAMEN.interpretation": "Positif, négatif, normal, anormal ou non concluant. Liste FERMEE : c'est elle qui rend les taux calculables",
    "EXAMEN.matriculeLabo": "Technicien de laboratoire ayant saisi le résultat",
    # --- PROFIL
    "PROFIL.codeProfil": "Code du profil applicatif",
    "PROFIL.libelleProfil": "Intitulé du profil",
    "PROFIL.descriptionP": "Ce que le profil autorise, en une phrase",
    # --- UTILISATEUR
    "UTILISATEUR.idUtilisateur": "Clé technique du compte",
    "UTILISATEUR.login": "Identifiant de connexion, unique",
    "UTILISATEUR.motDePasseHash": "Empreinte PBKDF2-SHA256 du mot de passe. Le mot de passe en clair n'existe nulle part",
    "UTILISATEUR.nomComplet": "Nom affiche dans l'application",
    "UTILISATEUR.codeProfil": "Profil applicatif du compte",
    "UTILISATEUR.codeStructure": "Structure de rattachement ; vide pour un périmètre national",
    "UTILISATEUR.codeService": "Service de rattachement ; vide pour un périmètre national",
    "UTILISATEUR.matricule": "Praticien associe, obligatoire pour les profils praticien et laboratoire",
    "UTILISATEUR.actif": "Vrai si le compte peut se connecter",
    "UTILISATEUR.dateCreationCpt": "Date de création du compte",
    "UTILISATEUR.derniereConnex": "Date de la dernière connexion réussie",
}

# =====================================================================
#  3. Regles de gestion
# =====================================================================
REGLES = [
    ("RG01", "Le territoire est découpé en régions, chaque région en départements. Un département appartient à une seule région."),
    ("RG02", "Une structure sanitaire est implantée dans un et un seul département."),
    ("RG03", "Chaque structure relève d'un seul type : EPS, centre de santé, poste de santé ou case de santé."),
    ("RG04", "Une structure peut être rattachée à au plus une structure de référence, et une structure peut servir de référence à plusieurs autres. C'est la pyramide sanitaire."),
    ("RG05", "Une structure est organisée en services. Un service appartient à une seule structure et son code n'est unique qu'à l'intérieur de celle-ci."),
    ("RG06", "Un praticien peut détenir plusieurs spécialités, chacune avec sa date d'obtention. Une même spécialité est détenue par plusieurs praticiens."),
    ("RG07", "Un praticien est affecté à au moins un service. Chaque affectation est datée et l'historique est conservé. Deux affectations d'un même praticien ne peuvent pas se chevaucher."),
    ("RG08", "Un patient est enregistré une seule fois et identifie par un numéro unique."),
    ("RG09", "Un patient réside dans un et un seul département."),
    ("RG10", "Une consultation concerne un seul patient, est réalisée par un seul praticien et se déroule dans un seul service."),
    ("RG11", "Un patient peut avoir plusieurs consultations. L'historique complet est conservé."),
    ("RG12", "Une consultation donne lieu à zéro, un ou plusieurs diagnostics, dont AU PLUS UN diagnostic principal. Chaque diagnostic porte sur une maladie du référentiel CIM-10."),
    ("RG13", "Une même maladie peut être diagnostiquée lors de plusieurs consultations."),
    ("RG14", "Une consultation peut donner lieu à des prescriptions de médicaments, avec posologie, durée et quantité. Un même médicament ne figure qu'une seule fois dans une consultation donnée."),
    ("RG15", "Une consultation peut donner lieu à des examens. Le résultat est saisi par un technicien de laboratoire de la structure, et son interpretation est choisie dans une liste fermée de cinq valeurs."),
    ("RG16", "L'age du patient, l'indice de masse corporelle et tout total calculable ne sont jamais stockes : ce sont des données dérivées."),
    ("RG17", "Un patient ne peut pas être supprimé tant qu'il possède des consultations."),
    ("RG18", "Les référentiels sont alimentes indépendamment des consultations et ne sont pas modifiables par l'application courante."),
    ("RG19", "Le praticien d'une consultation doit être affecté, à la date de celle-ci, au service ou la consultation est réalisée."),
    ("RG20", "Deux consultations d'un même patient ne peuvent pas avoir la même date et la même heure."),
    ("RG21", "Chaque utilisateur de l'application possède un et un seul profil, qui détermine les écrans et les données auxquels il accède."),
    ("RG22", "Un compte de profil praticien ou laboratoire est obligatoirement rattache à un praticien et à un service."),
]

# =====================================================================
#  4. Entites et associations du MCD
# =====================================================================
ENTITES_MCD = [
    ("REGION", "codeRegion"),
    ("DEPARTEMENT", "codeDepartement"),
    ("TYPE_STRUCTURE", "codeType"),
    ("STRUCTURE_SANITAIRE", "codeStructure"),
    ("SERVICE", "codeService (relatif)"),
    ("SPECIALITE", "codeSpecialite"),
    ("PRATICIEN", "matricule"),
    ("AFFECTATION", "idAffectation"),
    ("PATIENT", "idPatient"),
    ("CONSULTATION", "idConsultation"),
    ("MALADIE", "codeCIM"),
    ("MEDICAMENT", "codeMedicament"),
    ("TYPE_EXAMEN", "codeExamen"),
    ("PROFIL", "codeProfil"),
    ("UTILISATEUR", "idUtilisateur"),
]

# (nom, entite1, card1, entite2, card2, proprietes, type, lecture, regles)
ASSOCIATIONS_MCD = [
    ("CONTENIR", "REGION", "1,n", "DEPARTEMENT", "1,1", [],
     "Hiérarchique n:1",
     "Une région contient au moins un département ; un département appartient à une seule région.",
     "RG01"),
    ("SITUER", "DEPARTEMENT", "0,n", "STRUCTURE_SANITAIRE", "1,1", [],
     "Hiérarchique n:1",
     "Un département abrite plusieurs structures, ou aucune ; une structure est implantée dans un seul département.",
     "RG02"),
    ("CLASSER", "TYPE_STRUCTURE", "0,n", "STRUCTURE_SANITAIRE", "1,1", [],
     "Hiérarchique n:1",
     "Un type qualifié plusieurs structures ; une structure a un seul type.",
     "RG03"),
    ("RATTACHER", "STRUCTURE_SANITAIRE", "0,n", "STRUCTURE_SANITAIRE", "0,1", [],
     "Réflexive n:1",
     "Une structure peut être rattachée à une structure de référence, qui en chapeaute plusieurs.",
     "RG04"),
    ("ORGANISER", "STRUCTURE_SANITAIRE", "1,n", "SERVICE", "1,1 (R)", [],
     "Lien identifiant",
     "Le (R) signale une identification relative : un service n'existe pas sans sa structure et son identifiant la reprend.",
     "RG05"),
    ("DETENIR", "PRATICIEN", "0,n", "SPECIALITE", "0,n", ["dateObtention"],
     "Maillée n:m",
     "Un praticien peut cumuler plusieurs spécialités ; une spécialité est partagée par plusieurs praticiens.",
     "RG06"),
    ("PORTER", "PRATICIEN", "1,n", "AFFECTATION", "1,1", [],
     "Fonctionnel 1:n",
     "Un praticien a au moins une affectation ; une affectation concerne un seul praticien.",
     "RG07"),
    ("VISER", "SERVICE", "0,n", "AFFECTATION", "1,1", [],
     "Fonctionnel 1:n",
     "Un service accueille plusieurs affectations successives ; une affectation vise un seul service.",
     "RG07"),
    ("RESIDER", "PATIENT", "1,1", "DEPARTEMENT", "0,n", [],
     "Hiérarchique n:1",
     "Un patient réside dans un seul département ; un département compte plusieurs patients.",
     "RG09"),
    ("CONCERNER", "PATIENT", "0,n", "CONSULTATION", "1,1", [],
     "Fonctionnel 1:n",
     "Un patient a plusieurs consultations dans le temps ; une consultation porte sur un seul patient.",
     "RG10, RG11"),
    ("REALISER", "PRATICIEN", "0,n", "CONSULTATION", "1,1", [],
     "Fonctionnel 1:n",
     "Une consultation est réalisée par un seul praticien, qui en est responsable.",
     "RG10"),
    ("ACCUEILLIR", "SERVICE", "0,n", "CONSULTATION", "1,1", [],
     "Fonctionnel 1:n",
     "Le service porte le lieu de l'acte ; la structure, le département et la région s'en déduisent sans redondance.",
     "RG10"),
    ("DIAGNOSTIQUER", "CONSULTATION", "0,n", "MALADIE", "0,n",
     ["typeDiagnostic", "stadeGravite"], "Maillée n:m",
     "Une consultation peut poser plusieurs diagnostics ; une maladie revient dans plusieurs consultations.",
     "RG12, RG13"),
    ("PRESCRIRE", "CONSULTATION", "0,n", "MEDICAMENT", "0,n",
     ["posologie", "dureeTraitement", "quantitePrescrite"], "Maillée n:m",
     "L'ordonnance est portée par l'association : la posologie dépend du couple consultation-medicament, de rien d'autre.",
     "RG14"),
    ("DEMANDER", "CONSULTATION", "0,n", "TYPE_EXAMEN", "0,n",
     ["statutExamen", "dateRealisation", "valeurResultat", "interpretation"],
     "Maillée n:m",
     "Le résultat dépend de l'examen demande lors d'une consultation précise, pas du référentiel d'examens.",
     "RG15"),
    ("SAISIR", "PRATICIEN", "0,n", "DEMANDER", "0,1", [],
     "Fonctionnel 1:n",
     "Un technicien de laboratoire saisit plusieurs résultats ; un résultat est saisi par un seul technicien.",
     "RG15"),
    ("POSSEDER", "PROFIL", "0,n", "UTILISATEUR", "1,1", [],
     "Hiérarchique n:1",
     "Un profil est porté par plusieurs comptes ; un compte a un seul profil.",
     "RG21"),
    ("RATTACHER_CPT", "SERVICE", "0,n", "UTILISATEUR", "0,1", [],
     "Hiérarchique n:1",
     "Un compte peut être rattaché à un service ; un service compte plusieurs comptes.",
     "RG22"),
    ("INCARNER", "PRATICIEN", "0,1", "UTILISATEUR", "0,1", [],
     "Fonctionnel 1:1",
     "Un compte praticien ou laboratoire est rattaché au praticien qu'il représente.",
     "RG22"),
]

# =====================================================================
#  5. Dependances fonctionnelles et normalisation
# =====================================================================
DEPENDANCES = [
    ("REGION", "codeRegion -> nomRegion"),
    ("DEPARTEMENT", "codeDepartement -> nomDepartement, codeRegion"),
    ("TYPE_STRUCTURE", "codeType -> libelleType, niveauPyramide"),
    ("STRUCTURE_SANITAIRE",
     "codeStructure -> nomStructure, adresseStructure, telStructure, "
     "statutJuridique, dateOuverture, latitude, longitude, codeDepartement, "
     "codeType, codeStructureRef"),
    ("SERVICE", "codeStructure, codeService -> libelleService, capaciteAccueil"),
    ("SPECIALITE", "codeSpecialite -> libelleSpecialite"),
    ("MALADIE", "codeCIM -> libelleMaladie, chapitreCIM, declarObligatoire"),
    ("MEDICAMENT",
     "codeMedicament -> dci, nomCommercial, formeGalenique, dosage, "
     "classeTherap, medicEssentiel"),
    ("TYPE_EXAMEN",
     "codeExamen -> libelleExamen, categorieExamen, uniteMesure, tarifExamen"),
    ("PRATICIEN",
     "matricule -> nomPraticien, prenomPraticien, sexePraticien, "
     "dateNaissPrat, categoriePrat, telPraticien, emailPraticien, "
     "dateRecrutement"),
    ("DETENIR", "matricule, codeSpecialite -> dateObtention"),
    ("AFFECTATION",
     "idAffectation -> matricule, codeStructure, codeService, "
     "dateDebutAffect, dateFinAffect"),
    ("PATIENT",
     "idPatient -> nomPatient, prenomPatient, sexePatient, dateNaissPatient, "
     "telPatient, adressePatient, dateEnregistrement, codeDepartement"),
    ("CONSULTATION",
     "idConsultation -> dateHeureConsult, typeConsultation, motifConsultation, "
     "temperature, poids, taille, tensionSyst, tensionDiast, observation, "
     "coutConsultation, idPatient, matricule, codeStructure, codeService"),
    ("DIAGNOSTIC", "idConsultation, codeCIM -> typeDiagnostic, stadeGravite"),
    ("PRESCRIPTION",
     "idConsultation, codeMedicament -> posologie, dureeTraitement, "
     "quantitePrescrite"),
    ("EXAMEN",
     "idConsultation, codeExamen -> statutExamen, dateRealisation, "
     "valeurResultat, interpretation, matriculeLabo"),
    ("PROFIL", "codeProfil -> libelleProfil, descriptionP"),
    ("UTILISATEUR",
     "idUtilisateur -> login, motDePasseHash, nomComplet, codeProfil, "
     "codeStructure, codeService, matricule, actif, dateCreationCpt, "
     "derniereConnex ; login -> idUtilisateur (clé candidate)"),
]

NORMALISATION = [
    ("1FN", "Tout attribut est atomique et mono-value",
     "Aucune colonne ne contient de liste. Il n'y à ni listeMedicaments dans "
     "CONSULTATION, ni listeSpecialites dans PRATICIEN : les repetitions sont "
     "portées par les relations DETENIR, DIAGNOSTIC, PRESCRIPTION et EXAMEN. "
     "La tension est découpée en deux colonnes, systolique et diastolique, "
     "parce que ce sont bien deux mesures distinctes."),
    ("2FN", "Aucune dépendance partielle d'une clé composée",
     "Trois relations ont une clé composée. Dans PRESCRIPTION, de clé "
     "(idConsultation, codeMedicament), la posologie, la durée et la quantité "
     "dépendent du couple entier : la même molécule n'est pas prescrite de la "
     "même façon à deux patients. La DCI et la forme galénique, qui ne "
     "dépendent que du médicament, restent dans MEDICAMENT. Même raisonnement "
     "pour DIAGNOSTIC et pour EXAMEN, ou le tarif reste dans TYPE_EXAMEN."),
    ("3FN", "Aucune dépendance transitive",
     "Le nom de la région n'est pas recopié dans STRUCTURE_SANITAIRE : il "
     "s'obtient par DEPARTEMENT puis REGION. Le nom de la structure n'est pas "
     "recopie dans CONSULTATION : il s'obtient par SERVICE. Le libelle de la "
     "maladie n'est pas recopié dans DIAGNOSTIC. Une information, un seul "
     "endroit."),
    ("BCNF", "Toute source de dépendance fonctionnelle élémentaire est une clé",
     "Aucun attribut non clé n'en détermine un autre. Le seul cas qui "
     "demandait un examen est UTILISATEUR, ou login est une clé candidate au "
     "même titre que idUtilisateur : la relation reste en BCNF puisque login "
     "est bien une clé, déclarée UNIQUE."),
]

DONNEES_CALCULEES = [
    ("Age du patient", "dateNaissPatient et la date du jour",
     "TIMESTAMPDIFF(YEAR, dateNaissPatient, CURDATE())"),
    ("Indice de masse corporelle", "poids et taille de la consultation",
     "ROUND(poids / (taille * taille), 1)"),
    ("Coût total d'une ordonnance", "quantités et tarifs",
     "SUM(quantitePrescrite * tarif)"),
    ("Nombre de consultations d'un patient", "la table CONSULTATION",
     "COUNT(*) ... WHERE idPatient = ..."),
    ("Taux de positivité d'un examen", "la colonne interpretation",
     "SUM(CASE WHEN interpretation = 'POSITIF' THEN 1 ELSE 0 END) / COUNT(*)"),
]

# =====================================================================
#  6. Contraintes non exprimables en Entite-Association
# =====================================================================
CONTRAINTES_HORS_MCD = [
    ("RG19", "Le praticien doit être affecté au service à la date de la consultation",
     "Déclencheur trg_consultation_avant_insert et trg_consultation_avant_update, "
     "double par un contrôle applicatif. Un MCD sait dire qu'une consultation a "
     "un praticien et un service, mais pas que les deux doivent être compatibles "
     "à une date donnée."),
    ("RG07", "Les périodes d'affectation d'un même praticien ne se chevauchent pas",
     "Déclencheur trg_affectation_avant_insert et trg_affectation_avant_update. "
     "Une contrainte sur des intervalles de dates ne se dessine pas."),
    ("RG15", "Seul un technicien de laboratoire de la structure peut saisir un résultat",
     "Déclencheur trg_examen_avant_update. La contrainte croise la catégorie du "
     "praticien, son affectation et la structure de la consultation."),
    ("RG12", "Au plus un diagnostic principal par consultation",
     "Obtenue SANS déclencheur : une colonne générée vaut 1 pour un diagnostic "
     "principal et NULL sinon, et un index unique sur (idConsultation, "
     "estPrincipal) fait le reste, puisque les valeurs NULL n'entrent pas en "
     "conflit dans un index unique MySQL."),
    ("RG22", "Cohérence entre le profil d'un compte et son rattachement",
     "Déclencheurs trg_utilisateur_avant_insert et trg_utilisateur_avant_update : "
     "un compte praticien ou laboratoire exige un matricule et un service, et le "
     "couple (codeStructure, codeService) est renseigné entièrement ou pas du tout."),
    ("RG04", "Une structure n'est jamais sa propre structure de référence",
     "Déclencheurs trg_structure_avant_insert et trg_structure_avant_update. "
     "Cette règle avait d'abord été écrite en contrainte CHECK, et MySQL 8 l'a "
     "refusée : une colonne soumise à une action référentielle (ici ON DELETE "
     "SET NULL sur codeStructureRef) ne peut pas figurer dans un CHECK, c'est "
     "l'erreur #3823. Le cas est instructif : il montre qu'une règle de gestion "
     "parfaitement exprimable sur le papier peut se heurter à une limite du "
     "SGBD, et qu'il faut alors changer de mécanisme sans changer la règle."),
]

# =====================================================================
#  7. Revue critique du premier MCD (11 novembre 2026)
# =====================================================================
CORRECTIONS = [
    ("Jeu de données en conflit avec la règle RG22",
     "Deux comptes de profil PRAT, dr.thies et dr.dakar, étaient écrits sans "
     "matricule : le générateur cherchait un praticien dans un service précis "
     "et n'en trouvait aucun. Les scripts se chargeaient quand même, parce que "
     "les données étaient importées avant les déclencheurs. Charges dans "
     "l'autre ordre, ils étaient refuses par le déclencheur de RG22.",
     "Le générateur élargit désormais sa recherche aux autres services de la "
     "structure, et s'arrêté avec un message explicite si un compte reste sans "
     "matricule. Les quatre scripts se chargent maintenant dans n'importe quel "
     "ordre, déclencheurs compris. Défaut trouve en rejouant l'ensemble sur un "
     "serveur MySQL, ce que la vérification sur SQLite ne pouvait pas voir."),
    ("Décompte erroné dans l'en-tête",
     "Le premier MCD annonçait 13 entités et 3 liens n:m. Le diagramme en "
     "comptait 12 et 5. L'en-tête a été refaite à partir du diagramme, et non "
     "l'inverse.",
     "Corrige"),
    ("AFFECTER, association porteuse d'une date dans son identifiant",
     "En MERISE, l'identifiant d'une association est la concaténation des "
     "identifiants des entités participantes ; y ajouter dateDebutAffect sort "
     "du formalisme. Au niveau relationnel la clé (matricule, codeStructure, "
     "codeService, dateDebutAffect) aurait pourtant fonctionne, et le cours "
     "lui-même utilise une date dans la clé de VENTE. Le problème était donc "
     "formel, pas fonctionnel.",
     "AFFECTER devient l'entité AFFECTATION. Avantage réel : l'application peut "
     "designer une affectation précise par idAffectation, au lieu de manipuler "
     "quatre colonnes à chaque clôture."),
    ("Interprétation des examens en texte libre",
     "Un champ libre rend tout taux de positivité incalculable : 'positif', "
     "'Positif +', 'POS' et 'présence de trophozoites' ne s'agrègent pas.",
     "La colonne interpretation prend ses valeurs dans une liste fermée de "
     "cinq modalités, imposée par une contrainte CHECK."),
    ("Statistique annoncée mais hors d'atteinte",
     "Le premier MCD promettait un classement des motifs de consultation. Le "
     "motif étant un texte libre, ce classement n'était pas réalisable.",
     "Le classement porte désormais sur les diagnostics CIM-10, qui sont codes. "
     "Le motif reste en texte libre : c'est la plainte du patient, elle a sa "
     "place dans le dossier mais pas dans un tableau statistique."),
    ("Absence des utilisateurs et de leurs profils",
     "Le premier MCD ne modélisait pas les comptes, alors que le projet exige "
     "des vues différentes selon le profil.",
     "Ajout des entités PROFIL et UTILISATEUR, et des règles RG21 et RG22."),
    ("Modèle logique et dépendances fonctionnelles absents",
     "Le MCD ne suffit pas : le cours demande le passage au relationnel et la "
     "démonstration de la normalisation.",
     "Le présent dossier contient le MLD complet, les dépendances "
     "fonctionnelles relation par relation et la justification jusqu'à la BCNF."),
]

# =====================================================================
#  8. Les ecrans, par profil
# =====================================================================
ECRANS = [
    ("connexion", "Connexion", "Tous",
     "Point d'entrée unique. Le mot de passe est comparé à une empreinte "
     "PBKDF2-SHA256 ; aucun mot de passe n'existe en clair dans la base."),
    ("accueil-patients", "Accueil : liste des patients", "Agent d'accueil",
     "Recherche par nom, prénom, identifiant ou téléphone, appuyée sur l'index "
     "ix_patient_nom. L'age affiche est calculé, jamais lu."),
    ("accueil-nouveau", "Accueil : nouveau patient", "Agent d'accueil",
     "Enregistrement d'une fiche. Le contrôle de doublon (RG08) et le "
     "département obligatoire (RG09) sont vérifiés avant écriture."),
    ("accueil-fiche", "Accueil : fiche patient", "Agent d'accueil",
     "Identité administrative seulement. Aucun motif, aucun diagnostic : le "
     "cloisonnement est dans les requêtes, pas seulement à l'écran. La "
     "suppression est tentée puis refusée par la base si des consultations "
     "existent (RG17)."),
    ("praticien-tableau", "Praticien : ma journée", "Praticien",
     "Affectation en cours, consultations du jour, activité mensuelle de la "
     "structure et motifs dominants."),
    ("praticien-dossier", "Praticien : dossier du patient", "Praticien",
     "Chronologie complète des venues, avec le diagnostic principal de chacune."),
    ("praticien-nouvelle", "Praticien : nouvelle consultation", "Praticien",
     "Saisie des constantes vitales, avec calcul de l'IMC à la volée. La RG19 "
     "est vérifiée avant l'enregistrement."),
    ("praticien-consultation", "Praticien : consultation", "Praticien",
     "Écran de travail central : diagnostics CIM-10, ordonnance et examens. "
     "La RG12 empêche un second diagnostic principal, la RG14 un médicament "
     "en double."),
    ("praticien-ordonnance", "Praticien : ordonnance imprimable", "Praticien",
     "Mise en page A4 avec une feuille de style d'impression dédiée : la "
     "navigation et les boutons disparaissent à l'impression."),
    ("labo-file", "Laboratoire : file d'attente", "Technicien de laboratoire",
     "Examens en attente dans SA structure uniquement, le filtre étant dans la "
     "clause WHERE."),
    ("labo-saisie", "Laboratoire : saisie d'un résultat", "Technicien de laboratoire",
     "Valeur mesurée et interpretation choisie dans la liste fermée. "
     "Le résultat devient immédiatement visible pour le praticien."),
    ("stats-tableau", "Responsable : tableau de bord sanitaire", "Responsable",
     "Indicateurs, veille des maladies à déclaration obligatoire, évolution "
     "mensuelle, pyramide des ages, classements et taux de positivité du TDR "
     "paludisme. Aucun nom de patient n'apparaît."),
    ("stats-morbidite", "Responsable : morbidité par région", "Responsable",
     "Première cause de consultation par région, obtenue par une fonction de "
     "fenêtrage, et export CSV directement exploitable dans un tableur."),
    ("stats-activite", "Responsable : activité des structures", "Responsable",
     "Volume, patients distincts, recettes et part des consultations réalisées "
     "hors du département de résidence."),
    ("admin-tableau", "Administration : tableau de bord", "Administrateur",
     "Volumétrie des 19 tables et résultat des six contrôles d'intégrité."),
    ("admin-structures", "Administration : structures", "Administrateur",
     "Offre de soins rangée par région et par niveau de la pyramide, avec la "
     "structure de référence issue de l'association réflexive."),
    ("admin-structure", "Administration : fiche structure", "Administrateur",
     "Services de la structure et équipe affectée à chacun. Illustre "
     "l'identification relative : la clé d'un service est le couple "
     "(codeStructure, codeService)."),
    ("admin-praticiens", "Administration : personnel", "Administrateur",
     "Liste du personnel avec son affectation en cours, et alerte sur les "
     "praticiens sans affectation."),
    ("admin-praticien", "Administration : fiche praticien", "Administrateur",
     "Historique complet des affectations et mutation en une transaction : "
     "clôture de l'ancienne et ouverture de la nouvelle, tout ou rien."),
    ("admin-referentiels", "Administration : référentiels", "Administrateur",
     "Maladies CIM-10, médicaments, examens, découpage territorial et "
     "spécialités."),
    ("admin-utilisateurs", "Administration : comptes", "Administrateur",
     "Les cinq profils et les comptes existants, avec activation et "
     "désactivation."),
    ("admin-qualite", "Administration : qualité des données", "Administrateur",
     "Les six contrôles d'intégrité rejoues en direct. C'est l'écran à montrer "
     "à la soutenance : il prouve que les règles tiennent sur les données "
     "réelles."),
]

# =====================================================================
#  9. Choix techniques
# =====================================================================
CHOIX_TECHNIQUES = [
    ("SGBD", "MySQL 8 sur FreeDB, administre par phpMyAdmin",
     "C'est le SGBD du cours et celui impose par l'énoncé. Les colonnes "
     "générées et les contraintes CHECK, utilisées ici, exigent MySQL 8.0.16 "
     "ou supérieur."),
    ("Accès aux données", "SQL écrit à la main, sans ORM",
     "Le projet porte sur les bases de données : masquer le SQL derrière un "
     "ORM reviendrait à masquer l'objet du cours. Toutes les requêtes sont "
     "regroupées dans suivisante/requetes.py et renvoient à sql/05_requetes.sql."),
    ("Framework web", "Flask",
     "Django imposerait de laisser son ORM créer les tables, alors que le "
     "schéma est gère dans phpMyAdmin comme le demande l'énoncé. Flask se "
     "contente de servir des pages et laisse la base maître du schéma."),
    ("Sécurité des mots de passe", "Empreinte PBKDF2-SHA256, 260 000 itérations",
     "Aucun mot de passe en clair. Une fuite de la table UTILISATEUR ne livre "
     "aucun mot de passe utilisable."),
    ("Injection SQL", "Requêtes préparées, sans exception",
     "Aucune valeur n'est concaténée dans une chaîne SQL. Les seuls fragments "
     "interpolés sont produits par le code lui-même."),
    ("CSRF", "Jeton de session vérifie sur chaque écriture",
     "Toute requête POST sans jeton valide est refusée avec un code 400."),
    ("Interface", "CSS et JavaScript écrits à la main",
     "Ni Bootstrap ni Chart.js : la page se charge sans dépendance extérieure, "
     "ce qui compte sur la connexion d'un poste de santé, et chaque ligne est "
     "explicable. Les graphiques sont des SVG produits par un module de "
     "300 lignes."),
    ("Thème", "Clair et sombre, suivant le réglage du poste",
     "Les couleurs sont définies une seule fois sous forme de variables CSS ; "
     "le thème sombre ne fait que les redéfinir."),
    ("Tests", "61 tests automatises",
     "Ils tournent sur une copie SQLite construite à partir des mêmes scripts "
     "SQL que ceux importes dans phpMyAdmin. Tester le vrai schéma est le seul "
     "moyen pour qu'un test prouve quelque chose."),
    ("Hébergement", "GitHub puis Render, variables d'environnement",
     "Aucun identifiant dans le dépôt : le fichier .env est exclu par "
     ".gitignore et les valeurs de production sont saisies dans Render."),
]

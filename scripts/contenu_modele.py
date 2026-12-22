# -*- coding: utf-8 -*-
"""
Contenu redactionnel du dossier de modelisation.

Ce module ne contient AUCUNE structure technique : les types, les cles,
les contraintes et les index sont lus directement dans sql/01_schema.sql
par scripts/analyser_schema.py. Ici ne figurent que les elements qui
demandent un jugement humain : les commentaires fonctionnels, les regles
de gestion, la lecture des associations, les dependances fonctionnelles
et les choix de conception.
"""

# =====================================================================
#  1. Role de chaque relation
# =====================================================================
ROLES = {
    "REGION": "Referentiel",
    "DEPARTEMENT": "Referentiel",
    "TYPE_STRUCTURE": "Referentiel",
    "STRUCTURE_SANITAIRE": "Operationnelle",
    "SERVICE": "Operationnelle (identification relative)",
    "SPECIALITE": "Referentiel",
    "MALADIE": "Referentiel (CIM-10)",
    "MEDICAMENT": "Referentiel",
    "TYPE_EXAMEN": "Referentiel",
    "PRATICIEN": "Operationnelle",
    "DETENIR": "Association maillee n:m",
    "AFFECTATION": "Entite d'historisation",
    "PATIENT": "Operationnelle",
    "CONSULTATION": "Operationnelle (coeur du modele)",
    "DIAGNOSTIC": "Association maillee n:m",
    "PRESCRIPTION": "Association maillee n:m",
    "EXAMEN": "Association maillee n:m",
    "PROFIL": "Referentiel applicatif",
    "UTILISATEUR": "Operationnelle (securite)",
}

# =====================================================================
#  2. Dictionnaire des donnees : commentaires fonctionnels
#     Le cours impose quatre colonnes : nom, code, type, commentaire.
#     Le nom et le type viennent du schema, le commentaire est ici.
# =====================================================================
COMMENTAIRES = {
    # --- REGION
    "REGION.codeRegion": "Code officiel de la region, sur deux chiffres",
    "REGION.nomRegion": "Nom de la region, unique dans la base",
    # --- DEPARTEMENT
    "DEPARTEMENT.codeDepartement": "Code du departement : les deux chiffres de la region suivis de deux chiffres",
    "DEPARTEMENT.nomDepartement": "Nom du departement",
    "DEPARTEMENT.codeRegion": "Region d'appartenance (association CONTENIR)",
    # --- TYPE_STRUCTURE
    "TYPE_STRUCTURE.codeType": "Code du type de structure",
    "TYPE_STRUCTURE.libelleType": "Libelle : EPS niveaux 1 a 3, centre, poste ou case de sante",
    "TYPE_STRUCTURE.niveauPyramide": "Niveau dans la pyramide sanitaire : 1 peripherique, 2 intermediaire, 3 central",
    # --- STRUCTURE_SANITAIRE
    "STRUCTURE_SANITAIRE.codeStructure": "Identifiant de la structure sanitaire",
    "STRUCTURE_SANITAIRE.nomStructure": "Nom usuel de l'etablissement",
    "STRUCTURE_SANITAIRE.adresseStructure": "Quartier et ville d'implantation",
    "STRUCTURE_SANITAIRE.telStructure": "Telephone de l'accueil",
    "STRUCTURE_SANITAIRE.statutJuridique": "Public, prive ou confessionnel",
    "STRUCTURE_SANITAIRE.dateOuverture": "Date d'ouverture de l'etablissement",
    "STRUCTURE_SANITAIRE.latitude": "Latitude, pour la cartographie des indicateurs",
    "STRUCTURE_SANITAIRE.longitude": "Longitude, pour la cartographie des indicateurs",
    "STRUCTURE_SANITAIRE.codeDepartement": "Departement d'implantation (association SITUER)",
    "STRUCTURE_SANITAIRE.codeType": "Type de structure (association CLASSER)",
    "STRUCTURE_SANITAIRE.codeStructureRef": "Structure de reference, vide au sommet de la pyramide (association reflexive RATTACHER)",
    # --- SERVICE
    "SERVICE.codeStructure": "Structure a laquelle le service appartient : fait partie de la cle",
    "SERVICE.codeService": "Code du service, unique seulement a l'interieur de la structure",
    "SERVICE.libelleService": "Medecine generale, pediatrie, maternite, laboratoire, urgences",
    "SERVICE.capaciteAccueil": "Nombre de places d'accueil du service",
    # --- SPECIALITE
    "SPECIALITE.codeSpecialite": "Code de la specialite medicale",
    "SPECIALITE.libelleSpecialite": "Intitule de la specialite",
    # --- MALADIE
    "MALADIE.codeCIM": "Code de la classification internationale des maladies, 10e revision",
    "MALADIE.libelleMaladie": "Libelle officiel de la maladie",
    "MALADIE.chapitreCIM": "Chapitre de la classification, pour les regroupements statistiques",
    "MALADIE.declarObligatoire": "Vrai si la maladie est a declaration obligatoire : declenche l'alerte sanitaire",
    # --- MEDICAMENT
    "MEDICAMENT.codeMedicament": "Code interne du medicament",
    "MEDICAMENT.dci": "Denomination commune internationale, le nom scientifique de la molecule",
    "MEDICAMENT.nomCommercial": "Nom de marque, facultatif",
    "MEDICAMENT.formeGalenique": "Comprime, sirop, injectable, suppositoire, pommade, gelule, sachet, goutte",
    "MEDICAMENT.dosage": "Dosage par unite de prise",
    "MEDICAMENT.classeTherap": "Classe therapeutique : antipaludeen, antibiotique, antalgique...",
    "MEDICAMENT.medicEssentiel": "Vrai si le medicament figure sur la liste nationale des medicaments essentiels",
    # --- TYPE_EXAMEN
    "TYPE_EXAMEN.codeExamen": "Code du type d'examen",
    "TYPE_EXAMEN.libelleExamen": "Intitule de l'examen",
    "TYPE_EXAMEN.categorieExamen": "Biologie, imagerie, fonctionnel ou autre",
    "TYPE_EXAMEN.uniteMesure": "Unite du resultat quand il est quantitatif ; vide pour un examen qualitatif",
    "TYPE_EXAMEN.tarifExamen": "Tarif courant de l'examen, en francs CFA",
    # --- PRATICIEN
    "PRATICIEN.matricule": "Matricule du personnel soignant",
    "PRATICIEN.nomPraticien": "Nom de famille",
    "PRATICIEN.prenomPraticien": "Prenom",
    "PRATICIEN.sexePraticien": "M ou F",
    "PRATICIEN.dateNaissPrat": "Date de naissance",
    "PRATICIEN.categoriePrat": "Medecin, sage-femme, infirmier ou technicien de laboratoire",
    "PRATICIEN.telPraticien": "Telephone professionnel",
    "PRATICIEN.emailPraticien": "Courriel professionnel, unique s'il est renseigne",
    "PRATICIEN.dateRecrutement": "Date d'entree en fonction",
    # --- DETENIR
    "DETENIR.matricule": "Praticien concerne",
    "DETENIR.codeSpecialite": "Specialite detenue",
    "DETENIR.dateObtention": "Date d'obtention du diplome : propriete portee par l'association",
    # --- AFFECTATION
    "AFFECTATION.idAffectation": "Cle technique de l'affectation, pour la designer sans manipuler quatre colonnes",
    "AFFECTATION.matricule": "Praticien affecte",
    "AFFECTATION.codeStructure": "Structure d'affectation",
    "AFFECTATION.codeService": "Service d'affectation",
    "AFFECTATION.dateDebutAffect": "Premier jour de l'affectation",
    "AFFECTATION.dateFinAffect": "Dernier jour ; vide signifie affectation en cours",
    # --- PATIENT
    "PATIENT.idPatient": "Identifiant attribue au patient lors de son enregistrement",
    "PATIENT.nomPatient": "Nom de famille",
    "PATIENT.prenomPatient": "Prenom",
    "PATIENT.sexePatient": "M ou F",
    "PATIENT.dateNaissPatient": "Date de naissance. L'age n'est jamais stocke : il se calcule (RG16)",
    "PATIENT.telPatient": "Telephone du patient ou de son accompagnant",
    "PATIENT.adressePatient": "Adresse precise a l'interieur du departement de residence",
    "PATIENT.dateEnregistrement": "Date de creation de la fiche",
    "PATIENT.codeDepartement": "Departement de residence (association RESIDER)",
    # --- CONSULTATION
    "CONSULTATION.idConsultation": "Identifiant de la consultation",
    "CONSULTATION.dateHeureConsult": "Date et heure de l'acte",
    "CONSULTATION.typeConsultation": "Premiere visite, suivi ou urgence",
    "CONSULTATION.motifConsultation": "Plainte exprimee par le patient, en texte libre",
    "CONSULTATION.temperature": "Temperature en degres Celsius, entre 30 et 45",
    "CONSULTATION.poids": "Poids en kilogrammes",
    "CONSULTATION.taille": "Taille en metres",
    "CONSULTATION.tensionSyst": "Tension systolique en mmHg",
    "CONSULTATION.tensionDiast": "Tension diastolique en mmHg, toujours inferieure a la systolique",
    "CONSULTATION.observation": "Compte rendu clinique du praticien",
    "CONSULTATION.coutConsultation": "Montant facture pour l'acte, en francs CFA",
    "CONSULTATION.idPatient": "Patient recu (association CONCERNER)",
    "CONSULTATION.matricule": "Praticien ayant realise l'acte (association REALISER)",
    "CONSULTATION.codeStructure": "Structure du service d'accueil (association ACCUEILLIR)",
    "CONSULTATION.codeService": "Service d'accueil (association ACCUEILLIR)",
    # --- DIAGNOSTIC
    "DIAGNOSTIC.idConsultation": "Consultation au cours de laquelle le diagnostic est pose",
    "DIAGNOSTIC.codeCIM": "Maladie diagnostiquee",
    "DIAGNOSTIC.typeDiagnostic": "Principal, secondaire ou suspicion",
    "DIAGNOSTIC.stadeGravite": "Simple, grave ou tres grave",
    "DIAGNOSTIC.estPrincipal": "Colonne generee : vaut 1 pour un diagnostic principal, NULL sinon. Sert uniquement a l'index unique qui garantit la RG12",
    # --- PRESCRIPTION
    "PRESCRIPTION.idConsultation": "Consultation qui porte l'ordonnance",
    "PRESCRIPTION.codeMedicament": "Medicament prescrit",
    "PRESCRIPTION.posologie": "Mode de prise, en clair sur l'ordonnance",
    "PRESCRIPTION.dureeTraitement": "Duree du traitement en jours, de 1 a 365",
    "PRESCRIPTION.quantitePrescrite": "Nombre d'unites delivrees, de 1 a 500",
    # --- EXAMEN
    "EXAMEN.idConsultation": "Consultation a l'origine de la demande",
    "EXAMEN.codeExamen": "Type d'examen demande",
    "EXAMEN.statutExamen": "En attente, realise ou annule",
    "EXAMEN.dateRealisation": "Date et heure de realisation au laboratoire",
    "EXAMEN.valeurResultat": "Valeur mesuree, pour un examen quantitatif",
    "EXAMEN.interpretation": "Positif, negatif, normal, anormal ou non concluant. Liste FERMEE : c'est elle qui rend les taux calculables",
    "EXAMEN.matriculeLabo": "Technicien de laboratoire ayant saisi le resultat",
    # --- PROFIL
    "PROFIL.codeProfil": "Code du profil applicatif",
    "PROFIL.libelleProfil": "Intitule du profil",
    "PROFIL.descriptionP": "Ce que le profil autorise, en une phrase",
    # --- UTILISATEUR
    "UTILISATEUR.idUtilisateur": "Cle technique du compte",
    "UTILISATEUR.login": "Identifiant de connexion, unique",
    "UTILISATEUR.motDePasseHash": "Empreinte PBKDF2-SHA256 du mot de passe. Le mot de passe en clair n'existe nulle part",
    "UTILISATEUR.nomComplet": "Nom affiche dans l'application",
    "UTILISATEUR.codeProfil": "Profil applicatif du compte",
    "UTILISATEUR.codeStructure": "Structure de rattachement ; vide pour un perimetre national",
    "UTILISATEUR.codeService": "Service de rattachement ; vide pour un perimetre national",
    "UTILISATEUR.matricule": "Praticien associe, obligatoire pour les profils praticien et laboratoire",
    "UTILISATEUR.actif": "Vrai si le compte peut se connecter",
    "UTILISATEUR.dateCreationCpt": "Date de creation du compte",
    "UTILISATEUR.derniereConnex": "Date de la derniere connexion reussie",
}

# =====================================================================
#  3. Regles de gestion
# =====================================================================
REGLES = [
    ("RG01", "Le territoire est decoupe en regions, chaque region en departements. Un departement appartient a une seule region."),
    ("RG02", "Une structure sanitaire est implantee dans un et un seul departement."),
    ("RG03", "Chaque structure releve d'un seul type : EPS, centre de sante, poste de sante ou case de sante."),
    ("RG04", "Une structure peut etre rattachee a au plus une structure de reference, et une structure peut servir de reference a plusieurs autres. C'est la pyramide sanitaire."),
    ("RG05", "Une structure est organisee en services. Un service appartient a une seule structure et son code n'est unique qu'a l'interieur de celle-ci."),
    ("RG06", "Un praticien peut detenir plusieurs specialites, chacune avec sa date d'obtention. Une meme specialite est detenue par plusieurs praticiens."),
    ("RG07", "Un praticien est affecte a au moins un service. Chaque affectation est datee et l'historique est conserve. Deux affectations d'un meme praticien ne peuvent pas se chevaucher."),
    ("RG08", "Un patient est enregistre une seule fois et identifie par un numero unique."),
    ("RG09", "Un patient reside dans un et un seul departement."),
    ("RG10", "Une consultation concerne un seul patient, est realisee par un seul praticien et se deroule dans un seul service."),
    ("RG11", "Un patient peut avoir plusieurs consultations. L'historique complet est conserve."),
    ("RG12", "Une consultation donne lieu a zero, un ou plusieurs diagnostics, dont AU PLUS UN diagnostic principal. Chaque diagnostic porte sur une maladie du referentiel CIM-10."),
    ("RG13", "Une meme maladie peut etre diagnostiquee lors de plusieurs consultations."),
    ("RG14", "Une consultation peut donner lieu a des prescriptions de medicaments, avec posologie, duree et quantite. Un meme medicament ne figure qu'une seule fois dans une consultation donnee."),
    ("RG15", "Une consultation peut donner lieu a des examens. Le resultat est saisi par un technicien de laboratoire de la structure, et son interpretation est choisie dans une liste fermee de cinq valeurs."),
    ("RG16", "L'age du patient, l'indice de masse corporelle et tout total calculable ne sont jamais stockes : ce sont des donnees derivees."),
    ("RG17", "Un patient ne peut pas etre supprime tant qu'il possede des consultations."),
    ("RG18", "Les referentiels sont alimentes independamment des consultations et ne sont pas modifiables par l'application courante."),
    ("RG19", "Le praticien d'une consultation doit etre affecte, a la date de celle-ci, au service ou la consultation est realisee."),
    ("RG20", "Deux consultations d'un meme patient ne peuvent pas avoir la meme date et la meme heure."),
    ("RG21", "Chaque utilisateur de l'application possede un et un seul profil, qui determine les ecrans et les donnees auxquels il accede."),
    ("RG22", "Un compte de profil praticien ou laboratoire est obligatoirement rattache a un praticien et a un service."),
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
     "Hierarchique n:1",
     "Une region contient au moins un departement ; un departement appartient a une seule region.",
     "RG01"),
    ("SITUER", "DEPARTEMENT", "0,n", "STRUCTURE_SANITAIRE", "1,1", [],
     "Hierarchique n:1",
     "Un departement abrite plusieurs structures, ou aucune ; une structure est implantee dans un seul departement.",
     "RG02"),
    ("CLASSER", "TYPE_STRUCTURE", "0,n", "STRUCTURE_SANITAIRE", "1,1", [],
     "Hierarchique n:1",
     "Un type qualifie plusieurs structures ; une structure a un seul type.",
     "RG03"),
    ("RATTACHER", "STRUCTURE_SANITAIRE", "0,n", "STRUCTURE_SANITAIRE", "0,1", [],
     "Reflexive n:1",
     "Une structure peut etre rattachee a une structure de reference, qui en chapeaute plusieurs.",
     "RG04"),
    ("ORGANISER", "STRUCTURE_SANITAIRE", "1,n", "SERVICE", "1,1 (R)", [],
     "Lien identifiant",
     "Le (R) signale une identification relative : un service n'existe pas sans sa structure et son identifiant la reprend.",
     "RG05"),
    ("DETENIR", "PRATICIEN", "0,n", "SPECIALITE", "0,n", ["dateObtention"],
     "Maillee n:m",
     "Un praticien peut cumuler plusieurs specialites ; une specialite est partagee par plusieurs praticiens.",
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
     "Hierarchique n:1",
     "Un patient reside dans un seul departement ; un departement compte plusieurs patients.",
     "RG09"),
    ("CONCERNER", "PATIENT", "0,n", "CONSULTATION", "1,1", [],
     "Fonctionnel 1:n",
     "Un patient a plusieurs consultations dans le temps ; une consultation porte sur un seul patient.",
     "RG10, RG11"),
    ("REALISER", "PRATICIEN", "0,n", "CONSULTATION", "1,1", [],
     "Fonctionnel 1:n",
     "Une consultation est realisee par un seul praticien, qui en est responsable.",
     "RG10"),
    ("ACCUEILLIR", "SERVICE", "0,n", "CONSULTATION", "1,1", [],
     "Fonctionnel 1:n",
     "Le service porte le lieu de l'acte ; la structure, le departement et la region s'en deduisent sans redondance.",
     "RG10"),
    ("DIAGNOSTIQUER", "CONSULTATION", "0,n", "MALADIE", "0,n",
     ["typeDiagnostic", "stadeGravite"], "Maillee n:m",
     "Une consultation peut poser plusieurs diagnostics ; une maladie revient dans plusieurs consultations.",
     "RG12, RG13"),
    ("PRESCRIRE", "CONSULTATION", "0,n", "MEDICAMENT", "0,n",
     ["posologie", "dureeTraitement", "quantitePrescrite"], "Maillee n:m",
     "L'ordonnance est portee par l'association : la posologie depend du couple consultation-medicament, de rien d'autre.",
     "RG14"),
    ("DEMANDER", "CONSULTATION", "0,n", "TYPE_EXAMEN", "0,n",
     ["statutExamen", "dateRealisation", "valeurResultat", "interpretation"],
     "Maillee n:m",
     "Le resultat depend de l'examen demande lors d'une consultation precise, pas du referentiel d'examens.",
     "RG15"),
    ("SAISIR", "PRATICIEN", "0,n", "DEMANDER", "0,1", [],
     "Fonctionnel 1:n",
     "Un technicien de laboratoire saisit plusieurs resultats ; un resultat est saisi par un seul technicien.",
     "RG15"),
    ("POSSEDER", "PROFIL", "0,n", "UTILISATEUR", "1,1", [],
     "Hierarchique n:1",
     "Un profil est porte par plusieurs comptes ; un compte a un seul profil.",
     "RG21"),
    ("RATTACHER_CPT", "SERVICE", "0,n", "UTILISATEUR", "0,1", [],
     "Hierarchique n:1",
     "Un compte peut etre rattache a un service ; un service compte plusieurs comptes.",
     "RG22"),
    ("INCARNER", "PRATICIEN", "0,1", "UTILISATEUR", "0,1", [],
     "Fonctionnel 1:1",
     "Un compte praticien ou laboratoire est rattache au praticien qu'il represente.",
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
     "derniereConnex ; login -> idUtilisateur (cle candidate)"),
]

NORMALISATION = [
    ("1FN", "Tout attribut est atomique et mono-value",
     "Aucune colonne ne contient de liste. Il n'y a ni listeMedicaments dans "
     "CONSULTATION, ni listeSpecialites dans PRATICIEN : les repetitions sont "
     "portees par les relations DETENIR, DIAGNOSTIC, PRESCRIPTION et EXAMEN. "
     "La tension est decoupee en deux colonnes, systolique et diastolique, "
     "parce que ce sont bien deux mesures distinctes."),
    ("2FN", "Aucune dependance partielle d'une cle composee",
     "Trois relations ont une cle composee. Dans PRESCRIPTION, de cle "
     "(idConsultation, codeMedicament), la posologie, la duree et la quantite "
     "dependent du couple entier : la meme molecule n'est pas prescrite de la "
     "meme facon a deux patients. La DCI et la forme galenique, qui ne "
     "dependent que du medicament, restent dans MEDICAMENT. Meme raisonnement "
     "pour DIAGNOSTIC et pour EXAMEN, ou le tarif reste dans TYPE_EXAMEN."),
    ("3FN", "Aucune dependance transitive",
     "Le nom de la region n'est pas recopie dans STRUCTURE_SANITAIRE : il "
     "s'obtient par DEPARTEMENT puis REGION. Le nom de la structure n'est pas "
     "recopie dans CONSULTATION : il s'obtient par SERVICE. Le libelle de la "
     "maladie n'est pas recopie dans DIAGNOSTIC. Une information, un seul "
     "endroit."),
    ("BCNF", "Toute source de dependance fonctionnelle elementaire est une cle",
     "Aucun attribut non cle n'en determine un autre. Le seul cas qui "
     "demandait un examen est UTILISATEUR, ou login est une cle candidate au "
     "meme titre que idUtilisateur : la relation reste en BCNF puisque login "
     "est bien une cle, declaree UNIQUE."),
]

DONNEES_CALCULEES = [
    ("Age du patient", "dateNaissPatient et la date du jour",
     "TIMESTAMPDIFF(YEAR, dateNaissPatient, CURDATE())"),
    ("Indice de masse corporelle", "poids et taille de la consultation",
     "ROUND(poids / (taille * taille), 1)"),
    ("Cout total d'une ordonnance", "quantites et tarifs",
     "SUM(quantitePrescrite * tarif)"),
    ("Nombre de consultations d'un patient", "la table CONSULTATION",
     "COUNT(*) ... WHERE idPatient = ..."),
    ("Taux de positivite d'un examen", "la colonne interpretation",
     "SUM(CASE WHEN interpretation = 'POSITIF' THEN 1 ELSE 0 END) / COUNT(*)"),
]

# =====================================================================
#  6. Contraintes non exprimables en Entite-Association
# =====================================================================
CONTRAINTES_HORS_MCD = [
    ("RG19", "Le praticien doit etre affecte au service a la date de la consultation",
     "Declencheur trg_consultation_avant_insert et trg_consultation_avant_update, "
     "double par un controle applicatif. Un MCD sait dire qu'une consultation a "
     "un praticien et un service, mais pas que les deux doivent etre compatibles "
     "a une date donnee."),
    ("RG07", "Les periodes d'affectation d'un meme praticien ne se chevauchent pas",
     "Declencheur trg_affectation_avant_insert et trg_affectation_avant_update. "
     "Une contrainte sur des intervalles de dates ne se dessine pas."),
    ("RG15", "Seul un technicien de laboratoire de la structure peut saisir un resultat",
     "Declencheur trg_examen_avant_update. La contrainte croise la categorie du "
     "praticien, son affectation et la structure de la consultation."),
    ("RG12", "Au plus un diagnostic principal par consultation",
     "Obtenue SANS declencheur : une colonne generee vaut 1 pour un diagnostic "
     "principal et NULL sinon, et un index unique sur (idConsultation, "
     "estPrincipal) fait le reste, puisque les valeurs NULL n'entrent pas en "
     "conflit dans un index unique MySQL."),
    ("RG22", "Coherence entre le profil d'un compte et son rattachement",
     "Declencheurs trg_utilisateur_avant_insert et trg_utilisateur_avant_update : "
     "un compte praticien ou laboratoire exige un matricule et un service, et le "
     "couple (codeStructure, codeService) est renseigne entierement ou pas du tout."),
    ("RG04", "Une structure n'est jamais sa propre structure de reference",
     "Declencheurs trg_structure_avant_insert et trg_structure_avant_update. "
     "Cette regle avait d'abord ete ecrite en contrainte CHECK, et MySQL 8 l'a "
     "refusee : une colonne soumise a une action referentielle (ici ON DELETE "
     "SET NULL sur codeStructureRef) ne peut pas figurer dans un CHECK, c'est "
     "l'erreur #3823. Le cas est instructif : il montre qu'une regle de gestion "
     "parfaitement exprimable sur le papier peut se heurter a une limite du "
     "SGBD, et qu'il faut alors changer de mecanisme sans changer la regle."),
]

# =====================================================================
#  7. Revue critique du premier MCD (11 novembre 2026)
# =====================================================================
CORRECTIONS = [
    ("Jeu de donnees en conflit avec la regle RG22",
     "Deux comptes de profil PRAT, dr.thies et dr.dakar, etaient ecrits sans "
     "matricule : le generateur cherchait un praticien dans un service precis "
     "et n'en trouvait aucun. Les scripts se chargeaient quand meme, parce que "
     "les donnees etaient importees avant les declencheurs. Charges dans "
     "l'autre ordre, ils etaient refuses par le declencheur de RG22.",
     "Le generateur elargit desormais sa recherche aux autres services de la "
     "structure, et s'arrete avec un message explicite si un compte reste sans "
     "matricule. Les quatre scripts se chargent maintenant dans n'importe quel "
     "ordre, declencheurs compris. Defaut trouve en rejouant l'ensemble sur un "
     "serveur MySQL, ce que la verification sur SQLite ne pouvait pas voir."),
    ("Decompte errone dans l'en-tete",
     "Le premier MCD annoncait 13 entites et 3 liens n:m. Le diagramme en "
     "comptait 12 et 5. L'en-tete a ete refaite a partir du diagramme, et non "
     "l'inverse.",
     "Corrige"),
    ("AFFECTER, association porteuse d'une date dans son identifiant",
     "En MERISE, l'identifiant d'une association est la concatenation des "
     "identifiants des entites participantes ; y ajouter dateDebutAffect sort "
     "du formalisme. Au niveau relationnel la cle (matricule, codeStructure, "
     "codeService, dateDebutAffect) aurait pourtant fonctionne, et le cours "
     "lui-meme utilise une date dans la cle de VENTE. Le probleme etait donc "
     "formel, pas fonctionnel.",
     "AFFECTER devient l'entite AFFECTATION. Avantage reel : l'application peut "
     "designer une affectation precise par idAffectation, au lieu de manipuler "
     "quatre colonnes a chaque cloture."),
    ("Interpretation des examens en texte libre",
     "Un champ libre rend tout taux de positivite incalculable : 'positif', "
     "'Positif +', 'POS' et 'presence de trophozoites' ne s'agregent pas.",
     "La colonne interpretation prend ses valeurs dans une liste fermee de "
     "cinq modalites, imposee par une contrainte CHECK."),
    ("Statistique annoncee mais hors d'atteinte",
     "Le premier MCD promettait un classement des motifs de consultation. Le "
     "motif etant un texte libre, ce classement n'etait pas realisable.",
     "Le classement porte desormais sur les diagnostics CIM-10, qui sont codes. "
     "Le motif reste en texte libre : c'est la plainte du patient, elle a sa "
     "place dans le dossier mais pas dans un tableau statistique."),
    ("Absence des utilisateurs et de leurs profils",
     "Le premier MCD ne modelisait pas les comptes, alors que le projet exige "
     "des vues differentes selon le profil.",
     "Ajout des entites PROFIL et UTILISATEUR, et des regles RG21 et RG22."),
    ("Modele logique et dependances fonctionnelles absents",
     "Le MCD ne suffit pas : le cours demande le passage au relationnel et la "
     "demonstration de la normalisation.",
     "Le present dossier contient le MLD complet, les dependances "
     "fonctionnelles relation par relation et la justification jusqu'a la BCNF."),
]

# =====================================================================
#  8. Les ecrans, par profil
# =====================================================================
ECRANS = [
    ("connexion", "Connexion", "Tous",
     "Point d'entree unique. Le mot de passe est compare a une empreinte "
     "PBKDF2-SHA256 ; aucun mot de passe n'existe en clair dans la base."),
    ("accueil-patients", "Accueil : liste des patients", "Agent d'accueil",
     "Recherche par nom, prenom, identifiant ou telephone, appuyee sur l'index "
     "ix_patient_nom. L'age affiche est calcule, jamais lu."),
    ("accueil-nouveau", "Accueil : nouveau patient", "Agent d'accueil",
     "Enregistrement d'une fiche. Le controle de doublon (RG08) et le "
     "departement obligatoire (RG09) sont verifies avant ecriture."),
    ("accueil-fiche", "Accueil : fiche patient", "Agent d'accueil",
     "Identite administrative seulement. Aucun motif, aucun diagnostic : le "
     "cloisonnement est dans les requetes, pas seulement a l'ecran. La "
     "suppression est tentee puis refusee par la base si des consultations "
     "existent (RG17)."),
    ("praticien-tableau", "Praticien : ma journee", "Praticien",
     "Affectation en cours, consultations du jour, activite mensuelle de la "
     "structure et motifs dominants."),
    ("praticien-dossier", "Praticien : dossier du patient", "Praticien",
     "Chronologie complete des venues, avec le diagnostic principal de chacune."),
    ("praticien-nouvelle", "Praticien : nouvelle consultation", "Praticien",
     "Saisie des constantes vitales, avec calcul de l'IMC a la volee. La RG19 "
     "est verifiee avant l'enregistrement."),
    ("praticien-consultation", "Praticien : consultation", "Praticien",
     "Ecran de travail central : diagnostics CIM-10, ordonnance et examens. "
     "La RG12 empeche un second diagnostic principal, la RG14 un medicament "
     "en double."),
    ("praticien-ordonnance", "Praticien : ordonnance imprimable", "Praticien",
     "Mise en page A4 avec une feuille de style d'impression dediee : la "
     "navigation et les boutons disparaissent a l'impression."),
    ("labo-file", "Laboratoire : file d'attente", "Technicien de laboratoire",
     "Examens en attente dans SA structure uniquement, le filtre etant dans la "
     "clause WHERE."),
    ("labo-saisie", "Laboratoire : saisie d'un resultat", "Technicien de laboratoire",
     "Valeur mesuree et interpretation choisie dans la liste fermee. "
     "Le resultat devient immediatement visible pour le praticien."),
    ("stats-tableau", "Responsable : tableau de bord sanitaire", "Responsable",
     "Indicateurs, veille des maladies a declaration obligatoire, evolution "
     "mensuelle, pyramide des ages, classements et taux de positivite du TDR "
     "paludisme. Aucun nom de patient n'apparait."),
    ("stats-morbidite", "Responsable : morbidite par region", "Responsable",
     "Premiere cause de consultation par region, obtenue par une fonction de "
     "fenetrage, et export CSV directement exploitable dans un tableur."),
    ("stats-activite", "Responsable : activite des structures", "Responsable",
     "Volume, patients distincts, recettes et part des consultations realisees "
     "hors du departement de residence."),
    ("admin-tableau", "Administration : tableau de bord", "Administrateur",
     "Volumetrie des 19 tables et resultat des six controles d'integrite."),
    ("admin-structures", "Administration : structures", "Administrateur",
     "Offre de soins rangee par region et par niveau de la pyramide, avec la "
     "structure de reference issue de l'association reflexive."),
    ("admin-structure", "Administration : fiche structure", "Administrateur",
     "Services de la structure et equipe affectee a chacun. Illustre "
     "l'identification relative : la cle d'un service est le couple "
     "(codeStructure, codeService)."),
    ("admin-praticiens", "Administration : personnel", "Administrateur",
     "Liste du personnel avec son affectation en cours, et alerte sur les "
     "praticiens sans affectation."),
    ("admin-praticien", "Administration : fiche praticien", "Administrateur",
     "Historique complet des affectations et mutation en une transaction : "
     "cloture de l'ancienne et ouverture de la nouvelle, tout ou rien."),
    ("admin-referentiels", "Administration : referentiels", "Administrateur",
     "Maladies CIM-10, medicaments, examens, decoupage territorial et "
     "specialites."),
    ("admin-utilisateurs", "Administration : comptes", "Administrateur",
     "Les cinq profils et les comptes existants, avec activation et "
     "desactivation."),
    ("admin-qualite", "Administration : qualite des donnees", "Administrateur",
     "Les six controles d'integrite rejoues en direct. C'est l'ecran a montrer "
     "a la soutenance : il prouve que les regles tiennent sur les donnees "
     "reelles."),
]

# =====================================================================
#  9. Choix techniques
# =====================================================================
CHOIX_TECHNIQUES = [
    ("SGBD", "MySQL 8 sur FreeDB, administre par phpMyAdmin",
     "C'est le SGBD du cours et celui impose par l'enonce. Les colonnes "
     "generees et les contraintes CHECK, utilisees ici, exigent MySQL 8.0.16 "
     "ou superieur."),
    ("Acces aux donnees", "SQL ecrit a la main, sans ORM",
     "Le projet porte sur les bases de donnees : masquer le SQL derriere un "
     "ORM reviendrait a masquer l'objet du cours. Toutes les requetes sont "
     "regroupees dans suivisante/requetes.py et renvoient a sql/05_requetes.sql."),
    ("Framework web", "Flask",
     "Django imposerait de laisser son ORM creer les tables, alors que le "
     "schema est gere dans phpMyAdmin comme le demande l'enonce. Flask se "
     "contente de servir des pages et laisse la base maitre du schema."),
    ("Securite des mots de passe", "Empreinte PBKDF2-SHA256, 260 000 iterations",
     "Aucun mot de passe en clair. Une fuite de la table UTILISATEUR ne livre "
     "aucun mot de passe utilisable."),
    ("Injection SQL", "Requetes preparees, sans exception",
     "Aucune valeur n'est concatenee dans une chaine SQL. Les seuls fragments "
     "interpoles sont produits par le code lui-meme."),
    ("CSRF", "Jeton de session verifie sur chaque ecriture",
     "Toute requete POST sans jeton valide est refusee avec un code 400."),
    ("Interface", "CSS et JavaScript ecrits a la main",
     "Ni Bootstrap ni Chart.js : la page se charge sans dependance exterieure, "
     "ce qui compte sur la connexion d'un poste de sante, et chaque ligne est "
     "explicable. Les graphiques sont des SVG produits par un module de "
     "300 lignes."),
    ("Theme", "Clair et sombre, suivant le reglage du poste",
     "Les couleurs sont definies une seule fois sous forme de variables CSS ; "
     "le theme sombre ne fait que les redefinir."),
    ("Tests", "61 tests automatises",
     "Ils tournent sur une copie SQLite construite a partir des memes scripts "
     "SQL que ceux importes dans phpMyAdmin. Tester le vrai schema est le seul "
     "moyen pour qu'un test prouve quelque chose."),
    ("Hebergement", "GitHub puis Render, variables d'environnement",
     "Aucun identifiant dans le depot : le fichier .env est exclu par "
     ".gitignore et les valeurs de production sont saisies dans Render."),
]

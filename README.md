# SuiviSante

**Conception d'une base de données de suivi des consultations et des patients
dans les structures de santé**

ENSAE Sénégal - ISE 2e année - Bases de données 01 - B. D. DIACK - 2026-2027

- Dépôt GitHub : https://github.com/leer20262027-commits/suivi-sante
- Application en ligne : https://suivi-sante-fvae.onrender.com/

---

## 1. Ce que contient le projet

| Dossier | Contenu |
|---|---|
| `sql/` | Les six scripts SQL : schéma, données, vues, déclencheurs, requêtes, droits |
| `suivisante/` | L'application Flask : accès aux données, sécurité, requêtes, règles de gestion, un blueprint par profil |
| `templates/` | Les gabarits HTML |
| `static/` | La feuille de style et les scripts, écrits a la main |
| `tests/` | 71 tests automatises |
| `scripts/` | Génération du jeu de données, base de démonstration, diagrammes, documents |
| `docs/` | Les livrables en PDF et le MCD en image |
| `captures/` | Les captures d'écran du dossier des écrans |

Chiffres : **19 tables**, **6 vues**, **7 déclencheurs**, **52 requêtes
commentées**, **5 profils d'utilisateur**, **71 tests**.

Jeu de données de démonstration : 520 patients et 1 141 consultations
fictives, reparties sur les 14 régions du Sénégal, avec de vrais codes CIM-10.

---

## 2. Comptes de démonstration

| Identifiant | Mot de passe | Profil |
|---|---|---|
| `admin` | `Admin@2026` | Administrateur |
| `accueil.pikine` | `Accueil@2026` | Agent d'accueil |
| `dr.pikine` | `Praticien@2026` | Praticien |
| `labo.pikine` | `Labo@2026` | Technicien de laboratoire |
| `resp.national` | `Resp@2026` | Responsable sanitaire |

Les autres comptes figurent en commentaire en tête de `sql/02_donnees.sql`.
**Changez ces mots de passe après la soutenance.**

---

## 3. Mise en service, étape par étape

Comptez environ une heure et demie. Chaque phase se termine par un contrôle :
ne passez pas a la suivante tant qu'il n'est pas bon.

### Phase 0 - Vérifier l'outillage (5 min)

Dans Git Bash :

```bash
python --version
git --version
```

Les deux doivent afficher un numéro de version. Si `python` n'est pas reconnu,
utilisez `py` partout a la place.

Il vous faut aussi un compte sur un hébergeur MySQL gratuit (FreeDB par
exemple), un compte GitHub avec un jeton d'accès personnel, et un compte
Render.

---

### Phase 1 - Créer la base MySQL (20 min)

1. Creez une **nouvelle** base MySQL chez votre hébergeur. N'en reutilisez pas
   une d'un autre projet : chaque projet a sa base.
2. Notez dans un fichier texte, en utilisant les boutons de copie plutôt qu'en
   recopiant a la main :

   ```
   Hote         : sql.freedb.tech
   Port         : 3306
   Nom de base  : freedb_XXXXXXXX
   Utilisateur  : u_XXXXXX
   Mot de passe : (celui de la base, pas celui de votre compte)
   ```

   Si le nom de la base est tronque a l'écran, cliquez sur « Copier l'URI » :
   le nom complet est ce qui suit le dernier `/`.
3. **Notez la date du jour.** Sur une offre gratuite, la base est supprimée
   automatiquement au bout de 30 jours, sans sauvegarde.

### Phase 2 - Importer les scripts dans phpMyAdmin (15 min)

Ouvrez phpMyAdmin depuis le tableau de bord de l'hébergeur et connectez-vous
avec l'utilisateur et le mot de passe **de la base**.

1. Dans la colonne de gauche, **cliquez sur le nom de votre base** pour la
   selectionner. Elle doit apparaitre en surbrillance, sinon l'import ira
   ailleurs.
2. Onglet **Importer** → `sql/01_schema.sql` → **Importer**.
   → 19 tables apparaissent a gauche.
3. Recommencez avec `sql/02_donnees.sql`. Le fichier fait environ 570 Ko :
   comptez 10 a 30 secondes.
4. Recommencez avec `sql/03_vues.sql`. → 6 vues apparaissent.
5. `sql/04_declencheurs.sql` est **facultatif**. Collez-le dans l'onglet SQL
   et executez.
   - S'il passe, tant mieux.
   - S'il renvoie **l'erreur #1419** (privilège SUPER), ce n'est pas grave :
     votre base est intacte et les règles concernées sont appliquées par
     l'application. **Notez-le pour la soutenance**, c'est un bon point a
     expliquer.
6. **N'executez pas** `sql/05_requetes.sql` en entier : c'est une
   bibliothèque de requêtes a copier une par une. Il contient aussi des ordres
   volontairement refuses.
7. **N'executez pas** `sql/06_droits.sql` : un hébergement gratuit refuse la
   création de comptes MySQL (erreur #1227). Ce script fait partie du dossier
   de conception.

**Contrôle :** la table `CONSULTATION` doit contenir **1 141 lignes**,
`PATIENT` **520 lignes** et `UTILISATEUR` **13 lignes**.

---

### Phase 3 - Lancer l'application sur votre ordinateur (15 min)

Ouvrez le dossier du projet, clic droit → « Open Git Bash here », puis :

```bash
cp .env.example .env
notepad .env
```

Remplissez le fichier avec vos valeurs, sans espaces ni guillemets autour
du `=` :

```
DB_ENGINE=mysql
DB_HOST=sql.freedb.tech
DB_PORT=3306
DB_NAME=freedb_XXXXXXXX
DB_USER=u_XXXXXX
DB_PASSWORD=le_mot_de_passe_de_la_base
SECRET_KEY=une_longue_chaine_aleatoire_a_vous
FLASK_DEBUG=1
```

Enregistrez, fermez, puis :

```bash
python -m venv venv
source venv/Scripts/activate      # sur Mac ou Linux : source venv/bin/activate
pip install -r requirements.txt
python app.py
```

Ouvrez http://127.0.0.1:5000

**Contrôle :** la page de connexion s'affiche. Avec `admin` / `Admin@2026`, le
tableau de bord indique 14 structures, 520 patients et 1 141 consultations.

Pour arreter : `Ctrl+C`.

#### Travailler sans MySQL

Pour une démonstration hors ligne, sans hébergeur :

```bash
python scripts/demo_sqlite.py
DB_ENGINE=sqlite python app.py
```

#### Lancer les tests

```bash
pip install pytest
python -m pytest tests -q        # attendu : 71 passed
```

---

### Phase 4 - Le scenario a montrer a la soutenance (10 min)

Faites-le dans cet ordre, en vous deconnectant entre chaque compte.

| # | Compte | Ce que vous faites |
|---|---|---|
| 1 | `accueil.pikine` | Enregistrez un patient, département Pikine. Ouvrez sa fiche : aucune donnée médicale n'apparaît. |
| 2 | `dr.pikine` | Patients → cherchez ce patient → **Consulter**. Motif « Fièvre », 39 degrés, poids et taille (l'IMC se calcule tout seul). Enregistrez. |
| 3 | `dr.pikine` | Ajoutez le diagnostic **B50.9 Paludisme** en principal, le médicament **Artemether + lumefantrine**, et demandez le **TDR paludisme**. Cliquez sur **Ordonnance**. |
| 4 | `labo.pikine` | Le TDR est dans la file d'attente → **Saisir** → Positif → Enregistrer. |
| 5 | `dr.pikine` | Rouvrez la consultation : le résultat « Positif » s'affiche. |
| 6 | `resp.national` | Statistiques : indicateurs, veille sanitaire, taux de positivité, export CSV. |
| 7 | `admin` | Structures, Praticiens (ouvrez une fiche pour voir l'historique des affectations), **Qualité des données**. |

Provoquez ensuite les refus, c'est ce qui parle le plus a un correcteur :

- avec `accueil.pikine`, supprimez le patient n°1 → **refuse** (RG17, clé
  etrangere `ON DELETE RESTRICT`) ;
- avec `dr.pikine`, ajoutez un **deuxième diagnostic principal** → **refuse**
  (RG12, index unique sur colonne générée) ;
- prescrivez **deux fois le même médicament** → **refuse** (RG14, clé primaire).

---

### Phase 5 - Publier sur GitHub (10 min)

1. Sur github.com : **+** → **New repository**. Nom : `suivi-sante`,
   visibilite **Public**, ne cochez rien.
2. Dans Git Bash, a la racine du projet :

```bash
git init
git add .
git status
```

**Vérifiez la liste affichee : `.env` et `venv/` ne doivent pas y figurer.**
S'ils apparaissent, arretez-vous : le `.gitignore` n'a pas été pris en compte.

```bash
git commit -m "SuiviSante : base de donnees et application"
git branch -M main
git remote add origin https://github.com/VOTRE_COMPTE/suivi-sante.git
git push -u origin main
```

Si un identifiant est demande, le mot de passe est votre **jeton** `ghp_...`,
pas le mot de passe du compte. Pour le créer : Settings → Developer settings →
Personal access tokens → Tokens (classic) → cochez `repo`.

**Contrôle :** vos fichiers sont sur GitHub, **sans** `.env`.

---

### Phase 6 - Déployer sur Render (15 min)

1. https://dashboard.render.com → **New +** → **Web Service** → dépôt
   `suivi-sante`.
2. Remplissez :

   | Champ | Valeur |
   |---|---|
   | Name | `suivi-sante` |
   | Language | Python 3 |
   | Branch | `main` |
   | Build Command | `pip install -r requirements.txt` |
   | Start Command | `gunicorn app:app --workers 2 --timeout 60` |
   | Instance Type | Free |

3. Dans **Environment Variables**, ajoutez une ligne par variable :

   | Clé | Valeur |
   |---|---|
   | `DB_ENGINE` | `mysql` |
   | `DB_HOST` | `sql.freedb.tech` |
   | `DB_PORT` | `3306` |
   | `DB_NAME` | votre base |
   | `DB_USER` | votre utilisateur |
   | `DB_PASSWORD` | votre mot de passe |
   | `SECRET_KEY` | une longue chaîne aleatoire |
   | `PYTHON_VERSION` | `3.12.7` |

   **N'ajoutez pas `FLASK_DEBUG` sur Render.**

4. Si la section **Advanced** propose un **Health Check Path**, mettez
   `/sante`.
5. **Deploy Web Service**, puis attendez « Your service is live ».

**Contrôle :** `https://votre-service.onrender.com/sante` renvoie
`{"statut":"ok", ...}`, et la page d'accueil accepte `admin` / `Admin@2026`.

Refaites le scenario de la phase 4 sur l'adresse en ligne, puis verifiez dans
phpMyAdmin que le patient crée en ligne figure bien dans la table `PATIENT` :
c'est la preuve que Render écrit dans votre base.

> Sur l'offre gratuite de Render, le service se met en veille après une
> période sans visite. La première ouverture peut prendre une minute.

---

### Phase 7 - Avant de rendre

1. Completez les deux liens en haut de ce fichier, puis :

```bash
git add README.md
git commit -m "Liens GitHub et Render"
git push
```

2. Completez la page de garde des documents PDF : numéro d'équipe, membres,
   liens.
3. **Renommez le document de présentation** avec votre numéro d'équipe, a la
   place de `EQUIPE_XX`.
4. **Sauvegardez la base** avant sa suppression automatique : phpMyAdmin →
   votre base → Exporter → Rapide → SQL → Exécuter. Conservez le fichier.

---

## 4. En cas de problème

| Message | Cause et solution |
|---|---|
| `Access denied for user` | `DB_USER` ou `DB_PASSWORD` faux. Recopiez-les avec le bouton de copie de l'hébergeur. |
| Page « Base de données indisponible » | Variables `DB_*` fausses, ou base expiree. Ouvrez `/sante` pour savoir laquelle manque. |
| `Table '...PATIENT' doesn't exist` | Les scripts ont été importes dans une autre base. Selectionnez la bonne base a gauche avant d'importer. |
| `#1050 Table already exists` | Sans gravite : `01_schema.sql` supprime et recrée les tables, relancez-le. |
| L'import de `02` échoue avec `#1452` | `01` n'a pas été importe avant, ou a échoue. Refaites `01`, puis `02`. |
| `#1419` sur `04_declencheurs.sql` | Normal sur un hébergement gratuit. Le script est facultatif, la base est intacte. |
| `#1227` sur `06_droits.sql` | Normal : la création de comptes MySQL n'est pas autorisee. Ce script reste un livrable de conception. |
| « Jeton de sécurité invalide » | La page était ouverte depuis trop longtemps. Rechargez avec F5. |
| `git push` refuse | Utilisez votre jeton `ghp_...` comme mot de passe. |
| Render reste en « Deploy failed » | Ouvrez l'onglet Logs et lisez les 20 dernieres lignes. |

---

## 5. Les livrables

| Livrable | Fichier |
|---|---|
| Document de présentation (6 pages) | `docs/EQUIPE_XX_SuiviSante_Conception-base-de-donnees-suivi-consultations-patients.pdf` |
| MCD | `docs/MCD_SuiviSante.pdf` et `docs/MCD_SuiviSante.png` |
| Dossier des écrans | `docs/Dossier_des_ecrans_SuiviSante.pdf` |
| Dossier de modélisation | `docs/Dossier_de_modelisation_SuiviSante.pdf` |
| Requêtes SQL | `sql/05_requetes.sql` |
| Lien de l'application | à compléter après la phase 6 |

---

## 6. Reproduire les livrables

```bash
python scripts/generer_donnees.py     # regenere sql/02_donnees.sql
python scripts/demo_sqlite.py         # base de demonstration locale
python scripts/verifier_requetes.py   # execute les requetes de 05_requetes.sql
python scripts/captures.py            # recapture les ecrans
python scripts/documents.py           # reconstruit les quatre PDF
python -m pytest tests -q             # 71 tests
```

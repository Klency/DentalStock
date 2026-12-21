# Déploiement de DentalStock au cabinet

Ce dossier contient les outils et la procédure pour transférer l'application
depuis ton PC de développement vers le PC serveur du cabinet.

## Contenu du dossier

| Fichier | Rôle |
|---|---|
| `INSTRUCTIONS.md` | Ce document (procédure pour le **technicien**) |
| `creer_archive_initiale.bat` | Crée le ZIP pour le **premier** déploiement (inclut `stock.db`, les images **et** `python_embed`) |
| `creer_archive_mise_a_jour.bat` | Crée le ZIP pour une **mise à jour** d'une installation existante (exclut `stock.db` et `static/uploads/`) |
| `installer_mise_a_jour.bat` | Applique un ZIP de mise à jour sur le PC du cabinet (arrêt, sauvegarde, copie, redémarrage) |
| `sources_exe/` | Code source C# + script de compilation des deux exécutables clients (voir plus bas) |

### Côté client final (à la racine du projet)

Le client final ne manipule que **trois** fichiers, tout le reste est de la
maintenance :

| Fichier | Rôle |
|---|---|
| `LISEZMOI.txt` | Mode d'emploi en français simple (à lire en premier) |
| `Installation DentalStock.exe` | **À lancer une seule fois** : installe Python (si absent), configure le pare-feu, crée le raccourci Bureau |
| `DentalStock.exe` | **Usage quotidien** : démarre l'app en silence (icône bleue) et ouvre le navigateur |

Ces deux `.exe` sont de vrais exécutables Windows légers (~20-25 Ko) compilés
avec le compilateur C# fourni avec Windows (.NET Framework), **sans aucun outil
tiers**. Ils ne font qu'orchestrer la logique existante (`tray.py`,
`setup_python_embed.bat`, `configurer_parefeu.bat`) — l'application elle-même
reste du Python/Flask classique, ce qui préserve le mécanisme de mise à jour par
remplacement de fichiers `.py`.

> **Recompiler les `.exe`** (après modification de `sources_exe/*.cs`) :
> double-cliquer sur `deploiement\sources_exe\compiler_exe.bat`. Les exécutables
> et l'icône `dentalstock.ico` sont (re)générés à la racine du projet.

Les deux scripts produisent un fichier ZIP sur ton **Bureau**, avec un nom
horodaté du type `DentalStock_initiale_20260520_1430.zip`.

---

## 1. Premier déploiement (installation initiale)

### Sur le PC de dev

1. Double-clique sur `creer_archive_initiale.bat`
2. Attends la fin (quelques secondes), le ZIP apparaît sur ton Bureau
3. Transfère le ZIP sur le PC cabinet (clé USB, Drive, mail, partage réseau…)

### Sur le PC cabinet — procédure simple (recommandée)

1. **Crée le dossier d'installation** : `C:\Apps\DentalStock\`
   (évite `Documents` ou `Bureau` qui peuvent être synchronisés cloud)
2. **Décompresse le ZIP** dans ce dossier — tu dois voir `DentalStock.exe`
   directement dedans (et pas `DentalStock\DentalStock.exe`)
3. **Double-clique une seule fois sur `Installation DentalStock.exe`**
   L'assistant enchaîne automatiquement :
   - installation de Python autonome **seulement s'il est absent** (l'archive
     initiale contient déjà `python_embed`, donc cette étape est en général
     ignorée — utile surtout si Internet a coupé pendant la copie) ;
   - configuration du pare-feu (une invite UAC apparaît → cliquer **Oui**) ;
   - création d'un raccourci **DentalStock** sur le Bureau ;
   - activation du **démarrage automatique** : un raccourci vers
     `lancer_dentalstock.vbs` est placé dans `shell:startup`, donc l'app se
     lancera toute seule (mode icône, sans navigateur) à chaque ouverture de
     session. Désactivable à tout moment dans **Réglages → Paramètres → Démarrage**.
4. **Démarrer l'app** : double-clique sur le raccourci **DentalStock** du Bureau
   (ou sur `DentalStock.exe`). L'icône bleue apparaît dans la zone de
   notification et le navigateur s'ouvre sur `http://localhost:5000`.
5. **Vérifier l'accès LAN** depuis une tablette/smartphone connectés au
   même Wi-Fi : `http://[IP-DU-PC]:5000` (clic droit sur l'icône bleue →
   *Copier l'adresse LAN*, ou voir `diagnostic_reseau.bat`).

> **Le client final n'a besoin que de l'étape 3 puis 4.** Le `LISEZMOI.txt` à la
> racine résume exactement cela en français simple.

### Procédure manuelle équivalente (dépannage / pas-à-pas)

Les deux `.exe` ne sont que des raccourcis vers ces scripts, qui restent
utilisables directement si besoin :

| Étape | Script manuel équivalent |
|---|---|
| Installer Python autonome | `setup_python_embed.bat` (Internet requis, ~30 Mo) |
| Configurer le pare-feu (TCP 5000) | `configurer_parefeu.bat` (UAC) |
| Démarrer en mode icône système | `lancer_dentalstock.vbs` |
| Démarrer en mode console (logs visibles) | `run.bat` |

### Mode silencieux (icône système, sans fenêtre noire) — recommandé au cabinet

Deux façons de lancer l'app au quotidien :

| Lanceur | Comportement | Quand l'utiliser |
|---|---|---|
| `run.bat` | Fenêtre noire visible, logs en direct | Débogage, premier setup, dépannage |
| `lancer_dentalstock.vbs` | **Aucune fenêtre**, icône bleue avec une croix blanche dans la zone de notification (à côté de l'horloge Windows) | Usage quotidien |

**Avec `lancer_dentalstock.vbs`** :

- Double-clic → l'icône apparaît dans la barre des tâches en bas à droite
- **Clic droit sur l'icône** : menu avec :
  - *Ouvrir DentalStock* — ouvre le navigateur sur `http://localhost:5000`
  - *Copier l'adresse LAN (192.168.X.X)* — met l'URL des tablettes dans le presse-papier
  - *Quitter* — arrête le serveur
- **Double-clic sur l'icône** = même chose que « Ouvrir DentalStock »
- Si tu lances deux fois `lancer_dentalstock.vbs`, la 2e fois ouvre simplement le navigateur sur l'instance déjà en cours (pas de doublon)
- Si quelque chose ne marche pas en mode silencieux, regarde le fichier `tray.log` à la racine du projet — les erreurs y sont écrites

### Démarrage automatique au boot

**Géré automatiquement** par `Installation DentalStock.exe` (activé par défaut) et
**pilotable depuis l'app** : **Réglages → Paramètres → Démarrage**, case
« Lancer DentalStock au démarrage de l'ordinateur ». Cocher/décocher crée ou
retire le raccourci `DentalStock.lnk` dans `shell:startup` de l'utilisateur
courant. Le raccourci pointe vers `lancer_dentalstock.vbs` (démarrage silencieux,
sans ouvrir de navigateur — adapté au boot).

> Méthode manuelle équivalente, si jamais nécessaire : `Win + R` → `shell:startup`
> → y créer un raccourci vers `lancer_dentalstock.vbs`.

### Configuration post-déploiement

- Ouvre **Réglages > Paramètres** :
  - Renseigne le SMTP Gmail (mot de passe d'application)
  - Vérifie le nom du cabinet et la signature
  - Change le mot de passe d'accès si besoin
- Voir la procédure complète d'autres réglages (IP fixe, pare-feu, démarrage
  auto, sauvegardes) dans le message Claude associé au déploiement.

---

## 2. Mise à jour d'une installation existante (procédure simplifiée)

### Sur le PC de dev

1. Double-clique sur `deploiement\creer_archive_mise_a_jour.bat`
2. Le ZIP produit (sur ton Bureau, `DentalStock_maj_AAAAMMJJ_HHMMSS.zip`) ne contient
   **ni `stock.db`, ni `static/uploads/`** : tes données et tes images au cabinet
   sont donc préservées même en cas de fausse manip
3. Transfère le ZIP sur le PC cabinet (USB, mail, Drive…)

### Sur le PC cabinet — Tout-en-un automatique

1. **Glisse-dépose** le ZIP sur `deploiement\installer_mise_a_jour.bat`
   (ou double-clique sur l'installateur puis colle le chemin du ZIP)
2. Le script enchaîne automatiquement :
   - Vérifie que c'est bien un ZIP DentalStock (refuse sinon)
   - Arrête uniquement les processus Python de ce projet (sans toucher
     aux autres apps Python de la machine)
   - Sauvegarde `stock.db` dans `sauvegardes\stock_avant_maj_AAAAMMJJ_HHMMSS.db`
   - Extrait le ZIP en protégeant explicitement `stock.db` et `static\uploads`
     (double sécurité, même si quelqu'un transfère par erreur une archive « initiale »)
   - Met à jour les dépendances Python si `requirements.txt` a changé
   - Redémarre le serveur en mode tray (`lancer_dentalstock.vbs` si présent,
     sinon `run.bat`)
3. Tu vois s'afficher un récapitulatif et le nom du fichier de sauvegarde
   à utiliser en cas de besoin de rollback

### En cas de problème — Rollback

Si la nouvelle version ne marche pas comme attendu :

1. **Quitter** le serveur (clic droit sur l'icône tray → Quitter)
2. **Restaurer la sauvegarde** :
   ```
   copy sauvegardes\stock_avant_maj_AAAAMMJJ_HHMMSS.db stock.db
   ```
3. Si le code lui-même est en cause (pas juste la base), restaurer
   également depuis une archive précédente du code complet
4. Relancer `lancer_dentalstock.vbs`

### Si la mise à jour a modifié `requirements.txt`

L'installateur le détecte et met à jour les dépendances automatiquement. Aucune
action manuelle requise.

Si pour une raison quelconque les dépendances sont cassées, supprime le dossier
`venv\` et relance `run.bat` : il reconstruit l'environnement complet.

---

## 3. Restauration en cas de problème

Si la mise à jour casse quelque chose et que tu veux revenir en arrière :

1. Arrête le serveur
2. Restaure ta sauvegarde de `stock.db` (renomme-la en `stock.db`)
3. Si nécessaire, restaure aussi une archive précédente du code complet
4. Relance `run.bat`

Le dossier `sauvegardes\` (créé automatiquement par `sauvegarde_db.bat` planifié
quotidiennement) contient les copies datées de `stock.db` — c'est ta filet de
sécurité principale.

---

## 4. Publier et distribuer via GitHub (Releases)

Le dépôt GitHub sert à **distribuer** l'application : les nouveaux cabinets la
téléchargent, et les mises à jour y sont publiées sous forme de **Releases**
(versions datées, avec un ZIP attaché).

> ⚠️ GitHub **ne met pas à jour** une installation existante tout seul. Une app
> installée n'est pas un clone git : on continue d'utiliser le ZIP de mise à jour
> + « Réglages → Mettre à jour » (section 2). GitHub est simplement l'endroit où
> l'on **dépose** et où l'utilisateur **récupère** ce ZIP.

### a) Publier une nouvelle version

Sur le PC de dev, une fois les modifications **testées** :

1. **Versionne le code source** (le dépôt reste à jour) :
   ```
   git add -A
   git commit -m "Description des changements"
   git push
   ```
2. **Fabrique le ZIP de mise à jour** : double-clique sur
   `deploiement\creer_archive_mise_a_jour.bat` → ZIP horodaté sur le Bureau
   (ni `stock.db` ni `static/uploads/` dedans).
3. **Crée la Release sur GitHub** :
   - Page du dépôt → onglet **« Releases »** → **« Draft a new release »**.
   - **Tag** : un numéro de version, ex. `v1.1.0` (choisir « Create new tag on publish »).
   - **Titre** + notes : ce qui change, en clair pour l'utilisateur.
   - **Attache le ZIP** de mise à jour (zone « Attach binaries by dropping them here »).
   - **« Publish release »**.

### b) Installer la mise à jour sur un cabinet

1. Télécharger le ZIP depuis la page de la Release (section « Assets »).
2. L'appliquer comme d'habitude : **Réglages → Mettre à jour** dans l'app, ou
   glisser le ZIP sur `deploiement\installer_mise_a_jour.bat`.
3. Les données (`stock.db`) et les images sont préservées (voir section 2).

> **Convention de versions (SemVer)** — `vMAJEUR.MINEUR.CORRECTIF` :
> le dernier chiffre pour un correctif, le deuxième pour une nouvelle
> fonctionnalité, le premier pour un changement majeur/incompatible.

### c) Première mise en ligne (une seule fois)

L'initialisation du dépôt (création sur GitHub, `git init`, premier commit,
`git push`) est décrite dans le **README** et a déjà été préparée sur le PC de
dev. Les publications suivantes se limitent au point **a)** ci-dessus.

---

## Ce qui n'est jamais inclus dans les archives

Quel que soit le script utilisé, ces éléments ne sont **jamais** copiés
(robocopy `/XD` et `/XF`) :

- `venv\` — environnement Python (recréé à chaque PC)
- `__pycache__\` (à tous les niveaux) — cache compilé Python
- `sauvegardes\` — anciennes sauvegardes locales, inutiles à transférer
- `.git\`, `.vscode\`, `.idea\` — dossiers d'outils de dev
- `*.pyc`, `Thumbs.db`, `.DS_Store` — fichiers générés
- `scripts\import_data.json` — fichier temporaire d'import xlsx

---

## Diagnostic en cas de souci

### « Python n'est pas reconnu »
Réinstalle Python en cochant **« Add Python to PATH »**.

### « pip install échoue »
Le PC du cabinet n'a peut-être pas accès à Internet pour télécharger les
dépendances. Solutions :
- Brancher temporairement Internet
- OU copier le dossier `venv\` du PC dev (uniquement si même OS Windows 64-bit)

### « Address already in use »
Le port 5000 est déjà occupé. Soit une instance précédente tourne encore
(ferme toutes les fenêtres `cmd`), soit un autre logiciel utilise ce port
(rare). Modifier `run.bat` pour utiliser un autre port : remplacer `5000`
par `5001` dans la ligne `waitress-serve`.

### Le navigateur affiche un page blanche / erreur
Regarde la fenêtre noire `run.bat` : les erreurs Python s'y affichent.
Note l'erreur et envoie-la — c'est la trace la plus utile pour diagnostiquer.

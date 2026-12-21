# DentalStock

**Gestion de stock pour cabinet dentaire** — application web légère (Python / Flask),
**100 % locale** (réseau du cabinet, aucune donnée envoyée sur Internet), pensée
pour être utilisée depuis le PC du cabinet **et** les tablettes / ordinateurs
connectés au même Wi-Fi.

> Interface entièrement en français. Un seul mot de passe partagé pour tout le cabinet.

---

## Fonctionnalités

- **Inventaire** : articles avec quantité, seuils min/max, unité, photo, catégories.
- **Boutons +/-** rapides (adaptés tablette) pour les entrées/sorties de stock.
- **Alertes** : statut *OK / stock bas / à commander* calculé automatiquement.
- **Commandes fournisseurs par e-mail** (Gmail) : brouillon pré-rempli, envoi en
  un clic, ou « forcer la validation » si la commande part par un autre moyen.
- **Conditionnement personnalisable** par couple article↔fournisseur
  (« paquet », « carton », « blister »… de N unités), repris dans la commande.
- **Suivi « commande en cours »** : un article commandé sort de « À commander »
  et affiche la quantité attendue, jusqu'à réception.
- **Réception** totale ou **partielle**, avec ajustement automatique du stock ;
  possibilité d'**annuler une ligne** (fournisseur en rupture) pour la remettre
  dans « À commander ».
- **Ajout d'article à la volée** pendant la préparation d'une commande
  (recherche par nom, référence ou catégorie).
- **Fournisseurs, catégories, historique des commandes.**
- **Sauvegardes** de la base + **import** depuis un fichier Excel (.xlsx).
- **Mode icône** (zone de notification Windows) et **démarrage automatique**.

---

## Installation rapide (utilisateur final, Windows)

> Aucune compétence technique requise. Un seul fichier à télécharger, une
> connexion Internet le temps de l'installation.

1. Ouvrir l'onglet **[Releases](../../releases)** du dépôt et télécharger le fichier
   **`DentalStock-Installateur.exe`** (dans *Assets*).
2. **Double-cliquer** dessus. Une fenêtre d'installation s'ouvre : cliquer sur
   **« Installer »** (laisser le dossier proposé par défaut). L'installeur
   télécharge l'application, configure le pare-feu et crée les raccourcis
   automatiquement — avec une barre de progression, sans fenêtre technique.
3. À la fin, cliquer sur **« Lancer DentalStock »**. Au quotidien, utiliser le
   raccourci **DentalStock** créé sur le Bureau.

> 🛡️ L'exécutable n'étant pas signé numériquement, Windows peut afficher au
> premier lancement *« Windows a protégé votre ordinateur »* →
> **Informations complémentaires → Exécuter quand même**. C'est sans danger
> (c'est votre propre logiciel).

➡️ Mode d'emploi détaillé : **[`LISEZMOI.txt`](LISEZMOI.txt)**.

Au tout premier démarrage, la base de données est **créée vide automatiquement** :
vous commencez sur une installation saine.

### Accès depuis une tablette / un autre ordinateur du cabinet

Sur le PC où tourne DentalStock : **clic droit sur l'icône bleue** (en bas à
droite) → **« Copier l'adresse LAN »**. Vous obtenez une adresse du type
`http://192.168.1.23:5000` à saisir dans le navigateur de la tablette (connectée
au même Wi-Fi).

---

## Sécurité & réseau — à lire

- **Usage LAN uniquement.** N'exposez **jamais** le port `5000` directement sur
  Internet. Pour un accès à distance, passez par un **VPN**.
- **Mot de passe par défaut : `1234`** → changez-le immédiatement dans
  **Réglages → Paramètres**. La valeur réelle est stockée dans la base locale.
- La **clé de signature des sessions** (`SECRET_KEY`) est **générée
  automatiquement et localement** à chaque installation (fichier `.secret_key`,
  non versionné). Rien de secret n'est présent dans le code publié.
- Le **mot de passe SMTP Gmail** doit être un *mot de passe d'application*
  (16 caractères) ; il est saisi dans Réglages et stocké dans la base locale.
- La base (`stock.db`), les images (`static/uploads/`) et les sauvegardes
  restent **sur votre machine** et ne sont jamais incluses dans le dépôt.

---

## Installation pour développeur

```bash
git clone https://github.com/Klency/DentalStock.git
cd DentalStock

python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux

pip install -r requirements.txt
python app.py                  # http://localhost:5000
```

La base `stock.db` est créée vide au premier lancement. Votre base de test reste
locale (elle est ignorée par git), elle ne sera jamais poussée.

**Tests** (fumée) :

```bash
python scripts/smoke_commande_en_cours.py
python scripts/smoke_annuler_ligne.py
python scripts/smoke_ajout_item_commande.py
python scripts/smoke_paquet_libelle.py
# ... (voir le dossier scripts/)
```

**Production locale** (serveur WSGI Waitress) : `run.bat`, ou mode icône
silencieux `lancer_dentalstock.vbs`.

**Recompiler les exécutables Windows** (après modif de `deploiement/sources_exe/*.cs`) :
double-cliquer sur `deploiement\sources_exe\compiler_exe.bat` (utilise le
compilateur C# fourni avec Windows, aucun outil tiers).

---

## Distribution hors-ligne (optionnel)

Pour livrer un cabinet **sans Internet**, générez une archive qui embarque le
Python autonome : `deploiement\creer_archive_initiale.bat` (produit un ZIP sur le
Bureau, avec `python_embed`). Voir `deploiement/INSTRUCTIONS.md`.

---

## Structure du projet

| Élément | Rôle |
|---|---|
| `app.py`, `wsgi.py`, `config.py` | Application Flask, point d'entrée, configuration |
| `models.py`, `migrations.py` | Modèle de données (SQLite) + migrations maison idempotentes |
| `routes/` | Pages : items, fournisseurs, catégories, commandes, paramètres, sauvegarde |
| `templates/`, `static/` | Interface (HTML/Bootstrap) et ressources |
| `*.exe`, `*.ico`, `*.bat`, `*.vbs` | Lanceurs et outils Windows (installation, démarrage, maintenance) |
| `deploiement/` | Outils technicien : archives, mise à jour, sources C# des `.exe` |
| `scripts/` | Tests de fumée et import xlsx |

---

## Sauvegardes & mise à jour

- **Sauvegarde** : Réglages → Sauvegarde & export (ou `sauvegarde_db.bat`).
  Pensez à sauvegarder **`stock.db` + `static/uploads/`** (vos données + images).
- **Mise à jour** : dans l'app, Réglages → *Mettre à jour* (déposer le ZIP de
  mise à jour), ou glisser le ZIP sur `deploiement\installer_mise_a_jour.bat`.
  Vos données ne sont jamais écrasées.
- **Où récupérer les mises à jour** : dans l'onglet **Releases** de ce dépôt
  GitHub. Chaque version y publie un ZIP de mise à jour à télécharger puis à
  appliquer comme ci-dessus. ⚠️ Une installation **ne se met pas à jour toute
  seule** depuis GitHub : GitHub distribue le ZIP, c'est l'app qui l'applique.
  Détail du circuit côté développeur : `deploiement/INSTRUCTIONS.md`.

---

## Licence

Distribué sous licence **MIT** — voir le fichier [`LICENSE`](LICENSE).

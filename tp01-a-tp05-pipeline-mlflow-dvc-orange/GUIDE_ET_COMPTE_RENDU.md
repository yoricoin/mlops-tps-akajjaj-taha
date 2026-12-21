# TP 1 — Découvrir la boîte à outils MLOps
**Déploiement d'Applications Intelligentes · MLOps**

---

## Table des Matières
1. [Vue d'Ensemble du Projet](#1-vue-densemble-du-projet)
2. [Explication Détaillée de Chaque Commande](#2-explication-détaillée-de-chaque-commande)
   - [Phase 0 : Initialisation et Environnement](#phase-0--initialisation-et-environnement)
   - [Étape 1 : Génération des Données Synthétiques](#étape-1--génération-des-données-synthétiques)
   - [Étape 2 : Serveur de Suivi MLflow](#étape-2--serveur-de-suivi-mlflow)
   - [Étape 3 : Entraînement Instrumenté avec Autologging](#étape-3--entraînement-instrumenté-avec-autologging)
   - [Étape 4 : Série d'Exécutions et Comparaison](#étape-4--série-dexécutions-et-comparaison)
   - [Étape 5 : Enregistrement dans le Registre de Modèles](#étape-5--enregistrement-dans-le-registre-de-modèles)
   - [Étape 6 : Rechargement du Modèle par son Alias](#étape-6--rechargement-du-modèle-par-son-alias)
   - [Étape 7 : Versioning des Données avec DVC](#étape-7--versioning-des-données-avec-dvc)
   - [Étape 8 : Automatisation Complète](#étape-8--automatisation-complète)
3. [Résultats Obtenus](#3-résultats-obtenus)
4. [Réponses aux Questions du Compte Rendu](#4-réponses-aux-questions-du-compte-rendu)
5. [Comment Consulter l'Interface Web (Edge / Navigateur)](#5-comment-consulter-linterface-web-edge--navigateur)

---

## 1. Vue d'Ensemble du Projet

Ce TP met en place le socle d'outillage MLOps utilisé pour l'ensemble du module :
- **Suivi des expérimentations (Experiment Tracking)** avec **MLflow**.
- **Gestion des versions de modèles (Model Registry)** et déploiement par alias (`@production`).
- **Gestion et versioning des jeux de données volumineux** avec **DVC (Data Version Control)** combiné à **Git**.
- **Automatisation** de la chaîne de traitement complète par script (`run_tp1.ps1` / `run_tp1.sh`).

---

## 2. Explication Détaillée de Chaque Commande

### Phase 0 : Initialisation et Environnement

#### `mkdir tp-mlops; cd tp-mlops`
- **`mkdir tp-mlops`** (*Make Directory*) : Crée un répertoire de travail isolé nommé `tp-mlops`.
- **`;`** : Opérateur PowerShell qui permet de séquencer deux commandes à la suite.
- **`cd tp-mlops`** (*Change Directory*) : Positionne le terminal dans le répertoire créé pour exécuter les instructions suivantes.

#### `python -m venv .venv` (ou `py -m venv .venv`)
- **`python` / `py`** : Lance l'interpréteur Python du système.
- **`-m venv`** : Exécute le module standard Python `venv` destiné à créer un environnement virtuel.
- **`.venv`** : Nom du dossier cible contenant l'environnement virtuel.
- **À quoi ça sert ?** : Isole complètement les paquets et dépendances de ce TP du reste de la machine. Cela évite les conflits de versions entre bibliothèques et garde le système propre.

#### `.venv\Scripts\Activate.ps1`
- Exécute le script d'activation de l'environnement virtuel pour PowerShell.
- **À quoi ça sert ?** : Modifie temporairement la variable d'environnement `PATH` de la session de terminal pour faire pointer `python` et `pip` vers `.venv\Scripts\`. L'invite du terminal affiche alors le préfixe `(.venv)`.
- *Note en cas de blocage d'exécution sur Windows* : `Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned` autorise l'exécution des scripts locaux dans la session active sans altérer la sécurité globale du système.

#### `pip install --upgrade pip -q`
- Met à jour le gestionnaire de paquets `pip` vers sa dernière version stable.
- L'option **`-q`** (*quiet*) réduit la verbosité des logs dans le terminal.

#### `pip install mlflow dvc scikit-learn pandas numpy joblib`
Installe l'écosystème MLOps et Data Science nécessaire :
- **`mlflow`** : Plateforme de référence pour le cycle de vie ML (tracking des runs, métriques, artefacts, registre de modèles).
- **`dvc`** (*Data Version Control*) : Outil de versioning de données et pipelines ML connecté à Git.
- **`scikit-learn`** : Bibliothèque de Machine Learning (algorithme `RandomForestClassifier`, métrique F1-score, fonction `train_test_split`).
- **`pandas`** : Manipulation et structuration de données tabulaires (DataFrame, exportation CSV).
- **`numpy`** : Calcul scientifique matriciel et génération de nombres pseudo-aléatoires.
- **`joblib`** : Sérialisation et chargement optimisés d'objets Python volumineux en mémoire.

#### `New-Item -ItemType Directory -Force data, models, src | Out-Null`
- **`New-Item`** : Cmdlet PowerShell pour créer des fichiers ou dossiers.
- **`-ItemType Directory`** : Indique que l'on crée des répertoires.
- **`-Force`** : Ne génère pas d'erreur si l'un des dossiers existe déjà (idempotence).
- **`data, models, src`** : Crée simultanément les trois dossiers d'architecture :
  - `data/` : Répertoire de stockage des fichiers de données.
  - `models/` : Répertoire réservé aux artefacts de modèles.
  - `src/` : Répertoire du code source applicatif.
- **`| Out-Null`** : Masque la sortie console pour garder un terminal lisible.

#### `mlflow --version` et `dvc --version`
- Vérifient que les binaires de MLflow et DVC sont correctement installés et accessibles dans le PATH de l'environnement virtuel.

---

### Étape 1 : Génération des Données Synthétiques

#### `python donnees.py`
Exécute le script Python qui synthétise 5000 transactions bancaires pour la détection de fraudes.

Détail des lignes clés du script :
- **`rng = np.random.default_rng(7)`** : Instancie le générateur de nombres aléatoires avec une graine (*seed*) fixée à 7. **Rôle MLOps capital** : garantit que le jeu de données généré est strictement identique sur toutes les machines de la promo (reproductibilité).
- **`montant = np.round(rng.lognormal(6.2, 1.1, n), 2)`** : Modélise les montants avec une distribution log-normale (réalité financière : une grande majorité de petits paiements et quelques rares très gros montants).
- **`anciennete = rng.integers(0, 120, n)`** : Simule l'ancienneté du compte bancaire en mois.
- **`freq = rng.poisson(3, n) + 1`** : Nombre de transactions effectuées par le client sur 24h.
- **`nuit = rng.binomial(1, 0.18, n)`** : Variable binaire indiquant si la transaction a lieu la nuit (0h - 5h).
- **`score = 2.2*(np.log10(montant)-3.0) - anciennete/60 + (freq-3)/3 + nuit*1.2`** : Règle métier pondérant les facteurs de risque.
- **`fraude = ((score + rng.normal(0, 0.35, n)) > 0.6).astype(int)`** : Ajoute du bruit gaussien et applique un seuil pour créer le label `fraude` (0 = légitime, 1 = suspect).
- **`pd.DataFrame(...).to_csv('data/transactions.csv', index=False)`** : Sauvegarde le jeu de données dans `data/transactions.csv` sans index numérique additionnel.

*Résultat attendu et validé* : `data/transactions.csv ecrit : 5000 lignes, 568 fraudes`.

---

### Étape 2 : Serveur de Suivi MLflow

#### `mlflow server --host 127.0.0.1 --port 5000 --backend-store-uri sqlite:///mlflow.db --default-artifact-root ./mlartifacts`
Démarre le serveur local de tracking et l'interface utilisateur web MLflow.
- **`--host 127.0.0.1`** : Lie le serveur à l'interface locale (localhost).
- **`--port 5000`** : Port d'écoute TCP (accessible via `http://127.0.0.1:5000`).
- **`--backend-store-uri sqlite:///mlflow.db`** : Stocke l'ensemble des métadonnées (noms des runs, paramètres, valeurs des métriques, tags) dans une base de données relationnelle locale SQLite `mlflow.db`. **Point clé** : le Model Registry de MLflow exige obligatoirement une base SQL (les versions récentes refusent le stockage simple sur fichiers `mlruns`).
- **`--default-artifact-root ./mlartifacts`** : Dossier local où sont conservés les fichiers lourds (modèles sérialisés, environnements conda, schémas de données).

---

### Étape 3 : Entraînement Instrumenté avec Autologging

#### `python src/train.py 200 8`
Lance un premier entraînement d'une Forêt Aléatoire avec `n_estimators=200` et `max_depth=8`.

Détail des fonctions MLflow utilisées dans `src/train.py` :
- **`mlflow.set_tracking_uri('http://127.0.0.1:5000')`** : Connecte le script au serveur de tracking démarré à l'étape 2.
- **`mlflow.set_experiment('tp1-decouverte')`** : Crée (ou sélectionne) l'expérience nommée `tp1-decouverte`. Tous les runs seront regroupés sous cette bannière.
- **`mlflow.sklearn.autolog()`** : **Fonction magique de MLflow**. Elle intercepte l'appel à `.fit()` de Scikit-Learn et journalise automatiquement :
  - Tous les hyperparamètres de l'algorithme (`criterion`, `max_depth`, `n_estimators`, etc.).
  - Les métriques d'entraînement.
  - L'artefact du modèle sérialisé ainsi que sa signature (types d'entrées et de sortie) et ses dépendances logicielles.
- **`with mlflow.start_run(run_name=f'rf-{n_estimators}-{max_depth}'):`** : Initialise un run avec un nom clair et explicite pour le retrouver facilement dans l'UI.
- **`f1 = f1_score(yte, m.predict(Xte))`** : Calcule le score F1 sur l'ensemble de test (25% des données).
- **`mlflow.log_metric('f1_test', f1)`** : Journalise explicitement la métrique personnalisée `f1_test` pour permettre la comparaison dans l'interface.

*Résultat attendu et validé* : `F1 = 0.8549`.

---

### Étape 4 : Série d'Exécutions et Comparaison

#### `foreach ($p in '100 4', '200 8', '300 12', '500 16', '600 24') { ... }`
Boucle PowerShell qui itère sur 5 configurations d'hyperparamètres `(n_estimators, max_depth)` :
- **`$a = $p -split ' '`** : Découpe la chaîne pour isoler `$a[0]` (arbres) et `$a[1]` (profondeur).
- **`python src/train.py $a[0] $a[1]`** : Exécute l'entraînement pour chaque couple et transmet les métriques au serveur MLflow.

Scores F1 obtenus :
- `rf-100-4` : **0.6634** (sous-apprentissage / modèle trop simple)
- `rf-200-8` : **0.8549**
- `rf-300-12` : **0.8636**
- `rf-500-16` : **0.8669** (Meilleur score F1)
- `rf-600-24` : **0.8636** (Le gain plafonne et commence à stagner/régresser)

---

### Étape 5 : Enregistrement dans le Registre de Modèles

#### Script d'enregistrement et d'affectation d'alias
```python
import mlflow
from mlflow import MlflowClient

mlflow.set_tracking_uri('http://127.0.0.1:5000')
RUN_ID = 'dbf12600e423431e8806eddac446a001'  # ID du run rf-500-16

# 1. Enregistrement dans le catalogue
mv = mlflow.register_model(f'runs:/{RUN_ID}/model', 'fraude-tp1')

# 2. Attribution de l'alias de production
MlflowClient().set_registered_model_alias('fraude-tp1', 'production', mv.version)
```
- **`mlflow.register_model(...)`** : Enregistre le modèle sauvegardé dans les artefacts du run sous un nom officiel de modèle (`fraude-tp1`). Crée la version 1.
- **`MlflowClient().set_registered_model_alias(...)`** : Associe le label `@production` à la version créée.
- **À quoi ça sert ?** : Remplace les transferts informels de fichiers `.pkl` par un registre centralisé, tracé et gouverné.

---

### Étape 6 : Rechargement du Modèle par son Alias

#### `m = mlflow.pyfunc.load_model('models:/fraude-tp1@production')`
- Charge en mémoire le modèle pointé par l'alias `@production`, sans spécifier de chemin de fichier sur le disque ni de numéro de version en dur.
- **`m.predict(X)`** : Exécute une prédiction sur une nouvelle transaction :
  ```python
  X = pd.DataFrame(
      [{'montant': 8500.0, 'anciennete': 3, 'freq_24h': 9, 'nuit': 1}]
  )
```
- *Résultat obtenu* : `prediction : [1]` (la transaction est classée comme frauduleuse).

---

### Étape 7 : Versioning des Données avec DVC

#### `git init`
- Initialise un dépôt Git local dans le dossier `tp-mlops`.

#### `dvc init`
- Initialise DVC au-dessus de Git. DVC crée le sous-dossier `.dvc/` et un fichier `.dvcignore`.

#### `dvc add data/transactions.csv`
- **Rôle fondamental** :
  1. Calcule l'empreinte MD5 du fichier `data/transactions.csv`.
  2. Déplace les données dans le cache interne de DVC (`.dvc/cache`).
  3. Crée le fichier pointeur léger `data/transactions.csv.dvc`.
  4. Ajoute automatiquement `data/transactions.csv` dans `data/.gitignore` pour que Git ignore le fichier volumineux.

#### `Get-Content data/transactions.csv.dvc`
Affiche le contenu du fichier pointeur :
```yaml
outs:
  - md5: cf9f6f86c141e7df32c61715c493483f
    size: 85902
    hash: md5
    path: transactions.csv
```

#### `(Get-Item data/transactions.csv.dvc).Length`
- Mesure la taille du fichier pointeur : **~100 octets**.
- Un fichier de 85 Ko (ou plusieurs Go dans un projet réel) est représenté dans Git par un simple pointeur textuel de 100 octets.

---

### Étape 8 : Automatisation Complète

#### `.\run_tp1.ps1` (ou `./run_tp1.sh`)
- Exécute en une commande unique l'ensemble de la chaîne : génération du dataset puis entraînement séquentiel des 5 modèles avec transmission automatique à MLflow.

---

## 3. Résultats Obtenus

| Run Name | `n_estimators` | `max_depth` | Score F1 Test | Observation |
|---|---|---|---|---|
| `rf-100-4` | 100 | 4 | 0.6634 | Modèle sous-ajusté (profondeur insuffisante) |
| `rf-200-8` | 200 | 8 | 0.8549 | Forte progression |
| `rf-300-12` | 300 | 12 | 0.8636 | Bonne convergence |
| `rf-500-16` | 500 | 16 | **0.8669** | **Meilleur modèle (Promu en `@production`)** |
| `rf-600-24` | 600 | 24 | 0.8636 | Rendement décroissant (gain nul malgré 100 arbres de plus) |

---

## 4. Réponses aux Questions du Compte Rendu

### Question 1 : Quelle différence faites-vous entre un paramètre et une métrique dans MLflow ? Donnez un exemple de chaque.

- **Un paramètre (*Parameter*)** est une variable d'entrée fixée **avant** le début de l'entraînement. Il est constant, immuable pour une exécution donnée, et décrit la configuration ou les hyperparamètres choisis pour le modèle.
  - *Exemple* : `n_estimators = 200` ou `max_depth = 8` (ou encore `test_size = 0.25`).
- **Une métrique (*Metric*)** est une valeur numérique calculée **pendant ou à l'issue** de l'entraînement. Elle mesure la performance, la qualité ou le comportement du modèle sur un jeu de données. Contrairement aux paramètres, une métrique peut varier au fil des étapes/époques d'apprentissage.
  - *Exemple* : `f1_test = 0.8549` (ou `accuracy = 0.94`, `training_loss = 0.12`).

---

### Question 2 : Deux exécutions ont un F1 très proche mais des durées très différentes. Laquelle promouvez-vous, et pourquoi ?

On promeut l'exécution **la plus rapide / la plus économe en ressources** (principe de parcimonie / rasoir d'Ockham).

**Justifications MLOps :**
1. **Gain marginal négligeable (Loi des rendements décroissants)** : Si un modèle met 5 fois plus de temps à s'entraîner pour gagner seulement 0.003 de F1, ce gain est statistiquement non significatif et peut être du pur surapprentissage (*overfitting*).
2. **Latence d'inférence en production (SLA)** : Un modèle plus lourd (arbres plus nombreux, profondeur accrue) met plus de millisecondes à prédire sur chaque requête API. En détection de fraude temps réel, la rapidité de réponse est critique.
3. **Coûts de ré-entraînement (FinOps & Green AI)** : En production, les modèles sont ré-entraînés périodiquement sur les nouvelles transactions (ex: chaque nuit ou chaque semaine). Un modèle trop long décuple les coûts de calcul cloud et l'empreinte carbone sans bénéfice métier réel.

---

### Question 3 : À quoi sert l'alias `production` plutôt que le numéro de version dans le code du service d'inférence ?

L'utilisation de l'alias `@production` (ex: `models:/fraude-tp1@production`) permet de :
1. **Découpler le code applicatif du modèle (Loose Coupling)** : L'application ou l'API d'inférence ne dépend jamais d'un numéro de version codé en dur (comme `v1` ou `v2`). Le code reste stable et inchangé dans le temps.
2. **Déployer sans interruption de service (Zero-Downtime Deployment)** : Pour mettre en production un nouveau modèle plus performant, il suffit de changer la cible de l'alias dans l'interface MLflow. L'application charge immédiatement la nouvelle version sans nécessiter de re-déploiement de code ni de redémarrage de conteneur.
3. **Permettre un retour arrière instantané (*Instant Rollback*)** : En cas de comportement anormal détecté en production, réassigner l'alias `@production` vers l'ancienne version stable prend un simple clic et rétablit le service sans délai.

---

### Question 4 : Que contient exactement le fichier `.dvc`, et pourquoi Git ne doit-il pas suivre le CSV lui-même ?

1. **Contenu exact du fichier `.dvc`** :
   Le fichier `data/transactions.csv.dvc` est un fichier texte au format YAML contenant :
   - `md5` : La somme de contrôle cryptographique (hash MD5) calculée sur le contenu du fichier de données.
   - `size` : La taille exacte du fichier en octets.
   - `hash` : L'algorithme employé (`md5`).
   - `path` : Le nom relatif du fichier d'origine (`transactions.csv`).
2. **Pourquoi Git ne doit pas suivre le CSV lui-même ?** :
   - Git est optimisé pour les fichiers texte de code source légers et gère très mal les gros fichiers de données tabulaires ou binaires : à chaque modification, Git stocke une copie complète de l'objet dans son historique `.git/`, faisant exploser la taille du dépôt (*repository bloat*).
   - Le clonage et le téléchargement du dépôt deviendraient excessivement lents pour l'équipe.
   - DVC résout ce problème en confiant à Git uniquement le pointeur textuel (~100 octets), tandis que les données volumineuses sont stockées à part dans un cache DVC local ou distant (Amazon S3, Google Cloud Storage, Azure Blob).

---

### Question 5 : Citez deux informations qu'il faudrait journaliser en plus pour qu'une exécution soit vraiment reproductible.

1. **La graine aléatoire globale (Random Seed)** :
   Bien que `random_state=42` soit passé au classifieur, il est indispensable de journaliser systématiquement toutes les graines utilisées (Python `random`, NumPy `np.random`, division `train_test_split`), car une variation de graine modifie la composition des jeux train/test et l'ordre des tirages.
2. **L'empreinte exacte de l'environnement logiciel et du code source** :
   - Le **hash de commit Git** (`git_commit_id`) garantissant la version exacte du code source exécuté.
   - Le **lockfile des dépendances** (versions figées de toutes les bibliothèques et sous-dépendances via `pip freeze` / `requirements.txt` ou `poetry.lock`), ainsi que la version précise de l'interpréteur Python et de l'OS hôte, pour éviter qu'une mise à jour mineure de scikit-learn ne modifie les résultats mathématiques.

---

## 5. Comment Consulter l'Interface Web (Edge / Navigateur)

Le serveur de suivi MLflow est actuellement en cours d'exécution locale.

Pour y accéder :
1. Ouvrez **Microsoft Edge** (ou votre navigateur habituel).
2. Rendez-vous sur l'adresse : **[http://127.0.0.1:5000](http://127.0.0.1:5000)** (ou `http://localhost:5000`).
3. Vous retrouverez :
   - **Onglet Experiments** : Cliquez sur `tp1-decouverte`. Vous pouvez cocher les 5 exécutions (`rf-100-4` à `rf-600-24`) et cliquer sur le bouton **Compare** pour voir les courbes et le tableau comparatif de F1.
   - **Onglet Models** : Cliquez sur `fraude-tp1`. Vous verrez la version 1 étiquetée avec l'alias **`@production`**.

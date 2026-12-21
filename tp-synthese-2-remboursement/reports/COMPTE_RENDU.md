# Compte-Rendu — TP de Synthèse 2 : Projet « Remboursement »

**Étudiant** : Taha Akajjaj — EMSI 5ème Année IIR  
**Matricule** : `R-2023-000023`  
**Graine personnelle $G$** : `23`  
**Médicament personnel** : `COQUELUSEDAL NOURRISSON` (Code `6118010020063`, rang $23 \pmod{1977} = 23$ parmi les non-remboursés)  
**Dépôt** : `synthese2-2023000023/`

---

## Phase A — Projet, Git et Préparation des Données

- **A1 (Initialisation & Structure)** : Dépôt Git initialisé dans `synthese2-2023000023/` avec `.gitignore` excluant `.venv/`, `mlruns/`, `.dvc/cache`, `.prefect/`.
- **A2 (Empreinte du fichier source)** :
  - Fichier : `data/brut/ref-des-medicaments-cnops-2014.xlsx`
  - Taille exacte : **480 176 octets**
  - Hash MD5 : `b061049e15097f513ae34026de907cce`
- **A3 (Dimensions et cible)** :
  - **5 917 lignes** et **12 colonnes**.
  - **1 977 présentations non remboursées** (`TAUX_REMBOURSEMENT == "0%"`), soit **33,41%** de la base.
- **A4 (Analyse de `DOSAGE1`)** :
  - Valeurs vides : **181**
  - Valeurs non convertibles en flottant : **761** (converties à `0.0` selon la spécification), contre **4 975** convertibles.
  - Exemples non convertibles : `'600 / 5'`, `'0.625 / 2'`, `'240 / 3.2'`, `'10/10/5'` (associations de principes actifs).
- **A5 (Analyse de `DCI1` et justification de `nb_meme_dci`)** :
  - Top DCI : **`AMOXICILLINE`** avec **157 présentations** (suivie de `AMOXICILLINE / ACIDE CLAVULANIQUE` : 119, `CIPROFLOXACINE` : 99).
  - *Justification métier* : `nb_meme_dci` mesure l'intensité concurrentielle et la maturité générique d'une molécule ; une DCI largement commercialisée est généralement essentielle et remboursée.
- **A6 (Découpage stratifié $G=23$)** :
  - Train (75%) : **4 437 lignes**, dont **1 482** non-remboursés (**33,40%**).
  - Test (25%) : **1 480 lignes**, dont **495** non-remboursés (**33,45%**).
  - Médicament personnel (`COQUELUSEDAL NOURRISSON`, Code `6118010020063`) : `ppv=11.4`, `ph=7.5`, `prix_br=11.4`, `ecart_br=0.0`, `dosage=0.0`, `generique=0`, `nb_meme_dci=5`, `injectable=0`, `comprime=0`, cible réelle = **1 (non remboursé)**.

---

## Phase B — Versionnage DVC et Pipeline Reproductible

- **B1–B2 (DVC & Stockage distant)** : DVC initialisé avec remote local `../stockage-dvc`, fichier brut suivi (`ref-des-medicaments-cnops-2014.xlsx.dvc`) et poussé (`dvc push`). Tag Git `donnees-v1` créé.
- **B3 (Version 2 des données — `donnees-v2`)** : Retrait des **208 lignes** où `PPV == 0` $\implies$ **5 709 lignes restantes** (taille `440 352` octets, MD5 `91cc61bc380ed39f65d248dfc010c5eb`), poussé sur le remote et tagué `donnees-v2`.
- **B4–B5 (Pipeline `dvc.yaml` et DAG)** : 4 étapes (`valider` $\to$ `preparer` $\to$ `entrainer` $\to$ `evaluer`) pilotées par `params.yaml`. Exécution complète validée via `dvc repro` et vérifiée via `dvc dag`.
- **B6 (Expérimentations DVC `dvc exp run` sur `donnees-v1`)** :

| Expérience | `max_depth` | Accuracy | Precision | Recall | F1-Score | Statut ($\ge 0,65$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `exp-depth-8` | 8 | 0,8047 | 0,7877 | 0,5697 | 0,6612 | Approuvé |
| `exp-depth-12` (réf.) | 12 | 0,8378 | 0,8043 | 0,6808 | 0,7374 | Approuvé |
| `exp-depth-16` | 16 | 0,8689 | 0,8428 | 0,7475 | 0,7923 | Approuvé |

- **B7 (Validation des données)** : Simulation d'un fichier sans colonne `PPV` $\implies$ `src/valider.py` lève immédiatement `ValueError: ERREUR VALIDATION: Colonne(s) obligatoire(s) manquante(s): ['PPV']`.
- **B8 (Porte qualité sous le seuil)** : Avec `max_depth=2`, on obtient `Accuracy=0,7358`, `Recall=0,2626`, **`F1=0,3994 < 0,65`** $\implies$ rejet qualité déclenché (`approuve=False`).

---

## Phase C — MLflow, Registre de Modèles et Service API

- **C1 (Tracking MLflow)** : Expérience `medicaments-2023000023` (backend SQLite `mlflow.db`) traçant Logistic Regression (`F1=0,5417`) et RandomForest profondeurs 8 (`0,6612`), 12 (`0,7374`), 16 (`0,7923`), avec matrices de confusion loguées en artefacts.
- **C2 (Registre & Alias)** : Modèle `remboursement-rf` enregistré :
  - **v1** (données v1, `F1=0,7374`) $\to$ alias `staging`
  - **v2** (données v2 nettoyées, `F1=0,7092`) $\to$ alias `production`
- **C3 (Prédiction sur le médicament personnel)** : Chargement de `models:/remboursement-rf@production` $\implies$ probabilité de non-remboursement = **99,00%** (classe prédite `1`), **conforme** à la réalité CNOPS (`0%`).
- **C4 (Rollback)** : Bascule de l'alias `production` vers `v1` effectuée sans redéploiement de code ; vérification post-rollback : probabilité = **97,37%** (v1), puis rétablissement sur `v2`.
- **C5–C7 (API FastAPI sur port 8000 — `src/servir.py`)** :
  - `GET /health` $\to$ `200 OK` (`status: healthy`, version `2`).
  - `POST /predict` (valide, `COQUELUSEDAL NOURRISSON`) $\to$ `200 OK`, `prediction: 1`, `probabilite_non_rembourse: 0.99`.
  - `POST /predict` (`dosage` manquant) $\to$ `422 Unprocessable Entity` (`Field required`).
  - `POST /predict` (`dosage: "texte_invalide"`) $\to$ `422 Unprocessable Entity` (`Input should be a valid number`).
- **C8 (`MLproject`)** : Fichier `MLproject` créé et validé par `mlflow run . --env-manager=local`.

---

## Phase D — AutoML (FLAML & H2O) et Low-Code (Orange)

- **D1–D3 (Comparatif AutoML vs Référence)** :

| Approche | Meilleur Algorithme | Accuracy | Precision | Recall | F1-Score | Taille |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| RF Référence (depth=12) | RandomForest | 0,8378 | 0,8043 | 0,6808 | 0,7374 | 10,11 Mo |
| FLAML (budget 60s) | LightGBM (`lgbm`) | 0,9081 | 0,8911 | 0,8263 | 0,8574 | 1,21 Mo |
| FLAML (budget 120s) | LightGBM (`lgbm`) | **0,9115** | **0,8840** | **0,8465** | **0,8648** | **2,18 Mo** |
| H2O AutoML (10 modèles) | `StackedEnsemble_AllModels` | 0,8757 | 0,8193 | 0,8061 | 0,8126 | — |

- **D4 (Registre AutoML)** : Meilleur modèle FLAML (120s) enregistré sous `remboursement-automl` (v1, alias `production`).
- **D5 (Benchmark de latence sur 50 requêtes)** :
  - RandomForest : moyenne **74,36 ms** (p95 : 95,32 ms).
  - FLAML LightGBM : moyenne **1,91 ms** (p95 : 2,51 ms) $\implies$ **39x plus rapide** et **4,6x plus léger**.
- **D6–D7 (Orange Data Mining — `orange/medicaments.ows`)** : Workflow comparant RandomForest (CV 5-folds `F1=0,7322`), Logistic Regression (`F1=0,5448`) et Naive Bayes (`F1=0,0925`). Matrice de confusion RF sur test : `TN=903`, `FP=82`, `FN=158`, `TP=337`.

---

## Phase E — Automatisation Prefect et Monitoring Node-RED

- **E1 (Flux Prefect — `flows/reentrainement.py`)** : Flow `reentrainement-medicaments` enchaînant `valider-donnees` (`retries=2`), `preparer-donnees`, `entrainer-modele`, `evaluer-et-porte-qualite` ($F1 \ge 0,65$), `porte-explicabilite`, et `promouvoir-staging`. Exécution nominale réussie : promotion de `remboursement-rf` version 3 en `staging` (`F1=0,7092`).
- **E2 (Simulations d'incidents)** :
  - `max_depth=2` : `ValueError: PORTE QUALITÉ ÉCHOUÉE : F1=0.3917 < seuil requis (0.65). Promotion bloquée.`
  - Fichier manquant : 2 retries automatiques puis `FileNotFoundError: Fichier introuvable`.
- **E3 (Planification)** : Cron mensuel configuré : `15 3 1 * *` (le 1er de chaque mois à 03h15).
- **E4 (Node-RED — `nodered/flows.json`)** : Flux de monitoring interrogeant `GET /health` sur le port 8000 toutes les 60 secondes avec routage d'alerte en cas de code HTTP $\neq 200$, plus nœud de test `POST /predict` pour `COQUELUSEDAL NOURRISSON`.

---

## Phase F — Explicabilité, Équité et Audit

- **F1 (Permutation Importance vs MDI)** : `nb_meme_dci` (`Perm=0,222`, `MDI=0,281`) et `dosage` (`Perm=0,143`, `MDI=0,165`) sont les variables les plus déterminantes. Les variables continues `ppv` (`MDI=0,143` vs `Perm=0,030`) et `prix_br` (`MDI=0,113` vs `Perm=0,005`) sont surestimées par le MDI.
- **F2 (PDP & ICE)** : Graphiques générés dans `reports/figures/pdp_ice.png` montrant la baisse nette de probabilité de non-remboursement lorsque `nb_meme_dci` augmente (effet concurrence générique).
- **F3 (SHAP Local sur `COQUELUSEDAL NOURRISSON`)** :
  - `Base value` = `0,334440` ; $\sum \phi_i$ = `+0,639297` ; $\text{Base} + \sum \phi_i$ = **`0,973737`** = $P(y=1)$ (écart `1,22e-15`).
  - Principaux contributeurs : `dosage=0` (`+0,2313`), `ppv=11,4` (`+0,1320`), `nb_meme_dci=5` (`+0,1267`).
- **F4 (Explication métier en 2 phrases)** :
  > *Le médicament COQUELUSEDAL NOURRISSON présente une probabilité très élevée de non-remboursement (97,4 %) principalement en raison de son dosage composite non standardisé, de son faible prix public (11,40 MAD) et du très faible nombre de concurrents partageant la même DCI (5 présentations). Ces caractéristiques correspondent typiquement aux spécialités de confort ou de parapharmacie rarement prises en charge par la CNOPS.*
- **F5 (Contrefactuels)** :
  - Inversion `generique` (`0` $\to$ `1`) : $P$ passe de `0,9737` à `0,9787` (ne suffit pas à inverser la décision).
  - Scénario réaliste (`generique=1`, `nb_meme_dci=40`, `comprime=1`, `dosage=500`) : $P$ chute à **`0,0706`** (`-0,9031`) $\implies$ bascule vers **REMBOURSÉ (0)**.
- **F6 (Stabilité LIME sur 5 graines)** : Top 3 parfaitement stable sur les graines 23 à 27 (`ecart_br <= 0.00` ~`+0,36`, `ppv <= 30.10` ~`+0,08`, `injectable <= 0.00` ~`+0,05`).
- **F7 (Équité Fairlearn sur `generique`)** :
  - `Demographic Parity Difference` = **0,3034** (`selection_rate` : `43,3%` Princeps vs `13,0%` Génériques).
  - `Equalized Odds Difference` = **0,3133** (`FNR` : `53,1%` Génériques vs `21,8%` Princeps).
- **F8 (Test de fuite de données)** : Retrait de `prix_br` et `ecart_br` $\implies$ F1 passe de `0,7374` à `0,7338` ($\Delta = -0,0036$), confirmant l'absence de fuite.
- **F9 (Modèles substituts transparents)** :
  - Logistic Regression : `F1=0,5410`, fidélité au RF = **81,69%**.
  - Arbre de décision (profondeur 2) : `F1=0,6075`, fidélité au RF = **69,80%** (règle principale : `nb_meme_dci <= 14.50` et `ecart_br <= 0.30` $\implies$ Non remboursé).
- **F10 (Orange Explain)** : Les résultats SHAP/Permutation Python confirment le classement visuel des widgets *Explain Model* / *Explain Prediction* d'Orange (`nb_meme_dci` et `dosage` en tête).
- **F11–F13 (Model Card & Porte d'Explicabilité)** : Fiche complète rédigée dans `reports/MODEL_CARD.md`. La tâche `porte-explicabilite` dans Prefect bloque tout modèle dont une variable dépasse `60%` d'importance ; testée avec une colonne de fuite `decision_cnops`, celle-ci atteint **`83,62%`** et déclenche le rejet automatique.

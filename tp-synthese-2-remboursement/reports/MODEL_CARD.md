# Model Card — Modèle de Prédiction du Non-Remboursement Médicaments (CNOPS)

## 1. Informations Générales
- **Nom du modèle** : `remboursement-rf` (référence) / `remboursement-automl` (challenger FLAML LightGBM)
- **Version en production** : `remboursement-rf@production` (v2, entraînée sur `donnees-v2`)
- **Date** : Décembre 2026
- **Auteur** : Taha Akajjaj — EMSI 5ème Année IIR (Matricule `R-2023-000023`, graine $G=23$)
- **Type de modèle** : Classification binaire supervisée (`RandomForestClassifier`, 200 arbres, profondeur max 12)
- **Licence / Usage** : Projet académique MLOps — Aide à la décision tarifaire et analytique

## 2. Usage Prévu et Hors-Périmètre
- **Usage prévu** : Estimer la probabilité qu'une présentation médicamenteuse ne soit pas remboursée (`TAUX_REMBOURSEMENT == "0%"`, classe 1) à partir de 9 caractéristiques tarifaires et galéniques issues du référentiel CNOPS.
- **Utilisateurs cibles** : Analystes tarification santé, équipes data science, auditeurs MLOps.
- **Hors-périmètre** : Ne doit **jamais** se substituer à une décision médicale ou réglementaire officielle de la CNOPS / ANAM sans validation humaine.

## 3. Données d'Entraînement et d'Évaluation
- **Source** : `ref-des-medicaments-cnops-2014.xlsx` (versionné via DVC : `donnees-v1` = 5 917 lignes, `donnees-v2` = 5 709 lignes après retrait des 208 lignes avec `PPV == 0`).
- **Découpage** : 75% entraînement (4 437 lignes sur v1) / 25% test (1 480 lignes sur v1), stratifié sur la cible (`33,41%` de classe 1), graine `random_state=23`.
- **Variables d'entrée (9 features ordonnées)** : `ppv`, `ph`, `prix_br`, `ecart_br`, `dosage`, `generique`, `nb_meme_dci`, `injectable`, `comprime`.

## 4. Performances Quantitatives (Jeu de Test)
| Modèle | Accuracy | Precision | Recall | F1-Score | Latence moyenne |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Logistic Regression (Baseline) | 0,7473 | 0,6885 | 0,4465 | 0,5417 | < 1 ms |
| Random Forest (Référence, depth=12, v1) | 0,8378 | 0,8043 | 0,6808 | 0,7374 | 74,36 ms |
| Random Forest (Production, depth=12, v2) | 0,8340 | 0,8028 | 0,6352 | 0,7092 | 74,36 ms |
| FLAML AutoML (LightGBM, 120s) | **0,9115** | **0,8840** | **0,8465** | **0,8648** | **1,91 ms** |
| H2O AutoML (StackedEnsemble) | 0,8757 | 0,8193 | 0,8061 | 0,8126 | — |

- **Seuil de qualité MLOps** : $F1 \ge 0,65$ (vérifié automatiquement dans DVC et Prefect).

## 5. Explicabilité et Audit
- **Variables majeures (Permutation Importance)** : `nb_meme_dci` (+0,222) et `dosage` (+0,143) sont les moteurs principaux.
- **Absence de fuite de données** : Le retrait de `prix_br` et `ecart_br` ne modifie le F1 que de `-0,0036` (`0,7374` $\to$ `0,7338`). Une porte d'explicabilité dans Prefect rejette tout modèle dont une variable dépasse `60%` d'importance.
- **Équité (Fairlearn sur `generique`)** :
  - `Demographic Parity Difference` : `0,3034` (taux de prédiction non-remboursé de `43,3%` pour les Princeps vs `13,0%` pour les Génériques, reflet de la structure métier du référentiel).
  - `Equalized Odds Difference` : `0,3133` (FNR plus élevé sur les génériques : `53,1%` vs `21,8%` sur les princeps).

## 6. Limites et Recommandations
1. **Données datées (2014)** : Un réentraînement mensuel automatisé (cron Prefect `15 3 1 * *`) est prévu pour absorber les mises à jour du référentiel CNOPS.
2. **Dosages composites** : 761 dosages non numériques (ex. `10/10/5`) sont ramenés à `0.0` selon la spécification figée, ce qui peut induire un biais sur les associations de molécules.
3. **Transition vers LightGBM** : Le modèle `remboursement-automl` (FLAML LightGBM) offre un gain de `+0,1274` en F1 et une latence 39x inférieure ; sa promotion en production est recommandée après validation métier.

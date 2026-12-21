# TP 6 — Comparaison AutoML et Déploiement en Production

## Étape 8 — Tableau Comparatif

| Critere | Manuel (TP 3) | H2O AutoML | FLAML |
| :--- | :--- | :--- | :--- |
| **F1 sur le jeu test** | 0.8636 (0.8669) | 0.8623 (0.8464) | 0.8359 |
| **Modele retenu** | RandomForest (foret 300) | Stacked Ensemble (AllModels) | LightGBM (`lgbm`) |
| **Latence mediane** | ~12 - 15 ms | 297.6 ms | 8.9 ms |
| **Latence p95** | ~30 - 35 ms | 526.4 ms | 32.7 ms |
| **Taille du modele** | ~7.8 - 16 Mo (`model.pkl`) | ~4.7 Mo (artefacts MLflow) | 43 Ko (`model_flaml.pkl`) |
| **Dependances en prod** | Python (`scikit-learn`, `joblib`) | Python + Java 17 + Serveur H2O | Python (`lightgbm`, `joblib`) |
| **Explicabilite** | Elevée (arbres de décision, MDI, SHAP standard) | Tres faible (combinaison non linéaire de 10 modeles sous-jacents) | Elevée (arbres boostés simples, SHAP natif TreeExplainer) |

---

## Résultats des Invocations API

### 1. Modèle H2O (Port 8100)
- **Requête :** `{"montant": 8500.0, "anciennete": 3, "freq_24h": 9, "nuit": 1}`
- **Réponse :** `200`
  ```json
  {"predictions": [{"predict": 1, "p0": 1.20885e-05, "p1": 0.999987}]}
  ```
- **Latence :** Médiane = 297.6 ms, p95 = 526.4 ms.
- **Remarque :** H2O renvoie la classe prédite (`predict: 1`) et les probabilités des deux classes (`p0`, `p1`).

### 2. Modèle FLAML (Port 8101)
- **Requête :** `{"montant": 8500.0, "anciennete": 3, "freq_24h": 9, "nuit": 1}`
- **Réponse :** `200`
  ```json
  {"predictions": [1]}
  ```
- **Latence :** Médiane = 8.9 ms, p95 = 32.7 ms.
- **Remarque :** FLAML prend la même décision (fraude = 1), mais est plus de **30 à 50 fois plus rapide** à répondre.

### 3. Panne Contrôlée (Étape 7)
- Lors de l'arrêt du serveur Java H2O et de son redémarrage, l'appel sur le port 8100 a retourné l'erreur HTTP 400 :
  ```text
  H2OKeyNotFoundArgumentException:
  Error: Object 'StackedEnsemble_AllModels_1_AutoML_1_...' not found in function: predict for argument: model
  ```
- Le modèle H2O résidait en mémoire vive (RAM) du serveur H2O ; le redémarrage a vidé cette mémoire.
- En revanche, le modèle FLAML sur le port 8101 est resté 100 % opérationnel car son modèle Python est directement chargé en mémoire par le processus Uvicorn sans dépendance externe.

---

## Réponses aux Questions du Compte Rendu

### 1. Le modèle retenu par H2O est un Stacked Ensemble. Qu'est-ce que c'est, et qu'est-ce que cela change pour expliquer une décision à un client dont la carte a été bloquée ?
Un **Stacked Ensemble** (empilement) est un méta-modèle (souvent une régression GLM ou Elastic Net) entraîné pour combiner de manière optimale les prédictions d'un ensemble de modèles de base hétérogènes (GBM, Forêts aléatoires, XGBoost, etc.).
- **Impact sur l'explicabilité :** Expliquer une décision à un client bloqué devient extrêmement difficile. Pour un modèle unique (comme un arbre de décision ou une régression logistique), on peut identifier directement la règle ou la variable responsable (ex: montant inhabituel de nuit). Dans un Stacked Ensemble, la décision finale résulte d'une pondération de 10 sous-modèles distincts, chacun ayant ses propres règles et frontières de décision. Aucune explication simple, univoque et compréhensible par un non-spécialiste (ou exigée par la réglementation bancaire / RGPD / loi 09-08) ne peut être produite directement.

### 2. Pourquoi avoir fixé `max_models`, `seed` et exclu Deep Learning ? Qu'aurait-on perdu avec `max_runtime_secs=60` ?
- **Reproductibilité :**
  - `seed=42` initialise le générateur pseudo-aléatoire pour obtenir exactement les mêmes partitions et les mêmes modèles à chaque lancement.
  - L'algorithme Deep Learning de H2O est multi-threadé et non déterministe par défaut (les courses d'accès entre threads modifient les poids du réseau) : deux exécutions successives donnent des scores différents.
  - `max_models=10` fixe le budget en volume d'expérimentation plutôt qu'en temps.
- **Perte avec `max_runtime_secs=60` :** Le temps d'exécution dépend de la charge CPU de la machine hôte. Sur un poste plus lent ou occupé, l'algorithme n'aura le temps d'explorer que 3 ou 4 modèles, alors que sur un serveur puissant, il en explorera 15. Fixer un budget en temps casse totalement la reproductibilité des expériences MLOps ("deux exécutions, deux scores").

### 3. La latence du modèle H2O est environ 50 fois celle du modèle FLAML pour la même décision. D'où vient cet écart ? Quel modèle choisiriez-vous pour autoriser un paiement en temps réel ?
- **Origine de l'écart :**
  - **Architecture distribuée H2O :** À chaque appel `/invocations`, le wrapper Python de MLflow doit convertir la requête JSON en H2OFrame, envoyer une requête HTTP interne au serveur Java H2O (port 54321), qui doit instancier la table H2O en mémoire distribuée, appeler chacun des sous-modèles du Stacked Ensemble, fusionner leurs prédictions via le méta-modèle, puis renvoyer la réponse via HTTP à MLflow. Cette cascade de sérialisations, désérialisations et échanges réseau inter-processus introduit une latence de 70 à 300 ms.
  - **Inférence directe FLAML (LightGBM) :** Le modèle C++/Python compilé s'exécute directement dans le même espace mémoire que l'application Uvicorn. Les prédictions sur un vecteur de 4 colonnes prennent moins de 1 ms de calcul brut, soit ~9 ms au total avec le réseau HTTP.
- **Choix pour le paiement en temps réel :** Sans hésitation **FLAML**. Pour un terminal de paiement électronique (TPE) ou une passerelle e-commerce, le SLA d'autorisation est généralement inférieur à 50-100 ms. H2O (médiane à ~300 ms, p95 > 500 ms) est beaucoup trop lent et provoquerait des abandons de panier ou des expirations de délai (timeouts).

### 4. À l'étape 7, que révèle le message « Object ... not found » sur l'architecture du service H2O ? Comment détecteriez-vous automatiquement cette panne (TP 7) ?
- **Révélation sur l'architecture :** Le modèle H2O n'est **pas autonome** dans le conteneur/processus de service MLflow. MLflow ne fait que conserver un identifiant et déléguer le calcul au serveur Java H2O externe qui conserve le graphe du modèle en RAM. Si le serveur H2O redémarre, sa mémoire est réinitialisée et la clé mémoire de l'objet disparaît (`H2OKeyNotFoundArgumentException`), rendant l'API d'inférence immédiatement défaillante (code 400).
- **Détection automatique (TP 7) :** En mettant en place une sonde de supervision continue (Health check / Synthetic monitoring via Node-RED ou un worker Prefect planifié) qui envoie périodiquement une requête test `/invocations` ou vérifie le statut du service. Si le code HTTP renvoyé est != 200 (ou en cas d'erreur de connexion `ECONNREFUSED`), une alerte immédiate est loguée dans `reports/alertes.log` et envoyée à l'équipe d'astreinte, déclenchant automatiquement le rechargement du modèle ou le redémarrage du conteneur.

### 5. Le réglage manuel du TP 3 a le meilleur F1. Quel modèle déploieriez-vous en production, et sur quels critères autres que le F1 ?
- **Modèle recommandé :** Le modèle FLAML (LightGBM) ou la forêt aléatoire manuelle optimisée du TP 3.
- **Critères de décision au-delà du simple F1 :**
  1. **Latence d'inférence (SLA) :** Le modèle doit répondre en moins de 10-20 ms pour autoriser un flux de transactions en direct.
  2. **Empreinte mémoire et simplicité d'infrastructure :** FLAML pèse seulement 43 Ko et tourne avec une simple bibliothèque Python standard sans dépendance Java ni cluster lourd. H2O nécessite un serveur Java dédié de 2 Go de RAM minimum.
  3. **Robustesse et autonomie :** Un modèle packagé en pur Python/C++ ne dépend pas d'un démon tiers qui risque d'effacer les clés en mémoire.
  4. **Explicabilité et auditabilité :** Les modèles simples permettent de calculer instantanément les attributions SHAP ou de formuler des contrefactuels pour le support client et la conformité légale.

### 6. Que faut-il conserver pour pouvoir reconstruire à l'identique le modèle H2O dans deux ans ?
Puisque le modèle binaire H2O n'est pas pérenne et ne supporte pas l'exportation autonome MOJO sans licence payante H2O Secure, il faut obligatoirement archiver :
1. Le **script exact d'entraînement** (`src/h2o_automl.py`) avec tous ses hyperparamètres (`seed=42`, `max_models=10`, `sort_metric='AUC'`, algorithmes exclus).
2. Le **jeu de données exact versionné** par son hash DVC / Git (`data/transactions.csv.dvc`).
3. L'environnement d'exécution complet et gelé : version exacte de Python, version exacte de H2O (`3.46.0.12`), et version exacte du JDK Java (`OpenJDK Temurin 17.0.x`). L'idéal est de figer cet environnement dans une image de conteneur Docker.

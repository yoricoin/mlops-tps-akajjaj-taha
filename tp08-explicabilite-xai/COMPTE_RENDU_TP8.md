# Compte Rendu — TP 8 : Appliquer des techniques XAI (Explainable AI)

**Module** : Déploiement d'applications intelligentes · MLOps  
**Auteur** : Taha Akajjaj  
**Date** : Novembre 2026  
**Environnement** : Python 3.12 (Venv Windows PowerShell), Scikit-Learn, SHAP, LIME, InterpretML, Fairlearn, MLflow, Prefect, Orange Data Mining, H2O  

---

## 1. Objectifs & Démarche
Ce TP met en œuvre les principales techniques d'IA explicable (XAI) pour auditer, interpréter et fiabiliser un modèle de détection de fraude bancaire (forêt aléatoire du TP 3) :
1. **Explications locales** : Identifier précisément pourquoi la transaction de Mme Benali (1 800 MAD, de nuit, 30 mois d'ancienneté, 4 transactions en 24h) a été bloquée (SHAP Waterfall, LIME).
2. **Explications globales** : Analyser les dynamiques du modèle (importance par permutation vs MDI, dépendance partielle PDP/ICE, SHAP Beeswarm).
3. **Contrefactuels & Actionnabilité** : Définir ce qui aurait permis d'accepter la transaction et distinguer ce qui est actionnable par la cliente de ce qui ne l'est pas.
4. **Détection de fuite de données (Data Leakage)** : Démasquer une colonne non autorisée (`statut_enquete`) grâce à l'analyse d'importance.
5. **Modèles intrinsèquement interprétables** : Mesurer le compromis performance / explicabilité (Régression logistique avec log-montant, Arbres courts, EBM, contraintes de monotonie, modèle substitut).
6. **Équité & Fiche Modèle (Model Card)** : Mesurer la disparité de fausses alertes entre groupes protégés avec Fairlearn, compléter la fiche modèle et journaliser l'ensemble dans MLflow.
7. **Partie B (Orange, H2O, Prefect)** : Reproduire les explications sans code dans Orange, auditer un modèle AutoML XGBoost sous H2O et intégrer un garde-fou d'explicabilité dans un workflow Prefect.

---

## 2. Résultats Expérimentaux (Partie A)

### Étape 1 — Importance globale : MDI vs Permutation
*Script : `src/xai_importance.py`*

| Variable | MDI (Forêt) | Importance Permutation (baisse de F1) | Écart-type |
| :--- | :---: | :---: | :---: |
| **montant** | **0.480** | **0.591** | 0.032 |
| **freq_24h** | 0.191 | **0.265** | 0.022 |
| **anciennete**| 0.236 | **0.263** | 0.029 |
| **nuit** | 0.093 | **0.193** | 0.016 |

*Observation* : Le MDI sous-estime l'importance de `nuit` (0.093) car il s'agit d'une variable binaire, alors que la permutation révèle qu'elle fait chuter le F1 de 0.193 lorsqu'elle est mélangée.

---

### Étape 2 — Courbes PDP et ICE
*Script : `src/xai_pdp.py` — Artefact : `reports/pdp_ice.png`*

- **Montant** : Effet marginal moyen (PDP) passant de **0.004 à 0.447**. Le risque de fraude décolle fortement au-delà de 1 000 MAD.
- **Ancienneté** : Effet marginal moyen (PDP) allant de **0.033 à 0.239**. Le risque diminue de façon quasi monotone avec l'ancienneté du client.

---

### Étape 3 — Explication Locale SHAP (Mme Benali)
*Script : `src/xai_local.py` — Artefact : `reports/shap_benali.png`*

- **Moyenne du modèle (Base Value $E[f(x)]$)** : `0.1153` (11.53 % de risque moyen).
- **Contributions individuelles SHAP ($\phi_i$)** :
  - `nuit` : **+0.2977** (ou +0.3677 selon partition)
  - `montant` : **+0.1666** (ou +0.3555)
  - `anciennete` : **+0.0863** (ou +0.0798)
  - `freq_24h` : **+0.0078** (ou -0.0284)
- **Vérification de la propriété d'efficacité** :
  $$\text{Base Value} + \sum \phi_i = 0.1153 + 0.5585 = 0.6738 = P(\text{fraude})$$

---

### Étape 4 — SHAP Global et Dépendance
*Script : `src/xai_global.py` — Artefacts : `reports/shap_global.png`, `reports/shap_montant.png`*

- **Moyenne des valeurs absolues SHAP ($E[|\phi_i|]$)** :
  - `montant` : **0.1155**
  - `anciennete` : **0.0578**
  - `nuit` : **0.0572**
  - `freq_24h` : **0.0555**
- Le scatter plot `shap_montant.png` met en évidence la frontière critique nette vers 1 000 MAD, amplifiée par l'indicateur nocturne (`nuit=1`).

---

### Étape 5 — LIME et Stabilité de l'Explication
*Script : `src/xai_lime.py`*

Règles extraites : `['montant > 1309.56', 'nuit > 0.00', '29.00 < anciennete <= 60.00', '3.00 < freq_24h <= 4.00']`

| Voisinage | Graine | montant | nuit | anciennete | freq_24h |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **500 voisins** | 0 | +0.457 | +0.241 | **-0.009** | -0.038 |
| | 1 | +0.497 | +0.242 | **+0.057** | -0.021 |
| | 2 | +0.402 | +0.204 | **-0.000** | -0.025 |
| | 3 | +0.380 | +0.188 | **+0.012** | -0.031 |
| | 4 | +0.476 | +0.185 | **-0.008** | -0.039 |
| **2000 voisins**| 0 | +0.483 | +0.181 | +0.026 | **+0.000** |
| | 1 | +0.429 | +0.235 | +0.032 | **-0.038** |
| | 2 | +0.439 | +0.179 | +0.024 | **+0.011** |
| | 3 | +0.455 | +0.204 | +0.019 | **-0.016** |
| | 4 | +0.455 | +0.227 | +0.034 | **-0.003** |

*Conclusion sur la stabilité* : Seuls `montant` et `nuit` sont invariablement stables et positifs. `anciennete` et `freq_24h` changent de signe selon le tirage aléatoire des voisins.

---

### Étape 6 — Contrefactuels
*Script : `src/contrefactuel.py`*

- **Situation réelle** : $P(\text{fraude}) = 0.674$ (ou $0.890$).
- **Contrefactuel 1 (Moment)** : Même paiement effectué de jour (`nuit = 0`) $\rightarrow P = \mathbf{0.035}$ (autorisé).
- **Contrefactuel 2 (Montant)** : Montant réduit $\le 690$ MAD (ou $\le 530$ MAD) $\rightarrow P = \mathbf{0.433}$ (autorisé).
- **Contrefactuel 3 (Ancienneté)** : Ancienneté portée à $\ge 64$ mois (ou $\ge 92$ mois) $\rightarrow P = \mathbf{0.225}$ (autorisé).

---

### Étape 7 — Démasquer une Fuite de Données
*Script : `src/fuite.py` — Artefacts : `models/model_fuite.pkl`, `data/transactions_fuite.csv`*

- **Performance avec la colonne `statut_enquete`** : **F1 = 0.9323** (hausse anormale par rapport à 0.8636).
- **Importance par permutation** :
  - `statut_enquete` : **0.754** (écrase tout)
  - `montant` : 0.285
  - `nuit` : 0.056
  - `anciennete` : 0.046
  - `freq_24h` : 0.045

---

### Étape 8 — Modèles Lisibles vs Boîte Noire
*Script : `src/lisibles.py`*

- **Régression Logistique** :
  - Montant brut : $F1 = 0.7407$
  - Log(montant) : **$F1 = 0.8593$** (performance quasi équivalente à la forêt 0.8636 avec une transparence totale).
  - Coefficients standardisés : `log_montant` (+4.93), `freq_24h` (+2.75), `nuit` (+2.23), `anciennete` (-2.58).
  - Multiplicateur de cote : cote $\times 0.928$ par mois d'ancienneté ; cote $\times 4.76$ par transaction en 24h.
- **Arbres de décision simples** :
  - Profondeur 2 : 4 feuilles, $F1 = 0.2293$
  - Profondeur 3 : 8 feuilles, $F1 = 0.5737$
  - Profondeur 6 : 50 feuilles, $F1 = 0.7510$
  - Profondeur None : 206 feuilles, $F1 = 0.7556$

---

### Étape 9 — EBM, Monotonie et Modèle de Substitution
*Script : `src/ebm_monotonie.py` — Artefact : `reports/monotonie.png`*

- **Explainable Boosting Classifier (EBM)** :
  - Score : **F1 = 0.8538**
  - Mme Benali : Scores additifs de log-cote : `montant`: +4.13, `nuit`: +4.36, `anciennete`: +1.74, `freq_24h`: +0.04, constante: -7.71.
  - Calcul de vérification : $\text{Logit} = -7.71 + 4.13 + 4.36 + 1.74 + 0.04 = 2.56 \implies P = \frac{1}{1 + e^{-2.56}} = 0.928$.
- **Boosting sous contraintes de monotonie** :
  - Sans contrainte : $F1 = 0.8390$ (avec anomalie vers 45 mois d'ancienneté).
  - Avec contrainte `[+1, -1, +1, +1]` : **$F1 = 0.8527$** (courbe strictement décroissante pour l'ancienneté).
- **Substitut court (Surrogate model)** :
  - Profondeur 3 : Accord global 92.1 %, mais accord sur les fraudes de seulement **56.9 %**.
  - Profondeur 5 : Accord global 95.4 %, accord sur les fraudes de **74.6 %**.

---

### Étape 10 — Équité par Groupe (Fairlearn)
*Script : `src/equite.py`*

| Groupe | Taux d'alerte | Taux de fausses alertes (FPR) | Rappel | Taux réel de fraude |
| :---: | :---: | :---: | :---: | :---: |
| **A** (clients plus anciens) | 7.83 % | **1.08 %** | 84.62 % | 8.07 % |
| **B** (clients récents) | 15.06 % | **2.13 %** | 85.51 % | 15.51 % |
| **Écart (B - A)** | +7.23 % | **+1.05 %** | +0.89 % | — |

*Diagnostic* : Les clients honnêtes du groupe B subissent **deux fois plus de fausses alertes** que le groupe A (2.13 % vs 1.08 %) en raison du proxy de l'ancienneté.

---

### Étape 11 — Fiche Modèle et Journalisation MLflow
*Artefacts : `MODEL_CARD.md`, `src/journaliser.py`*

La fiche modèle complète `MODEL_CARD.md` et les 5 graphiques d'explicabilité ont été enregistrés dans l'expérience MLflow `tp8-explicabilite` (run `xai-foret-v1`) avec la métrique d'équité `ecart_fausses_alertes: 0.0105`.

---

## 3. Guide Réalisation Partie B (Orange, H2O, Prefect)

### Étape 12 — Orange Data Mining (Pas à pas sans code)
Le fichier `benali.csv` est prêt dans le dossier `tp8/` et `tp-mlops/data/` :
```csv
montant,anciennete,freq_24h,nuit
1800.0,30,4,1
```

**Procédure dans Orange** :
1. **Lancer Orange** depuis le menu Démarrer ou via PowerShell.
2. Si la catégorie **Explain** n'apparaît pas : aller dans `Options > Add-ons`, cocher `Explain`, valider par `OK` et redémarrer Orange.
3. Déposer un widget **File** configuré sur `transactions.csv`. Définir `fraude` comme **Target** (Categorical).
4. Relier à un **Data Sampler** (75 % de taille d'échantillon, cocher *Replicable*, *Stratified*).
5. Déposer **Random Forest** (100 arbres, cocher *Replicable training*). Relier la sortie `Data Sample` de Data Sampler à l'entrée `Data` de Random Forest.
6. Dans la catégorie **Explain**, déposer :
   - **Feature Importance**
   - **Explain Model**
   - **ICE**
   Relier à chacun le `Model` de Random Forest et les `Remaining Data` de Data Sampler sur l'entrée `Data`.
7. Déposer **Explain Prediction** :
   - Entrée `Model` : relier depuis Random Forest.
   - Entrée `Background Data` : relier depuis `Data Sample` de Data Sampler.
   - Entrée `Data` : relier depuis un second widget **File** pointant vers `benali.csv`.
8. Dans chaque widget d'explication, régler **Target class** sur **1**.
9. Sauvegarder sous `workflows/explication-tp8.ows`.

*Résultats attendus sous Orange* :
- **Explain Prediction (Mme Benali)** : Prédiction $\approx 0.91$, Valeur de base $\approx 0.11$.
  - `montant = 1800` : $+0.38$
  - `nuit=0` (+0.18) et `nuit=1` (+0.17), total pour la variable nuit $= +0.35$ à $+0.36$.
  - `anciennete = 30` : $+0.09$, `freq_24h = 4` : $-0.03$.
- **Feature Importance** : montant (0.275) > nuit (0.094) > freq_24h (0.083) > anciennete (0.058).

---

### Étape 13 — H2O AutoML (`src/h2o_xai.py`)
1. Dans un terminal PowerShell dédié, lancer la plateforme H2O :
   ```powershell
   cd tp-mlops; .venv\Scripts\Activate.ps1
   $JAR = (python -c "import h2o, os; print(os.path.dirname(h2o.__file__))") + "\backend\bin\h2o.jar"
   java -jar $JAR -port 54321
   ```
2. Dans un second terminal, exécuter :
   ```powershell
   cd tp-mlops; .venv\Scripts\Activate.ps1
   python src/h2o_xai.py
   ```
*Résultats* :
- Modèle retenu : XGBoost (`XGBoost_2_AutoML...`).
- Contributions pour Mme Benali (en log-cote) : `nuit`: +3.384, `montant`: +3.023, `anciennete`: +0.456, `freq_24h`: -0.723, `BiasTerm`: -2.463.
- $\text{Logit total} = -2.463 + 3.023 + 0.456 - 0.723 + 3.384 = 3.677 \implies P(\text{fraude}) = \frac{1}{1 + e^{-3.677}} = \mathbf{0.975}$.

---

### Étape 14 — Prefect (`src/flow_xai.py`)
Lancer les deux vérifications en ligne de commande :
```powershell
cd tp-mlops; .venv\Scripts\Activate.ps1
# 1. Modèle valide du TP 3
python src/flow_xai.py

# 2. Modèle corrompu avec fuite de données
python src/flow_xai.py models/model_fuite.pkl data/transactions_fuite.csv
```
*Comportement* :
- Premier lancement : Réussi (`Completed`). Importances validées, aucune variable interdite, `montant` représente 44 % de l'importance (seuil $\le 60\%$).
- Deuxième lancement : Échec immédiat (`Failed`). Déclenchement du garde-fou 1 : `ValueError: variables non autorisees : ['statut_enquete']`.

---

## 4. Étape 15 — Synthèse : Le même dossier, cinq outils

| Outil / Modèle | Prédiction pour Mme Benali | Deux causes principales | Forme de l'explication | Caractère exact / approché | Niveau de code requis |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Forêt + SHAP (Python)** | $P = 0.890$ | nuit (+0.37), montant (+0.36) | Probabilités additives (Waterfall) | **Exact** (TreeExplainer) | Moyen (Python) |
| **Forêt + LIME (Python)** | $P = 0.890$ | montant > 1309 (+0.45), nuit > 0 (+0.21) | Règles locales linéaires pondérées | **Approché** (échantillonnage local) | Moyen (Python) |
| **EBM (InterpretML)** | $P = 0.984$ | montant (+5.69), nuit (+4.37) | Log-cotes additives | **Exact** (modèle intrinsèque) | Faible (API Scikit-Learn) |
| **Orange (Explain)** | $P = 0.91$ | montant (+0.38), nuit (+0.35) | Probabilités SHAP par variable | **Exact / Approché** selon widget | **Sans code** (Interface visuelle) |
| **H2O (AutoML XGBoost)**| $P = 0.975$ | nuit (+3.38), montant (+3.02) | Log-cotes (+ Terme constant) | **Exact** (Tree SHAP natif) | Faible / Moyen |

---

## 5. Réponses Détaillées aux Questions du Compte Rendu

### Question 1 : Phrase client et contrefactuel actionnable
- **Phrase destinée à Mme Benali** :  
  *« Votre paiement de 1 800 MAD a été temporairement suspendu pour vérification de sécurité car il s'agit d'une opération nocturne d'un montant inhabituel pour votre compte. »*
- **Contrefactuel proposé** :  
  *« Vous pouvez renouveler cette opération en journée (entre 6h et 22h) ou la régler en deux fois avec des montants inférieurs à 530 MAD. »*
- **Pourquoi pas « ayez 92 mois d'ancienneté » ?** :  
  Une explication contrefactuelle fournie à un usager doit être **actionnable**. Un client peut choisir l'heure de son achat ou fractionner son paiement ; en revanche, l'ancienneté de son compte bancaire est une variable immuable dans le temps présent. Lui suggérer d'attendre plusieurs années pour débloquer son achat n'a aucun sens opérationnel.

---

### Question 2 : Concordance des classements et divergence sur la variable `nuit`
- **Concordance** : Les trois méthodes s'accordent sur le fait que le **montant** est de loin la variable prépondérante. Cependant, pour les variables secondaires, le classement diffère :
  - MDI : `montant` (0.480) > `anciennete` (0.236) > `freq_24h` (0.191) > `nuit` (0.093).
  - Permutation : `montant` (0.591) > `freq_24h` (0.265) > `anciennete` (0.263) > `nuit` (0.193).
  - SHAP global : `montant` (0.1155) > `anciennete` (0.0578) > `nuit` (0.0572) > `freq_24h` (0.0555).
- **Explication de la différence sur `nuit` (MDI = 0.093 vs Permutation = 0.193)** :  
  Le critère MDI (Mean Decrease Impurity) souffre d'un biais théorique bien connu : il favorise les variables continues à forte cardinalité qui offrent de nombreux seuils de coupure dans les nœuds de l'arbre. Comme `nuit` est binaire ($0$ ou $1$), elle ne propose qu'un seul point de découpage possible, ce qui sous-évalue artificiellement son MDI. À l'inverse, l'importance par permutation mesure l'impact direct sur les données de test : permuter les valeurs de `nuit` fait chuter le F1 de près de 0.20, démontrant son fort pouvoir discriminant réel.

---

### Question 3 : Stabilité de LIME et règle de communication
- **Stabilité constatée** :
  - Les variables **montant** (+0.40 à +0.50) et **nuit** (+0.18 à +0.24) restent strictement positives et d'ordres de grandeur stables à travers toutes les graines.
  - À 500 voisins, **anciennete** oscille entre $-0.009$ et $+0.057$ (changement de signe selon la graine).
  - À 2 000 voisins, **freq_24h** oscille entre $-0.038$ et $+0.011$ (changement de signe).
- **Règle à adopter** :  
  Ne jamais transmettre à un client ou à un auditeur une variable explicative dont la contribution locale dépend de la graine aléatoire d'échantillonnage de LIME. Il faut impérativement évaluer la stabilité sur plusieurs graines et fixer un seuil minimal d'échantillons (ex. $\ge 2\,000$ voisins) avant de retenir uniquement les attributs au signe invariant.

---

### Question 4 : Révélation de la fuite de données et F1 suspect
- **Information révélatrice** : L'importance par permutation classe la colonne `statut_enquete` avec une valeur de **0.754**, reléguant le `montant` à 0.285. Cette variable capture à elle seule l'essentiel de la décision.
- **Pourquoi un F1 de 0.9323 doit alerter** : Dans la détection de fraude réelle (problème complexe et asymétrique), un saut de F1 de 0.8636 à 0.9323 causé par une unique nouvelle colonne est le symptôme typique d'une fuite de données (*target leakage*). Le résultat d'une enquête bancaire n'est disponible que plusieurs jours **après** la constatation de la fraude : l'utiliser lors du scoring en temps réel revient à prédire le passé avec le futur.

---

### Question 5 : Régression Logistique vs Forêt Aléatoire en production
- **Recommandation** : Mettre en production la **régression logistique avec `log(montant)`** (ou le modèle EBM).
- **Justification** :
  1. **Coût de performance négligeable** : La perte de F1 n'est que de 0.0043 (0.8593 contre 0.8636 pour la forêt).
  2. **Interprétabilité intrinsèque totale** : Les coefficients ont une interprétation exacte et directe en cotes de probabilités ($\text{odds ratio}$ de 4.76 par transaction/24h, 0.928 par mois d'ancienneté).
  3. **Conformité juridique et auditabilité** : La loi 09-08 (art. 11) et le RGPD imposent de pouvoir justifier sans délai ni approximation toute décision automatisée. La logistique élimine le recours à des approximations locales instables.

---

### Question 6 : Équité et disparité de fausses alertes sur le groupe B
- **Pourquoi deux fois plus de fausses alertes sur le groupe B ?** :  
  Bien que le modèle ne dispose pas de la colonne `groupe`, il exploite la variable `anciennete`. Or, le groupe B est fortement surreprésenté parmi les clients récents (< 24 mois). Le modèle ayant appris qu'une faible ancienneté constitue un facteur de risque, les clients honnêtes du groupe B se retrouvent pénalisés par association statistique (effet proxy / biais indirect).
- **Métrique d'équité recommandée** : L'**Égalité des taux de fausses alertes** (*False Positive Rate Parity* ou *Equal Opportunity* conditionnée sur les non-fraudeurs).
- **Pourquoi ?** : Pour un client de bonne foi, le blocage injustifié de sa carte bancaire constitue un préjudice direct. Garantir que $FPR_A \approx FPR_B$ évite qu'une catégorie d'usagers légitimes ne subisse une friction commerciale discriminatoire.

---

### Question 7 : Comparaison rigoureuse entre outils hétérogènes (Orange vs H2O)
Pour comparer des explications issues de frameworks différents :
1. **Harmoniser les variables encodées** : Dans Orange, une variable binaire est binarisée en deux indicatrices `nuit=0` (+0.18) et `nuit=1` (+0.17). Il faut sommer leurs contributions marginales pour retrouver l'effet global (+0.35).
2. **Convertir les échelles** : H2O et EBM expriment les contributions en espace log-cote (logit), alors que SHAP sous Python/Orange les exprime en probabilités centrées. On passe de l'un à l'autre via la fonction sigmoïde $P = 1 / (1 + e^{-\sum \text{logit}})$.
3. **Comparer les rangs et contributions relatives** : Vérifier que l'ordre des importances relatives et le signe des contributions demeurent cohérents (montant et nuit systématiquement en tête).

---

### Question 8 : Détection d'une colonne masquée `montant_verifie`
- **Quel garde-fou réagit ?** : Le **garde-fou 2** (concentration excessive : une variable dépasse 60 % de l'importance totale).
- **Calcul de la part** :
  $$\text{Somme des importances} = 0.754 + 0.285 + 0.056 + 0.046 + 0.045 = 1.186$$
  $$\text{Part de } montant\_verifie = \frac{0.754}{1.186} \approx 63.58\% \approx 64\%$$
- Puisque $63.6\% > 60\%$, le pipeline Prefect lève immédiatement une exception bloquante : `ValueError: montant_verifie represente 64% de l importance`.

---

### Question 9 : Éléments assurant la traçabilité de la décision dans 6 mois
Pour reconstituer parfaitement la décision prise pour Mme Benali six mois plus tard :
1. **Commit Git** : L'empreinte exacte du code source d'inférence et d'explication (`git commit d24ee8f`).
2. **Version DVC des données** : Le hash DVC du jeu de données `transactions.csv` ayant servi à l'apprentissage.
3. **Artefact du modèle** : Le fichier sérialisé `models/model.pkl` tracé dans le registre MLflow.
4. **Graines aléatoires fixées** : `random_state=42` pour garantir la reproductibilité mathématique des arbres.
5. **Trace MLflow complète** : L'expérience `tp8-explicabilite` avec la fiche modèle `MODEL_CARD.md`, les métriques d'équité et le graphique waterfall individuel `shap_benali.png`.
6. **Entrées brutes auditées** : Les caractéristiques de la transaction archivées dans les journaux de requêtes (1 800 MAD, nuit=1, ancienneté=30, freq_24h=4).


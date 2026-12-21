# Guide d'utilisation d'Orange — Étape 12 du TP 8

Ce guide vous accompagne pas à pas pour réaliser facilement l'étape 12 sur le logiciel **Orange Data Mining**.

---

## 1. Préparation & Add-on Explain
1. Ouvrez **Orange**.
2. Vérifiez tout en bas de la boîte à outils à gauche si la catégorie **Explain** est présente :
   - Si elle n'y est pas : Allez dans le menu supérieur **Options > Add-ons...**
   - Cochez la case **Explain** (ou `Orange3-Explain`).
   - Cliquez sur **OK**, laissez Orange installer l'extension, puis redémarrez Orange.

---

## 2. Fichiers de données prêts
Les fichiers nécessaires ont déjà été créés et placés dans votre dossier :
- Les données d'entraînement : `data/transactions.csv`
- Le cas testé (Mme Benali) : `data/benali.csv` (et `tp8/benali.csv`)
  - Contenu : `montant=1800.0`, `anciennete=30`, `freq_24h=4`, `nuit=1`

---

## 3. Construction du Schéma Orange (Drag & Drop)

Posez les widgets suivants sur la grille :

### A. Données et Échantillonnage
1. **File** (nommé par exemple *File (Transactions)*) :
   - Ouvrez-le et sélectionnez `data/transactions.csv`.
   - Vérifiez que la colonne `fraude` a bien le rôle **target** et le type **categorical**.
2. **Data Sampler** (catégorie *Data*) :
   - Reliez `File (Transactions)` $\rightarrow$ `Data Sampler` (canal *Data* $\rightarrow$ *Data*).
   - Dans le widget : réglez la taille à **75 %**, cochez **Stratified** et **Replicable**.

### B. Modèle
3. **Random Forest** (catégorie *Model*) :
   - Reliez la sortie `Data Sample` du Data Sampler à l'entrée `Data` de Random Forest.
   - Double-cliquez sur Random Forest : réglez à **100 arbres**, cochez **Replicable training**.

### C. Widgets d'Explicabilité (Catégorie Explain)
4. Posez les 3 widgets d'analyse globale :
   - **Feature Importance**
   - **Explain Model**
   - **ICE**
   - *Connexions* : Pour chacun de ces trois widgets, tirez :
     - Le fil `Model` depuis Random Forest vers leur entrée `Model`.
     - Le fil `Remaining Data` depuis Data Sampler vers leur entrée `Data`.

5. Posez le widget d'analyse locale :
   - **Explain Prediction**
   - Posez un **deuxième widget File** (nommé *File (Benali)*) et chargez `benali.csv`.
   - *Connexions* :
     - Entrée `Model` $\leftarrow$ relier depuis `Random Forest` (sortie *Model*).
     - Entrée `Background Data` $\leftarrow$ relier depuis `Data Sampler` (sortie *Data Sample*).
     - Entrée `Data` $\leftarrow$ relier depuis le deuxième widget *File (Benali)* (sortie *Data*).

---

## 4. Réglages & Visualisations

Dans chaque widget de la catégorie Explain :
- **Target class** : Assurez-vous de sélectionner **1** (classe Fraude).
- **Explain Prediction (Mme Benali)** :
  - Vous observerez une prédiction d'environ **0.91** et une valeur de base de **0.11**.
  - Observez les barres de contribution :
    - `montant = 1800` : **+0.38**
    - `nuit=0` (+0.18) et `nuit=1` (+0.17) $\rightarrow$ total nuit **+0.35**
    - `anciennete = 30` : **+0.09**
    - `freq_24h = 4` : **-0.03**
- **ICE** : Choisissez la variable `montant` pour voir la courbe moyenne et les courbes individuelles centrées.
- **Explain Model** : Observez le nuage de points SHAP (équivalent au graphique Beeswarm de l'étape 4).
- **Feature Importance** : Observez le classement d'AUC (montant > nuit > freq_24h > anciennete).

---

## 5. Sauvegarde
- Cliquez sur **File > Save As...**
- Enregistrez sous le nom : `workflows/explication-tp8.ows` (dans le dossier `tp-mlops/workflows/`).
- Prenez les captures d'écran des widgets ouverts pour votre rapport si souhaité !


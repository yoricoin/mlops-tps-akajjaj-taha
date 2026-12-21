# 🧠 Comprendre le TP 1 de A à Z (Guide Simple & Intuitif)

Ce guide est fait **pour toi**, sans jargon inutile, avec des mots simples et des analogies concrètes pour que tu comprennes exactement **ce que tu fais**, **pourquoi tu le fais** et **à quoi sert chaque commande**.

---

## 🌟 1. En gros, c'est quoi ce TP ? (L'histoire en 2 minutes)

Imagine que tu es Data Scientist dans une banque. Ton chef te dit :  
> *"Crée-moi une intelligence artificielle qui détecte si une transaction par carte bancaire est une fraude ou pas."*

### Le problème sans MLOps (la méthode "bricolage") :
D'habitude, un débutant fait tout dans un notebook Jupyter :
1. Il teste un modèle avec 100 arbres, puis 200 arbres, puis change un réglage...
2. Deux jours plus tard, il ne sait plus quel code a donné quel score.
3. Il sauvegarde son modèle sous `modele_final_v2_VRAIMENT_FINAL.pkl` et l'envoie sur Slack ou Teams.
4. Si les données changent, plus personne ne sait avec quelles données le modèle a été entraîné.

**Résultat : C'est le chaos total.**

---

### La solution MLOps (ce qu'on fait dans ce TP) :
Le **MLOps** (*Machine Learning Operations*), c'est installer des outils professionnels pour automatiser, tracer et fiabiliser l'IA :

```text
[Données]  --->  [Entraînement avec Traçage]  --->  [Comparaison Web]  --->  [Mise en Production]
(gérées par DVC)       (MLflow autolog)             (MLflow UI)              (Alias @production)
```

Dans ce TP, on utilise **3 outils magiques** :
1. **MLflow Tracking** : Une "boîte noire d'avion" qui enregistre automatiquement chaque essai (qui a tourné, avec quels réglages, quel score, et sauvegarde le modèle). Tout est visible sur un site web (`http://localhost:5000`).
2. **MLflow Model Registry** : Un catalogue officiel. Le meilleur modèle reçoit l'étiquette **`@production`**. Le site web de la banque sait toujours quel modèle utiliser sans toucher au code.
3. **DVC (Data Version Control)** : Git est parfait pour le code (texte léger), mais Git plante si on lui met des gros fichiers CSV ou des images de plusieurs gigaoctets. DVC permet de versionner les données sans alourdir Git.

---

## 🛠️ 2. Chaque Commande Expliquée Pas à Pas

Voici l'intégralité des commandes du TP, traduites en langage simple.

---

### 🔹 Phase d'Installation (Préparer le terrain)

#### 1. `mkdir tp-mlops; cd tp-mlops`
* **Traduction** : *"Crée un dossier appelé `tp-mlops` et rentre dedans."*
* **Pourquoi ?** Pour que tous nos fichiers soient rangés dans un dossier propre.

#### 2. `python -m venv .venv`
* **Traduction** : *"Crée un environnement virtuel Python dans le dossier `.venv`."*
* **Pourquoi ?** C'est une bulle protectrice. Si on installe des bibliothèques pour ce TP, elles restent enfermées dans ce dossier et ne vont pas dérégler les autres projets de ton ordinateur.

#### 3. `.venv\Scripts\Activate.ps1`
* **Traduction** : *"Active la bulle protectrice dans ce terminal."*
* **Pourquoi ?** Désormais, quand on tape `python` ou `pip`, l'ordinateur utilise le Python de la bulle (`.venv`) et pas le Python général de Windows.

#### 4. `pip install --upgrade pip -q`
* **Traduction** : *"Mets à jour l'installateur de paquets pip sans afficher 50 lignes de texte (`-q` = silencieux)."*

#### 5. `pip install mlflow dvc scikit-learn pandas numpy joblib`
* **Traduction** : *"Télécharge et installe nos 6 outils clés."*
  * **`mlflow`** : Le tableau de bord et gestionnaire de modèles.
  * **`dvc`** : L'outil pour versionner les données volumineuses.
  * **`scikit-learn`** : La boîte à outils de Machine Learning (contient l'algorithme Forêt Aléatoire).
  * **`pandas`** : Pour manipuler les tableaux de données (CSV).
  * **`numpy`** : Pour les calculs mathématiques et nombres aléatoires.
  * **`joblib`** : Pour sauvegarder et recharger rapidement des objets Python.

#### 6. `New-Item -ItemType Directory -Force data, models, src | Out-Null`
* **Traduction** : *"Crée trois dossiers : `data` (pour les CSV), `models` (pour les modèles) et `src` (pour le code source)."*
* **Pourquoi le `| Out-Null` ?** Juste pour éviter que PowerShell n'affiche un tableau inutile dans le terminal.

#### 7. `mlflow --version` et `dvc --version`
* **Traduction** : *"Vérifie que MLflow et DVC sont bien installés et affichent leur numéro de version."*

---

### 🔹 Étape 1 : Générer les données (`python donnees.py`)

* **Ce qu'on fait** : On crée un fichier `data/transactions.csv` avec 5000 fausses transactions bancaires (montant, ancienneté du client, fréquence d'achats, heure de nuit, et si c'est une fraude : 0 ou 1).
* **La ligne ultra-importante** :
  ```python
  rng = np.random.default_rng(7)
  ```
  Le chiffre **`7`** est une "graine" (*seed*). Même si ce sont des nombres aléatoires, fixer la graine garantit que ton ordinateur va générer **exactement les mêmes 5000 lignes que le prof et tes camarades**. En MLOps, ça s'appelle la **reproductibilité**.
* **Résultat** : 5000 transactions créées dont **568 fraudes**.

---

### 🔹 Étape 2 : Lancer le serveur MLflow

```powershell
mlflow server --host 127.0.0.1 --port 5000 `
  --backend-store-uri sqlite:///mlflow.db `
  --default-artifact-root ./mlartifacts
```
* **Traduction** : *"Lance le site web de suivi MLflow sur mon ordinateur."*
* **Décryptage des options** :
  * `--host 127.0.0.1 --port 5000` : Le serveur est accessible sur ton navigateur à l'adresse `http://127.0.0.1:5000`.
  * `--backend-store-uri sqlite:///mlflow.db` : Sauvegarde tous les historiques (noms des runs, scores, dates) dans un petit fichier de base de données SQLite `mlflow.db`. C'est **obligatoire** pour que le registre de modèles fonctionne.
  * `--default-artifact-root ./mlartifacts` : Met les fichiers lourds (les modèles entraînés) dans le dossier `mlartifacts`.

---

### 🔹 Étape 3 : Le premier entraînement (`python src/train.py 200 8`)

* **Ce qu'on fait** : On entraîne notre première Forêt Aléatoire avec **200 arbres** (`n_estimators=200`) et une **profondeur max de 8** (`max_depth=8`).
* **La ligne magique dans le code** :
  ```python
  mlflow.sklearn.autolog()
  ```
  Grâce à cette seule ligne, MLflow s'occupe de tout :
  1. Il espionne l'entraînement.
  2. Il enregistre tous les réglages.
  3. Il sauvegarde le modèle entraîné.
* **Le score calculé** :
  Le score **F1** mesure la qualité de détection des fraudes. On obtient **`F1 = 0.8549`** (soit environ 85.5% d'efficacité).
* Dans ton navigateur sur `http://127.0.0.1:5000`, tu vois immédiatement apparaître une ligne nommée `rf-200-8` !

---

### 🔹 Étape 4 : Tester 5 réglages différents et les comparer

```powershell
foreach ($p in '100 4', '200 8', '300 12', '500 16', '600 24') {
    $a = $p -split ' '
    python src/train.py $a[0] $a[1]
}
```
* **Traduction** : *"Fais une boucle pour entraîner 5 modèles avec des configurations de plus en plus complexes."*
* **Les résultats obtenus** :
  1. `100 arbres, prof 4` : **F1 = 0.6634** ➔ Trop simple, il rate beaucoup de fraudes.
  2. `200 arbres, prof 8` : **F1 = 0.8549** ➔ Belle progression.
  3. `300 arbres, prof 12` : **F1 = 0.8636** ➔ Très bon.
  4. `500 arbres, prof 16` : **F1 = 0.8669** ➔ **Le champion ! Meilleur score.**
  5. `600 arbres, prof 24` : **F1 = 0.8636** ➔ Ça stagne ! Ajouter 100 arbres de plus fait perdre du temps de calcul pour aucun gain.
* **Dans l'interface web** : Tu coches ces 5 exécutions et tu cliques sur **Compare**. Tu obtiens un graphique comparatif clair.

---

### 🔹 Étape 5 : Enregistrer le champion dans le Registre

On prend l'identifiant (*Run ID*) du modèle `500 16` et on le promeut :
```python
mv = mlflow.register_model(f'runs:/{RUN_ID}/model', 'fraude-tp1')
MlflowClient().set_registered_model_alias(
    'fraude-tp1', 'production', mv.version
)
```
* **Traduction** : *"Enregistre ce modèle sous le nom officiel `fraude-tp1` (version 1) et colle-lui l'étiquette `@production`."*
* **Pourquoi ?** Comme ça, le système sait officiellement que c'est CE modèle qui doit être utilisé pour les vraies transactions.

---

### 🔹 Étape 6 : Tester le modèle avec son étiquette

```python
m = mlflow.pyfunc.load_model('models:/fraude-tp1@production')
X = pd.DataFrame(
    [{'montant': 8500.0, 'anciennete': 3, 'freq_24h': 9, 'nuit': 1}]
)
print('prediction :', m.predict(X))
```
* **Traduction** : *"Charge le modèle qui porte l'étiquette `@production` et donne-lui une transaction suspecte (8500€, client depuis 3 mois seulement, 9 achats en 24h, en pleine nuit)."*
* **Résultat** : `prediction : [1]` ➔ L'IA a répondu **1 (Fraude détectée)** !

---

### 🔹 Étape 7 : Le versioning des données avec DVC

```powershell
git init
dvc init
dvc add data/transactions.csv
```
* **`git init`** : Active Git pour suivre le code.
* **`dvc init`** : Active DVC pour gérer les données volumineuses.
* **`dvc add data/transactions.csv`** : 
  1. DVC prend le fichier de 5000 transactions (85 Ko).
  2. Il le met en sécurité dans son cache.
  3. Il crée un tout petit fichier : `data/transactions.csv.dvc` (qui pèse **100 octets** seulement).
  4. Il dit à Git d'ignorer le gros CSV.
* **Résultat** : Git ne stocke que le petit fichier de 100 octets. Le dépôt reste ultra rapide et léger !

---

### 🔹 Étape 8 : Le script tout-en-un (`.\run_tp1.ps1`)

* **Traduction** : *"Un script qui relance automatiquement la génération de données et les 5 entraînements à la suite sans qu'on ait besoin de retaper une seule ligne."*
* C'est la base de l'automatisation en entreprise (pipelines CI/CD).

---

## 🎯 3. Comment voir le résultat sur Microsoft Edge ?

Le serveur tourne en arrière-plan. Ouvre **Microsoft Edge** et colle cette adresse :

👉 **`http://127.0.0.1:5000`**

Voici ce que tu vas voir :

1. **Voir les entraînements et comparer les scores** :
   - Clique à gauche sur l'expérience **`tp1-decouverte`**.
   - Tu verras la liste des modèles (`rf-500-16`, `rf-300-12`, etc.) avec leur score `f1_test`.
   - Coche les 5 cases à gauche et clique sur le bouton **Compare** en haut. C'est ici que tu peux faire la capture d'écran pour ton rendu !
2. **Voir le modèle en production** :
   - Clique en haut sur l'onglet **Models**.
   - Clique sur **`fraude-tp1`**.
   - Tu verras la **Version 1** avec un badge bleu/vert marqué **`@production`**. C'est ta deuxième capture d'écran !

---

## 💡 4. Les 5 Questions du Devoir (Expliquées simplement)

Si ton professeur te pose des questions ou pour ton compte rendu, voici les réponses expliquées avec du bon sens :

### Q1. Quelle différence entre un paramètre et une métrique dans MLflow ?
* **Un paramètre** : C'est ce que **tu choisis avant** d'appuyer sur "Entraîner". C'est un réglage fixe.  
  *Exemple* : Le nombre d'arbres (`n_estimators = 200`) ou la profondeur (`max_depth = 8`).
* **Une métrique** : C'est la note que le modèle obtient **après** (ou pendant) l'entraînement. C'est le résultat.  
  *Exemple* : Le score `f1_test = 0.8549` ou la précision `accuracy = 92%`.

---

### Q2. Deux modèles ont un F1 presque identique, mais un met 10 secondes et l'autre 2 minutes. Lequel choisis-tu et pourquoi ?
* **Réponse** : Je choisis le modèle **le plus rapide et le plus léger**.
* **Pourquoi ?**
  1. **En production**, chaque milliseconde compte : un modèle plus léger répond plus vite au client qui attend à la caisse.
  2. **Coût en électricité / serveurs** : Si on doit ré-entraîner le modèle toutes les semaines avec des millions de lignes, un modèle lourd va coûter très cher en cloud pour un gain quasi nul.

---

### Q3. À quoi sert l'alias `@production` plutôt qu'un numéro de version (v1, v2) dans le code ?
* **Réponse** : Pour ne **jamais toucher au code de l'application**.
* **Pourquoi ?**
  Si le code demandait `modele_v1`, le jour où on passe à `modele_v2`, il faudrait modifier le code de la banque, re-tester, re-déployer et couper le service.
  Avec l'alias, le code demande toujours : *"Donne-moi le modèle qui a l'étiquette `@production`"*. Il suffit d'un clic dans MLflow pour déplacer l'étiquette sur la nouvelle version, sans aucune coupure ! Et si la nouvelle version bogue, on remet l'étiquette sur l'ancienne en 2 secondes (*rollback*).

---

### Q4. Que contient le fichier `.dvc` et pourquoi Git ne doit pas suivre le CSV ?
* **Que contient le `.dvc` ?** : C'est un simple fichier texte qui contient le "ticket de caisse" du fichier : son empreinte (hash MD5 `cf9f6f8...`), sa taille (85902 octets) et son nom (`transactions.csv`).
* **Pourquoi pas dans Git ?** : Parce que Git garde tout son historique en mémoire. Si ton CSV fait 5 Go et que tu le modifies 10 fois, ton dossier Git fera 50 Go et ton ordinateur va ramer. Git garde le petit ticket texte, et DVC gère le gros fichier à côté.

---

### Q5. Quelles sont deux infos à enregistrer en plus pour qu'une exécution soit 100% reproductible ?
1. **La graine aléatoire complète (Random Seed)** : Pour s'assurer que la découpe des données (train / test) et les tirages aléatoires soient toujours strictement les mêmes.
2. **L'environnement logiciel exact** : La version exacte de Python et le fichier listant les versions de toutes les bibliothèques (`requirements.txt` ou hash du commit Git), car une mise à jour d'une bibliothèque peut changer légèrement les résultats.

# TP 4 — Versionner Données et Expérimentations avec DVC
**Déploiement d'Applications Intelligentes · MLOps**

---

## 1. Objectifs Pédagogiques
- Démontrer pourquoi Git seul est inadapté au versioning des fichiers volumineux (croissance irréversible du dossier `.git`).
- Versionner les jeux de données avec **DVC (Data Version Control)** et un stockage distant (`C:\dvcstore`).
- Restaurer un état antérieur complet (*Time Travel* : code et données synchronisés).
- Mettre en place un pipeline reproductible dans `dvc.yaml` avec gestion intelligente du cache.
- Comparer des expérimentations légères sans polluer l'historique Git (`dvc exp`).
- Valider la reproductibilité en équipe via `git clone` et `dvc pull`.

---

## 2. Déroulement et Résultats par Étape

### Étape 1 — Mesurer le problème avant de le résoudre
- Génération d'un gros fichier de 2 millions de lignes `data/gros.csv` (~32.8 Mo).
- Commit dans Git, puis mesure de la taille du dépôt : `.git` monte à **13.2 Mo**.
- Annulation du commit via `git reset --hard HEAD~1` et suppression du fichier.
- **Constat** : La taille du dossier `.git` **ne redescend pas** (reste à 13.2 Mo). Git conserve les objets dans son historique interne (`.git/objects`), prouvant la nécessité d'un outil dédié comme DVC.

### Étape 2 — Versionner le jeu de données avec DVC (v1)
- Commande : `dvc add data/transactions.csv`
- Fichier pointeur généré : `data/transactions.csv.dvc` (taille : **102 octets**)
- Empreinte MD5 v1 : `cf9f6f86c141e7df32c61715c493483f`
- Tag Git associé : `v1`
- Publication : `dvc push` envoie le fichier lourd dans le stockage distant `C:\dvcstore`.

### Étape 3 — Publier une deuxième version des données (v2)
- Simulation d'une nouvelle collecte : multiplication des montants par $1.3$.
- Détection automatique par DVC :
  ```text
  data\transactions.csv.dvc:
      changed outs:
          modified: data\transactions.csv
  ```
- Mise à jour et commit :
  - Tag Git : `v2`
  - Push : `1 file pushed` vers `C:\dvcstore`.
  - Nouvelle empreinte MD5 v2 : `21e203794a21e494f757ce4d886c6265`

### Étape 4 — Prouver le retour arrière complet (*Time Travel*)
Vérification de la cohérence synchronisée code + données :
- **Retour en v1** :
  ```powershell
  git checkout v1; dvc checkout
  Get-Content data/transactions.csv -TotalCount 2
  ```
  *Premier montant :* **`493.42`**
- **Retour sur la branche courante (`master`)** :
  ```powershell
  git checkout master; dvc checkout
  Get-Content data/transactions.csv -TotalCount 2
  ```
  *Premier montant :* **`641.45`**
- **Vérification mathématique** : $493.42 \times 1.3 = 641.446 \approx 641.45$. Le couple code et données est parfaitement synchronisé et restauré sans ambiguïté.

### Étape 5 — Pipeline reproductible (`dvc.yaml`) et DAG
Le fichier `dvc.yaml` structure le pipeline en 3 étapes :
1. `preparer` : dépend de `src/preparer.py` et `data/transactions.csv` ; sortie `data/prepare`.
2. `entrainer` : dépend de `src/entrainer.py` et `data/prepare` ; sortie `models/model.pkl`.
3. `evaluer` : dépend de `src/evaluer.py`, `models/model.pkl` et `data/prepare` ; sortie `reports/metrics.json`.

**Graphe de dépendances généré (`dvc dag`) :**
```text
    +---------------------------+  
    | data\transactions.csv.dvc |  
    +---------------------------+  
                  *                
                  *                
                  *                
            +----------+           
            | preparer |           
            +----------+           
           ***         ***         
          *               *        
        **                 ***     
+-----------+                 *    
| entrainer |              ***     
+-----------+             *        
           ***         ***         
              *       *            
               **   **             
             +---------+           
             | evaluer |           
             +---------+           
```

### Étape 6 — Déclenchement ciblé et mécanisme de cache
1. **Sans modification** (`dvc repro`) :
   ```text
   Stage 'preparer' didn't change, skipping
   Stage 'entrainer' didn't change, skipping
   Stage 'evaluer' didn't change, skipping
   Data and pipelines are up to date.
   ```
2. **Après modification de `max_depth: 6` dans `params.yaml`** :
   ```text
   Stage 'preparer' didn't change, skipping
   Running stage 'entrainer':
   Running stage 'evaluer':
   evaluation : {'f1': 0.8306, 'precision': 0.9035, 'recall': 0.7687}
   ```
   > **Preuve clé** : L'étape de préparation n'a pas été rejouée car ses dépendances n'ont pas changé. Seules les étapes impactées (`entrainer` et `evaluer`) se sont relancées. Le score F1 obtenu est exactement **0.8306**.

### Étape 7 — Comparaison des expérimentations (`dvc exp`)
Trois variantes d'hyperparamètres ont été testées sans créer de commit Git polluant :

| Expérimentation | `n_estimators` | `max_depth` | F1 | Precision | Recall |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `minim-craw` | 300 | 8 | **0.8594** | 0.9016 | 0.8209 |
| `vapid-gude` | 300 | 16 | **0.8626** | 0.8828 | 0.8433 |
| `comic-gaol` | 600 | 20 | **0.8593** | 0.8760 | 0.8433 |

### Étape 8 — Simulation du travail en équipe (Clone & Pull)
Simulation d'un collègue clonant le projet depuis `$env:TEMP\collegue` :
1. `git clone` : Seul le fichier pointeur `data/transactions.csv.dvc` (102 octets) est récupéré par Git. Le dossier `data/` ne contient pas le CSV lourd.
2. `dvc pull` : DVC rapatrie les données réelles et les modèles depuis le remote `C:\dvcstore` :
   ```text
   A       data\prepare\
   A       data\transactions.csv
   A       models\model.pkl
   5 files fetched and 4 files added
   ```
3. **Contrôle d'intégrité par empreinte MD5** :
   - Empreinte sur le poste principal : `21E203794A21E494F757CE4D886C6265`
   - Empreinte chez le collègue : `21E203794A21E494F757CE4D886C6265`
   - **Résultat** : Identique au bit près.

---

## 3. Réponses aux Questions du Compte Rendu

### 1. Pourquoi la taille du dépôt `.git` ne redescend-elle pas après suppression du gros fichier ?
Git est un système de contrôle de version immuable. Lorsqu'un fichier est commité, Git stocke son contenu sous forme de blob compressé dans `.git/objects/`. Même si le commit est annulé dans l'arbre de travail (`HEAD`), l'objet reste présent dans la base de données interne de Git pour permettre un éventuel `reflog` ou retour arrière. Par conséquent, tout développeur qui clonera le dépôt téléchargera obligatoirement ces mégaloctets historiques.

### 2. Que contient le fichier `.dvc`, et où se trouvent réellement les données ?
Le fichier `.dvc` (ex: `transactions.csv.dvc`) est un fichier pointeur texte léger (~100 octets). Il contient uniquement des métadonnées :
- L'empreinte MD5 du fichier (`md5: 21e203794a21e494f757ce4d886c6265`),
- Sa taille en octets (`size: 86374`),
- Son chemin relatif (`path: transactions.csv`).

Les données réelles ne sont jamais stockées dans Git. Elles se trouvent :
1. En local : dans le cache interne de DVC (`.dvc/cache/`), indexées par leur hash.
2. À distance : sur le stockage distant configuré (`remote`, ici `C:\dvcstore`, ou sur un bucket S3/Azure/MinIO en entreprise).

### 3. Un collègue lance `git checkout v1` mais oublie `dvc checkout`. Que risque-t-il concrètement ?
Il subit une **désynchronisation critique entre le code et les données** :
- Git aura restauré les fichiers de code et le pointeur `.dvc` de la version `v1`.
- Mais le fichier de données physique présent sur le disque sera toujours celui de la `v2` (version courante).
- **Conséquence directe** : S'il lance un entraînement ou des tests, ses calculs s'exécuteront avec le code de la `v1` sur les données de la `v2`. Les résultats obtenus seront erronés, non reproductibles et impossibles à corréler avec les métriques enregistrées lors de la v1.

### 4. Vous modifiez uniquement `max_depth`. Pourquoi l'étape de préparation n'est-elle pas rejouée ?
Grâce au graphe de dépendances (DAG) et au système de hachage de DVC :
- Dans `dvc.yaml`, l'étape `preparer` ne dépend que de `src/preparer.py`, `data/transactions.csv` et du paramètre `preparation.test_size`.
- Comme aucun de ces trois éléments n'a été altéré, le hash calculé par DVC correspond exactement à celui consigné dans `dvc.lock`.
- DVC constate que les sorties de `preparer` sont toujours valides et saute l'exécution (`Stage 'preparer' didn't change, skipping`), évitant ainsi un coût CPU/I-O inutile.

### 5. DVC et MLflow se recouvrent-ils ? Précisez ce que chacun apporte et pourquoi on utilise les deux.
**Non, ils ne se recouvrent pas : ils sont complémentaires et forment la stack MLOps standard.**
- **DVC (Data & Pipeline Orchestration)** :
  - Spécialisé dans le versioning des gros fichiers de données et modèles lourds via Git.
  - Construit et optimise les pipelines avec gestion de cache (`dvc repro`).
  - Assure la stricte reproductibilité des jeux de données d'entrée.
- **MLflow (Experiment Tracking & Model Governance)** :
  - Fournit une interface graphique interactive pour comparer finement les métriques, logs et courbes d'entraînement.
  - Gère le cycle de vie du modèle avec son registre centralisé (**Model Registry**), les alias de déploiement (`@production`, `@staging`) et le serving.
- **En résumé** : DVC garantit que la donnée et le code sont identiques et versionnés, tandis que MLflow permet d'analyser, choisir et déployer le meilleur modèle issu de ces entraînements.

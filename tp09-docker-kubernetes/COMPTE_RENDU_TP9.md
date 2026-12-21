# Compte-Rendu — TP 9 : Conteneuriser un modèle avec Docker et le déployer sur Kubernetes

**Module** : Déploiement d'Applications Intelligentes · MLOps  
**Auteur** : Taha  
**Environnement** : Windows PowerShell, Docker Desktop 4.66.1 (Engine v29.3.1), Kubernetes (kind v0.33.0, kubectl v1.34.1)  
**Date de réalisation** : Novembre 2026  

---

## 1. Synthèse de l'Expérimentation

Ce TP a permis d'industrialiser le modèle de détection de fraude entraîné dans les TP précédents en franchissant deux étapes clés du cycle MLOps :
1. **La Conteneurisation (Docker)** : Création d'une image standardisée, isolée et autonome garantissant une stricte reproductibilité des prédictions (cas de test de Mme Benali).
2. **L'Orchestration (Kubernetes)** : Déploiement en cluster local haute disponibilité avec répartition de charge, montée en charge dynamique, auto-réparation (*self-healing*), mise à jour sans coupure (*zero-downtime rolling update*) et retour arrière après panne (*rollback*).

---

## 2. Réponses Détaillées aux Questions du TP

### Question 1 : Différence entre Image et Conteneur & Prise en compte d'un nouveau code
- **Différence** : Une **image Docker** est un modèle passif, statique et immuable en lecture seule qui regroupe le système d'exploitation de base (Debian slim), les dépendances, le code et les artefacts du modèle. Un **conteneur** est une instance vivante et isolée en cours d'exécution de cette image, dotée de son propre espace de noms réseau, de processus et d'une couche supérieure modifiable en écriture.
- **Modification de code** : Comme l'image est immuable, modifier `api/main.py` sur la machine hôte ne modifie en rien le conteneur en cours. Pour que le conteneur utilise le nouveau code, il faut **reconstruire l'image** (`docker build -t fraude-api:X.Y .`) puis instancier un nouveau conteneur basé sur cette nouvelle image (ou déclencher une mise à jour d'image sous Kubernetes avec `kubectl set image`).

---

### Question 2 : Verrouillage des dépendances avec `==` dans `requirements.txt`
- Le symbole `==` fige de manière déterministe les versions précises des paquets (`scikit-learn==1.9.1`, `pandas==3.1.0`, etc.).
- **Risque encouru** : La sérialisation d'un modèle avec `joblib` ou `pickle` dépend étroitement de la structure interne des classes de Scikit-Learn. Si l'on omettait la version, `pip install` installerait la dernière version disponible (ex: 2.x), provoquant au démarrage soit des avertissements critiques (`InconsistentVersionWarning`), soit des échecs stricts de désérialisation (`ModuleNotFoundError`, `AttributeError`), soit des altérations silencieuses des probabilités prédites.

---

### Question 3 : Mesure du Cache et Ordre des Instructions du Dockerfile
- **Mesure de reconstruction initiale (ou mauvais ordre)** : **~518 s** (téléchargement et compilation des roues NumPy, SciPy, Pandas, Scikit-Learn).
- **Mesure de reconstruction après modification de code (bon ordre)** : **1.1 s** (gain de plus de 99%).
- **Explication (Couches et Cache)** : 
  Chaque instruction du Dockerfile génère une couche (*layer*) mise en cache. Si une couche change, toutes les couches suivantes sont invalidées et doivent être réexécutées. 
  En copiant `requirements.txt` et en exécutant `pip install` **avant** la copie du code applicatif (`api/`), la modification de `api/main.py` n'invalide que la couche légère finale. Les bibliothèques lourdes sont immédiatement reprises du cache (`CACHED`), rendant la compilation quasi-instantanée sans solliciter la connexion Internet.

---

### Question 4 : RUN vs CMD, `--host 0.0.0.0` et `EXPOSE`
- **Différence RUN vs CMD** :
  - `RUN` s'exécute à la **construction** de l'image (*build time*) pour préparer l'environnement (ex: installer des paquets pip). Le résultat est figé dans le système de fichiers de l'image.
  - `CMD` définit la commande par défaut exécutée au **démarrage du conteneur** (*run time*) pour lancer le processus principal de l'application (ici le serveur Uvicorn).
- **Pourquoi `--host 0.0.0.0` ?** : Par défaut, un serveur local écoute sur `127.0.0.1` (localhost). À l'intérieur d'un conteneur, cela signifie qu'il n'écoute que sur la boucle locale interne au conteneur. Spécifier `0.0.0.0` lie le serveur à toutes les interfaces réseau du conteneur, lui permettant de recevoir les paquets transférés depuis l'extérieur.
- **Suffisance de `EXPOSE 8000`** : Non. `EXPOSE` est purement déclaratif et documentaire. Pour rendre le port joignable depuis l'hôte, il faut explicitement mapper le port lors de l'exécution avec `-p 8000:8000` ou configurer un Service Kubernetes.

---

### Question 5 : Rôle du Deployment, du Service et du Label Selector
- **Deployment** : Gère la flotte de pods selon un état souhaité (maintien du nombre de réplicas, auto-réparation, mises à jour progressives).
- **Service** : Fournit une adresse IP stable et un nom DNS interne (`http://fraude-api`), en agissant comme répartiteur de charge (*load balancer*) vers les pods sains.
- **Étiquette `app: fraude-api`** : Sert de clé de liaison logique (*label selector*) unissant le Deployment, ses Pods créés et le Service.
- **Conséquence si selector = `app: fraude`** : Le Service chercherait des pods portant le label `app: fraude`. Comme nos pods portent `app: fraude-api`, aucun pod ne correspondrait. Le Service n'aurait aucun *Endpoint* cible et toute requête HTTP échouerait avec une erreur de connexion (404/503/timeout).

---

### Question 6 : Transition 0/1 $\to$ 1/1 et Rôle de la `readinessProbe`
- **Transition 0/1 à 1/1** : Le statut `0/1 Running` indique que le conteneur Linux est démarré, mais que la sonde d'aptitude (`readinessProbe` interrogeant `/health`) n'a pas encore validé que l'application FastAPI a fini de charger le modèle en mémoire. Une fois le code HTTP 200 reçu, le pod passe à `1/1 Running` (prêt à recevoir du trafic).
- **Sans readinessProbe lors du déploiement de la version 2.1** : Kubernetes aurait envoyé du trafic au nouveau pod dès son lancement. Comme la version 2.1 plantait au démarrage (`FileNotFoundError: models/modele.pkl`), les utilisateurs auraient immédiatement subi des erreurs 502 Bad Gateway ou des connexions rejetées. La sonde a empêché tout trafic d'atteindre ce pod en échec.

---

### Question 7 : Mesures de la Mise à Jour (Étape 18) et Rôle de `preStop`
- **Nombre d'erreurs mesurées** : **0 erreur** sur l'ensemble des requêtes pendant toute la bascule de la version 1.0 vers la version 2.0.
- **Rôle de `preStop: exec ["sleep", "5"]`** : Lors de l'arrêt progressif d'un ancien pod, Kubernetes retire d'abord le pod des tables de routage du Service puis exécute le hook `preStop`. La pause de 5 secondes garantit que toutes les requêtes HTTP déjà en vol ont le temps d'être traitées jusqu'au bout avant que le conteneur ne reçoive le signal de terminaison `SIGTERM`.

---

### Question 8 : Tableau Récapitulatif « Avantage / Mesure Obtenue »

| Dimension MLOps | Avantage Visé | Mesure Obtenue dans le TP |
| :--- | :--- | :--- |
| **Cohérence (Reproductibilité)** | Même prédiction quel que soit l'environnement | **0.6738** obtenu de manière 100% identique sur la machine hôte, dans Docker et dans Kubernetes. |
| **Portabilité (Étape 10)** | Déploiement sans registre par simple archive | Archive `fraude-api-1.0.tar` de **219 Mo** générée et rechargeable sur tout hôte Docker. |
| **Évolutivité (Étapes 15-16)** | Montée en charge et répartition équitable | Passage de 2 à 4 pods en **3 secondes** ; répartition équilibrée (72 vs 76 requêtes) avec **0 erreur**. |
| **Résilience (Étape 17)** | Auto-réparation automatique en cas de crash | Nouveau pod recréé automatiquement en **17 secondes** après suppression manuelle. |
| **Disponibilité (Étape 18)** | Mise à jour applicative sans interruption | Transition v1.0 $\to$ v2.0 transparente avec **0 coupure et 0 erreur** pour le client. |
| **Sécurité (Étape 19)** | Protection contre les versions en panne | Pod v2.1 bloqué en `Error / CrashLoopBackOff`, isolation totale du trafic client, retour arrière immédiat via `rollout undo`. |

---

## 3. Preuves et Traces d'Exécution Réelles

### Prédiction locale dans Docker (Étape 7) :
```text
fraude probabilite version hote        
------ ----------- ------- ----
  True      0.6738 1.0     259b80139e29
```

### Répartition de charge dans Kubernetes (Étape 15) :
```text
17:00:09 {'v1.0': 28} pods: 2 erreurs: 0
17:00:11 {'v1.0': 30} pods: 2 erreurs: 0
17:00:14 {'v1.0': 30} pods: 2 erreurs: 0
17:00:16 {'v1.0': 30} pods: 2 erreurs: 0
17:00:18 {'v1.0': 30} pods: 2 erreurs: 0
reponses par pod : {'fraude-api-7b597b698c-w6fkb': 72, 'fraude-api-7b597b698c-hgrw4': 76}
```

### Montée en charge à 4 pods (Étape 16) :
```text
17:02:21 {'v1.0': 29} pods: 3 erreurs: 0
17:02:23 {'v1.0': 29} pods: 4 erreurs: 0
17:02:25 {'v1.0': 28} pods: 4 erreurs: 0
reponses par pod : {'fraude-api-7b597b698c-hgrw4': 28, 'fraude-api-7b597b698c-w6fkb': 30, 'fraude-api-7b597b698c-z9qhq': 17, 'fraude-api-7b597b698c-xd794': 11}
```

### Auto-réparation après suppression d'un pod (Étape 17) :
```text
pod "fraude-api-7b597b698c-xd794" deleted from default namespace
NAME                          READY   STATUS    RESTARTS   AGE
fraude-api-7b597b698c-hgrw4   1/1     Running   0          4m8s
fraude-api-7b597b698c-pv5r6   1/1     Running   0          17s
fraude-api-7b597b698c-w6fkb   1/1     Running   0          4m8s
fraude-api-7b597b698c-z9qhq   1/1     Running   0          69s
```

### Retour arrière réussi après version buggée (Étape 19) :
```text
FileNotFoundError: [Errno 2] No such file or directory: 'models/modele.pkl'
deployment.apps/fraude-api rolled back
deployment "fraude-api" successfully rolled out
NAME                          READY   STATUS    RESTARTS   AGE
fraude-api-5646748c6d-8df5w   1/1     Running   0          4m19s
fraude-api-5646748c6d-tg6xt   1/1     Running   0          4m29s
```


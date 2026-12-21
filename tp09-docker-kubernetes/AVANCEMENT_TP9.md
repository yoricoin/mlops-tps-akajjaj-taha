# Aide-mémoire et État d'Avancement — TP 9

**Sujet** : TP 9 — Conteneuriser un modèle avec Docker et le déployer sur Kubernetes  
**Durée** : 3 h 30 | Partie 7 du cours MLOps  
**Environnement** : Windows PowerShell  
**Dernière mise à jour** : 2026-11-04  

---

## 1. État actuel de l'environnement (Déjà fait et prêt)

- [x] **Docker Desktop** : Démarré et opérationnel (Engine v29.3.1).
- [x] **Kubectl** : Installé (`v1.34.1`).
- [x] **Kind** : Installé avec succès via winget (`v0.33.0`).
- [x] **Image Docker de base** : `python:3.12-slim` téléchargée et testée avec succès (**Étape 1 validée**).
- [x] **Modèle du TP 3** : Forêt aléatoire avec scikit-learn `1.9.1` présente dans `tp-mlops/fraude-api/models/model.pkl`.
- [x] **Tous les fichiers du projet sont créés** dans `tp-mlops/fraude-api/` :
  - `api/main.py` : Service FastAPI avec endpoints `/health` et `/predict` (Mme Benali $\to$ $P \approx 0.8899$).
  - `api/client.py` : Client Python d'interrogation du Service Kubernetes.
  - `requirements.txt` : Versions verrouillées (`fastapi==0.162.0`, `uvicorn==0.54.0`, `scikit-learn==1.9.1`, `pandas==3.1.0`, `joblib==1.6.0`).
  - `Dockerfile` : Instructions ordonnées pour tirer parti du cache des couches Docker.
  - `.dockerignore` : Ignore `.venv`, `data`, `__pycache__`, `.git`.
  - `k8s/deployment.yaml` : Déploiement 2 réplicas avec readinessProbe et `preStop: ["sleep", "5"]`.
  - `k8s/service.yaml` : Service ClusterIP exposant le port 80 vers 8000.

---

## 2. Point d'arrêt exact

Nous nous sommes arrêtés au lancement de la construction de l'image de fraude.

### Prochaine étape à la reprise : **Étape 2 & Étape 6**

Dossier de travail de départ :
`C:\Users\tahaa\OneDrive\Documentos\9rayya3.0\mlops2.0`

---

## 3. Feuille de route des prochaines commandes

### Étape A : Se placer dans le dossier
```powershell
cd C:\Users\tahaa\OneDrive\Documentos\9rayya3.0\mlops2.0\tp-mlops\fraude-api
```

### Étape B : Construire l'image (Étape 6)
```powershell
docker build -t fraude-api:1.0 .
```
*(Noter le temps d'exécution affiché `[+] Building ...s` pour la question 3)*

### Étape C : Tester le conteneur en local (Étape 7)
```powershell
docker run -d --name fraude -p 8000:8000 fraude-api:1.0
Invoke-RestMethod http://localhost:8000/health
$corps = '{"montant": 1800, "anciennete": 30, "freq_24h": 4, "nuit": 1}'
Invoke-RestMethod -Method Post -Uri http://localhost:8000/predict -ContentType "application/json" -Body $corps
```
*(Résultat attendu : `probabilite = 0.8899`)*

### Étape D : Nettoyer Docker local (Étape 8)
```powershell
docker stop fraude
docker rm fraude
```

### Étape E : Mesure du cache (Étape 9) & Export tar (Étape 10)
Test du cache avec `Dockerfile.mauvais` puis export `fraude-api-1.0.tar`.

### Étape F : Partie Kubernetes avec kind (Étapes 11 à 19)
- Création du cluster : `kind create cluster --name tp-mlops`
- Chargement de l'image : `kind load docker-image fraude-api:1.0 --name tp-mlops`
- Déploiement : `kubectl apply -f k8s/`
- Montée en charge à 4 pods : `kubectl scale deployment fraude-api --replicas=4`
- Test d'auto-réparation : `kubectl delete pod ...`
- Rolling update v2.0 sans coupure : `kubectl set image deployment/fraude-api api=fraude-api:2.0`
- Simulation de panne v2.1 et rollback : `kubectl rollout undo deployment/fraude-api`


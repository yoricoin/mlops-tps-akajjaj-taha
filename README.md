# MLOps — Travaux Pratiques & Projets de Synthèse (AKAJJAJ Taha — 5IASDRG4)

**Étudiant :** AKAJJAJ Taha  
**Filière / Groupe :** 5IASDRG4 — EMSI (École Marocaine des Sciences de l'Ingénieur)  
**Matière :** MLOps — Déploiement d'Applications Intelligentes  

Ce dépôt regroupe l'ensemble des travaux pratiques (TP 1 à TP 11) et des deux projets de synthèse réalisés dans le cadre du module **MLOps**, couvrant tout le cycle de vie d'un modèle de Machine Learning : de la donnée versionnée jusqu'au déploiement sécurisé en conteneur, l'explicabilité et les applications Web & Mobile.

---

## Sommaire des TPs

| Dossier | Thème | Outils & Concepts clés |
| :--- | :--- | :--- |
| [`tp01-a-tp05-pipeline-mlflow-dvc-orange/`](./tp01-a-tp05-pipeline-mlflow-dvc-orange) | **TP 1 à 5** — Pipeline ML, Tracking MLflow, Versionnage DVC & Low-Code | Python, scikit-learn, MLflow, DVC (`dvc.yaml`, `params.yaml`), Orange Data Mining (`.ows`) |
| [`tp06-automl-flaml-h2o/`](./tp06-automl-flaml-h2o) | **TP 6** — AutoML & Déploiement | FLAML, H2O AutoML, comparatif de modèles (`tp6_comparaison.md`) |
| [`tp07-automatisation-prefect-nodered/`](./tp07-automatisation-prefect-nodered) | **TP 7** — Automatisation des workflows MLOps | Prefect (`flow_mlops.py`), Node-RED (`flows.json`), supervision & alertes |
| [`tp08-explicabilite-xai/`](./tp08-explicabilite-xai) | **TP 8** — Explicabilité (XAI) & Audit | SHAP, LIME, PDP/ICE, Fairlearn, Model Card, Orange Explain |
| [`tp09-docker-kubernetes/`](./tp09-docker-kubernetes) | **TP 9** — Conteneurisation Docker & Kubernetes | Docker, Kubernetes (Deployment, Service, HPA, Rolling Update, Rollback) |
| [`tp10-api-rest-securisee/`](./tp10-api-rest-securisee) | **TP 10** — Déploiement & Sécurisation d'une API REST | FastAPI vs Flask, Pydantic, clé API, rate limiting, tests `pytest`, simulations d'attaques |
| [`tp11-web-flask-django-mobile/`](./tp11-web-flask-django-mobile) | **TP 11** — Applications Web & Mobile branchées sur l'API | FastAPI + CORS + Docker, Flask (v1/v2), Django (ORM + Admin), React Native (Expo) & Flutter |
| [`tp-synthese-1-medicaments/`](./tp-synthese-1-medicaments) | **TP Synthèse 1** — Projet Médicaments (CNOPS) | Pipeline complet, MLflow, rapport LaTeX / PDF (`AKAJJAJ_TAHAmlopssynthese.pdf`) |
| [`tp-synthese-2-remboursement/`](./tp-synthese-2-remboursement) | **TP Synthèse 2** — Projet « Remboursement » (de la donnée versionnée au modèle expliqué) | DVC (`donnees-v1`/`v2`), MLflow Registry, FLAML & H2O, Prefect, Node-RED, SHAP/LIME/Fairlearn, Model Card & `compte-rendu.pdf` |
| [`projet-fellah360-hydrotwin/`](./projet-fellah360-hydrotwin) | **Projet Final MLOps** — Fellah360 HydroTwin | Projet complet (cloné depuis `AlaeLahbichi/Fellah360_HydroTwin`) + présentation `Fellah360_HydroTwin.pptx` |

---

## Sécurité & Bonnes Pratiques
Conformément aux exigences MLOps :
- Aucun secret, clé API ou certificat (`.env`, `certs/`, `*.key`, `*.pem`) n'est commité dans ce dépôt.
- Les bases locales (`db.sqlite3`, `mlflow.db`) et dossiers de dépendances (`.venv/`, `node_modules/`, `.dart_tool/`, `build/`) sont exclus via `.gitignore`.
- Chaque projet contient son propre `README.md`, ses scripts de test et son compte-rendu (`COMPTE_RENDU_*.md` / `bilan-*.md` / `.pdf`).

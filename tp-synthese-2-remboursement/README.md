# TP de Synthèse 2 — Projet « Remboursement » : de la donnée versionnée au modèle expliqué

**Étudiant** : Taha Akajjaj (EMSI 5ème Année IIR)  
**Matricule** : `R-2023-000023`  
**Graine $G$** : `23`  
**Médicament personnel** : `COQUELUSEDAL NOURRISSON` (Code : `6118010020063`, Rang 23 parmi les non-remboursés)

---

## Architecture du Dépôt

```
synthese2-2023000023/
├── data/
│   ├── brut/            # Données sources CNOPS versionnées par DVC
│   └── prepare/         # Jeux train/test préparés (9 features)
├── src/
│   ├── preparer.py      # Fonction unique et figée de préparation des données
│   ├── valider.py       # Contrôle de conformité des données (Quality Gate)
│   ├── entrainer.py     # Entraînement du modèle RandomForest
│   ├── evaluer.py       # Évaluation des métriques (F1, Accuracy, Precision, Recall)
│   ├── servir.py        # API FastAPI industrielle (port 8000)
│   ├── automls.py       # Expérimentations FLAML & H2O AutoML
│   └── explicabilite.py # Analyses SHAP, LIME, PDP/ICE, Fairlearn, Substituts
├── flows/
│   └── reentrainement.py # Pipeline d'orchestration Prefect
├── orange/
│   └── medicaments.ows  # Workflow visuel Low-Code Orange Data Mining
├── nodered/
│   └── flows.json       # Pipeline de monitoring Node-RED pour le service
├── reports/
│   ├── figures/         # Graphiques (SHAP, PDP, Permutation, Fairlearn)
│   ├── MODEL_CARD.md    # Fiche modèle détaillée
│   └── COMPTE_RENDU.md  # Rapport complet d'ingénierie MLOps
├── params.yaml          # Paramètres versionnés du pipeline DVC
├── dvc.yaml             # Graphe de dépendances (DAG) DVC
├── .gitignore           # Règles d'exclusion Git
└── README.md            # Ce fichier
```

## Reproduction Rapide

1. **Préparation des données** :
   ```bash
   python src/preparer.py
   ```
2. **Exécution du pipeline DVC** :
   ```bash
   dvc repro
   ```
3. **Démarrage de l'API de prédiction** :
   ```bash
   uvicorn src.servir:app --host 127.0.0.1 --port 8000
   ```
4. **Exécution du flux d'orchestration Prefect** :
   ```bash
   python flows/reentrainement.py
   ```

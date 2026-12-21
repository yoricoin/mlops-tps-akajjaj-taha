# TP 1 — Boîte à Outils MLOps

Projet réalisé dans le cadre du module **Déploiement d'Applications Intelligentes · MLOps**.

## Structure du Projet

```text
tp-mlops/
├── .dvc/                   # Configuration DVC
├── .dvcignore              # Fichiers ignorés par DVC
├── .gitignore              # Fichiers ignorés par Git (.venv, bases, artefacts)
├── data/
│   ├── .gitignore          # Ignore data/transactions.csv pour Git
│   ├── transactions.csv    # Jeu de données généré (suivi par DVC)
│   └── transactions.csv.dvc# Pointeur DVC léger (~100 octets)
├── models/                 # Dossier des modèles
├── src/
│   └── train.py            # Entraînement RandomForest + autologging MLflow
├── donnees.py              # Générateur des transactions synthétiques
├── run_tp1.ps1             # Automatisation PowerShell du TP
├── run_tp1.sh              # Automatisation Bash du TP
├── GUIDE_ET_COMPTE_RENDU.md# Explications détaillées de chaque commande & Réponses aux 5 questions
└── README.md               # Présentation du projet
```

## Démarrage Rapide

### 1. Activer l'environnement
```powershell
.venv\Scripts\Activate.ps1
```

### 2. Démarrer le serveur MLflow
```powershell
mlflow server --host 127.0.0.1 --port 5000 --backend-store-uri sqlite:///mlflow.db --default-artifact-root ./mlartifacts
```

L'interface web est accessible sur Microsoft Edge à l'adresse : **http://127.0.0.1:5000**

### 3. Rejouer le TP en une seule commande
```powershell
.\run_tp1.ps1
```

Consultez le fichier **[GUIDE_ET_COMPTE_RENDU.md](file:///c:/Users/tahaa/OneDrive/Documentos/9rayya3.0/mlops2.0/tp-mlops/GUIDE_ET_COMPTE_RENDU.md)** pour le compte rendu complet et les explications détaillées de chaque commande.

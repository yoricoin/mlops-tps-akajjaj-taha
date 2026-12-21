import os
import sys
import json
import joblib
import pandas as pd
import numpy as np
import mlflow
import mlflow.sklearn
from mlflow.tracking import MlflowClient
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
from sklearn.model_selection import train_test_split
from prefect import flow, task, get_run_logger

# Configuration locale Prefect pour éviter les problèmes de droits
os.environ.setdefault("PREFECT_HOME", os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".prefect")))

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(os.path.join(BASE_DIR, "src"))
from preparer import preparer_donnees

DB_PATH = os.path.join(BASE_DIR, "mlflow.db")
TRACKING_URI = f"sqlite:///{DB_PATH}"


@task(name="valider-donnees", retries=2, retry_delay_seconds=2)
def task_valider_donnees(chemin_fichier: str) -> pd.DataFrame:
    logger = get_run_logger()
    logger.info(f"Validation du fichier : {chemin_fichier}")
    if not os.path.exists(chemin_fichier):
        raise FileNotFoundError(f"Fichier introuvable : {chemin_fichier}")
    df = pd.read_excel(chemin_fichier)
    colonnes_req = ["PPV", "PH", "PRIX_BR", "DOSAGE1", "PRINCEPS_GENERIQUE", "DCI1", "FORME", "TAUX_REMBOURSEMENT"]
    manquantes = [c for c in colonnes_req if c not in df.columns]
    if manquantes:
        raise ValueError(f"Colonnes manquantes : {manquantes}")
    logger.info(f"Données valides : {len(df)} lignes.")
    return df


@task(name="preparer-donnees")
def task_preparer_donnees(df: pd.DataFrame, random_state: int = 23):
    logger = get_run_logger()
    X, y = preparer_donnees(df)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=random_state, stratify=y
    )
    logger.info(f"Split stratifié (G={random_state}) : Train={len(X_train)}, Test={len(X_test)}")
    return X_train, X_test, y_train, y_test


@task(name="entrainer-modele")
def task_entrainer(X_train: pd.DataFrame, y_train: pd.Series, max_depth: int = 12, n_estimators: int = 200, random_state: int = 23):
    logger = get_run_logger()
    logger.info(f"Entraînement RandomForest (n_estimators={n_estimators}, max_depth={max_depth}, G={random_state})")
    clf = RandomForestClassifier(
        n_estimators=n_estimators,
        max_depth=max_depth,
        random_state=random_state,
        n_jobs=-1
    )
    clf.fit(X_train, y_train)
    return clf


@task(name="evaluer-et-porte-qualite")
def task_evaluer(clf, X_test: pd.DataFrame, y_test: pd.Series, seuil_f1: float = 0.65):
    logger = get_run_logger()
    y_pred = clf.predict(X_test)
    metrics = {
        "accuracy": float(accuracy_score(y_test, y_pred)),
        "precision": float(precision_score(y_test, y_pred, zero_division=0)),
        "recall": float(recall_score(y_test, y_pred, zero_division=0)),
        "f1": float(f1_score(y_test, y_pred, zero_division=0)),
    }
    logger.info(f"Métriques : {metrics}")
    if metrics["f1"] < seuil_f1:
        raise ValueError(
            f"PORTE QUALITÉ ÉCHOUÉE : F1={metrics['f1']:.4f} < seuil requis ({seuil_f1}). Promotion bloquée."
        )
    logger.info(f"Porte qualité validée (F1={metrics['f1']:.4f} >= {seuil_f1}).")
    return metrics


@task(name="porte-explicabilite")
def task_porte_explicabilite(clf, feature_names: list, max_importance: float = 0.60):
    """
    Porte qualité d'explicabilité (Phase F13) :
    Vérifie qu'aucune variable unique ne concentre plus de 60% de l'importance totale
    (détection de fuite de données comme une colonne 'decision_cnops').
    """
    logger = get_run_logger()
    importances = dict(zip(feature_names, clf.feature_importances_))
    top_feat = max(importances, key=importances.get)
    top_val = float(importances[top_feat])
    logger.info(f"Variable la plus importante : {top_feat} ({top_val:.4f})")
    if top_val > max_importance:
        raise ValueError(
            f"ALERTE FUITE DE DONNÉES (PORTE EXPLICABILITÉ) : '{top_feat}' concentre {top_val*100:.1f}% "
            f"de l'importance (> seuil {max_importance*100:.0f}%). Modèle rejeté."
        )
    logger.info("Porte d'explicabilité validée : aucune dominance anormale détectée.")
    return importances


@task(name="promouvoir-staging")
def task_promouvoir_staging(clf, metrics: dict, max_depth: int):
    logger = get_run_logger()
    mlflow.set_tracking_uri(TRACKING_URI)
    mlflow.set_experiment("medicaments-2023000023")
    client = MlflowClient()

    with mlflow.start_run(run_name=f"Prefect_Retrain_depth_{max_depth}") as run:
        mlflow.log_param("orchestrator", "Prefect")
        mlflow.log_param("max_depth", max_depth)
        mlflow.log_metrics(metrics)
        mlflow.sklearn.log_model(clf, "model", serialization_format="cloudpickle")
        run_id = run.info.run_id

    reg = mlflow.register_model(f"runs:/{run_id}/model", "remboursement-rf")
    client.set_registered_model_alias("remboursement-rf", "staging", reg.version)
    logger.info(f"Modèle promu : remboursement-rf version {reg.version} -> alias 'staging'.")
    return reg.version


@flow(name="reentrainement-medicaments")
def reentrainement_medicaments(
    chemin_fichier: str = os.path.join(BASE_DIR, "data", "brut", "ref-des-medicaments-cnops-2014.xlsx"),
    max_depth: int = 12,
    seuil_f1: float = 0.65,
    check_explicabilite: bool = True
):
    df = task_valider_donnees(chemin_fichier)
    X_train, X_test, y_train, y_test = task_preparer_donnees(df, random_state=23)
    clf = task_entrainer(X_train, y_train, max_depth=max_depth, random_state=23)
    metrics = task_evaluer(clf, X_test, y_test, seuil_f1=seuil_f1)
    if check_explicabilite:
        task_porte_explicabilite(clf, list(X_train.columns))
    version = task_promouvoir_staging(clf, metrics, max_depth=max_depth)
    return {"status": "PROMU_STAGING", "version": version, "metrics": metrics}


if __name__ == "__main__":
    # Exemple de déploiement planifié mensuel (le 1er de chaque mois à 03h15) :
    # reentrainement_medicaments.serve(name="reentrainement-mensuel", cron="15 3 1 * *")
    res = reentrainement_medicaments()
    print("Résultat du flow :", json.dumps(res, indent=2))

"""Pipeline MLOps - Projet Médicaments."""

import sys
import json
from pathlib import Path
import yaml
import joblib
import pandas as pd
import numpy as np

if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

sys.path.insert(0, str(Path("src").resolve()))
from prepare import run_preparation
from train import run_training
from evaluate import run_evaluation

import mlflow
import mlflow.sklearn
from mlflow.models.signature import infer_signature


def main():
    mlflow_uri = "http://127.0.0.1:5000"
    mlflow.set_tracking_uri(mlflow_uri)

    active_run = mlflow.active_run()
    if active_run is None:
        experiment_name = "medicaments-pipeline"
        mlflow.set_experiment(experiment_name)

    params_file = Path("params.yaml")
    if not params_file.exists():
        print("Erreur : params.yaml est introuvable.")
        sys.exit(1)

    with open(params_file, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    algo_name = config["selected_algorithm"]
    seuil_f1 = float(config["validation"]["seuil_f1"])

    print("=" * 60)
    print(f"Pipeline MLOps | Algorithme: {algo_name} | Seuil F1: {seuil_f1}")
    print("=" * 60)

    parent_run_name = f"Pipeline_{algo_name}"
    
    if active_run is not None:
        run_ctx = mlflow.start_run(run_id=active_run.info.run_id)
    else:
        run_ctx = mlflow.start_run(run_name=parent_run_name)

    with run_ctx as parent_run:
        mlflow.set_tag("project", "projet-medicaments")
        mlflow.set_tag("stage", "pipeline")
        mlflow.set_tag("algorithm", algo_name)
        mlflow.log_param("selected_algorithm", algo_name)
        mlflow.log_param("seuil_f1_requis", seuil_f1)

        print("\nÉtape 1 : Préparation des données...")
        with mlflow.start_run(run_name="01_prepare", nested=True):
            n_train, n_test = run_preparation()

        print("\nÉtape 2 : Entraînement du modèle...")
        with mlflow.start_run(run_name="02_train", nested=True):
            model_file = run_training()

        print("\nÉtape 3 : Évaluation du modèle...")
        with mlflow.start_run(run_name="03_evaluate", nested=True):
            metrics = run_evaluation()

        mlflow.log_metrics(metrics)
        confusion_matrix_path = "reports/confusion_matrix.png"
        if Path(confusion_matrix_path).exists():
            mlflow.log_artifact(confusion_matrix_path, artifact_path="reports")

        metrics_json_path = "reports/metrics.json"
        if Path(metrics_json_path).exists():
            mlflow.log_artifact(metrics_json_path, artifact_path="reports")

        f1_obtenu = metrics["f1_score"]
        print("\nValidation du modèle :")
        print(f"F1 obtenu : {f1_obtenu:.4f} | Seuil requis : {seuil_f1:.4f}")

        trusted_skops = [
            'sklearn.metrics._dist_metrics.EuclideanDistance64',
            'sklearn.neighbors._kd_tree.KDTree',
            'sklearn.tree._tree.Tree',
            'sklearn.ensemble._hist_gradient_boosting.predictor.TreePredictor'
        ]

        if f1_obtenu >= seuil_f1:
            print("Verdict : Modèle accepté (F1 >= seuil).")
            mlflow.set_tag("validation_status", "ACCEPTED")
            mlflow.set_tag("decision", f"F1 {f1_obtenu:.4f} >= {seuil_f1:.4f}")

            model = joblib.load(model_file)
            test_df = pd.read_csv("data/prepare/test.csv")
            X_sample = test_df.drop(columns=["cible"]).astype(np.float64).head(5)
            preds_sample = model.predict(X_sample).astype(np.int64)
            signature = infer_signature(X_sample, preds_sample)

            print("Enregistrement du modèle dans le Model Registry ('medicament-generique')...")
            mlflow.sklearn.log_model(
                sk_model=model,
                artifact_path="model",
                signature=signature,
                registered_model_name="medicament-generique",
                skops_trusted_types=trusted_skops
            )
            print("Modèle enregistré avec succès.")
            print("=" * 60)
            sys.exit(0)
        else:
            print(f"Verdict : Modèle refusé (F1 {f1_obtenu:.4f} < seuil {seuil_f1:.4f}).")
            mlflow.set_tag("validation_status", "REJECTED")
            mlflow.set_tag("decision", f"F1 {f1_obtenu:.4f} < {seuil_f1:.4f}")
            print("Arrêt du pipeline avec code d'erreur.")
            print("=" * 60)
            sys.exit(1)


if __name__ == "__main__":
    main()


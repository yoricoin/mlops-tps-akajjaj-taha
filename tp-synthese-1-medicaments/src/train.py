"""Entraînement du modèle."""

import sys
import time
from pathlib import Path
import yaml
import joblib
import pandas as pd
import numpy as np

if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier

import mlflow
import mlflow.sklearn


def run_training():
    print("Entraînement du modèle...")

    with open("params.yaml", "r", encoding="utf-8") as f:
        params = yaml.safe_load(f)

    algo_name = params["selected_algorithm"]
    algo_config = params["algorithms"][algo_name]

    print(f"Algorithme : {algo_name}")

    train_path = Path("data/prepare/train.csv")
    if not train_path.exists():
        print(f"Erreur : {train_path} introuvable.")
        sys.exit(1)

    train_df = pd.read_csv(train_path)
    X_train = train_df.drop(columns=["cible"]).astype(np.float64)
    y_train = train_df["cible"].astype(np.int64)

    if algo_name == "HistGradientBoosting":
        model = HistGradientBoostingClassifier(
            max_iter=int(algo_config["max_iter"]),
            learning_rate=float(algo_config["learning_rate"]),
            max_depth=int(algo_config["max_depth"]),
            random_state=int(algo_config["random_state"])
        )
    elif algo_name == "LogisticRegression":
        model = Pipeline([
            ("scaler", StandardScaler()),
            ("classifier", LogisticRegression(
                max_iter=int(algo_config["max_iter"]),
                C=float(algo_config["C"]),
                solver=str(algo_config["solver"]),
                random_state=int(algo_config["random_state"])
            ))
        ])
    else:
        raise ValueError(f"Algorithme non supporté : {algo_name}")

    start_time = time.time()
    model.fit(X_train, y_train)
    duration = time.time() - start_time
    print(f"Entraînement terminé en {duration:.3f} s")

    models_dir = Path("models")
    models_dir.mkdir(parents=True, exist_ok=True)
    model_file = models_dir / "model.joblib"
    joblib.dump(model, model_file)
    print(f"Modèle sauvegardé dans {model_file}")

    if mlflow.active_run():
        mlflow.log_param("selected_algorithm", algo_name)
        mlflow.log_param("train_samples", len(X_train))
        mlflow.log_param("num_features", X_train.shape[1])
        for k, v in algo_config.items():
            mlflow.log_param(f"model__{k}", v)
        mlflow.log_metric("train_duration_sec", duration)

    return model_file


if __name__ == "__main__":
    run_training()


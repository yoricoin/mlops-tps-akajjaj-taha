"""Préparation et découpage des données."""

import sys
from pathlib import Path
import yaml
import pandas as pd
from sklearn.model_selection import train_test_split

if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

sys.path.insert(0, str(Path(__file__).parent))
from data_prep import prepare_dataset
import mlflow


def run_preparation():
    print("Préparation des données...")

    with open("params.yaml", "r", encoding="utf-8") as f:
        params = yaml.safe_load(f)

    test_size = float(params["split"]["test_size"])
    random_state = int(params["split"]["random_state"])

    raw_path = Path("data/brut/ref-des-medicaments-cnops-2014.xlsx")
    X, y = prepare_dataset(raw_path)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state
    )

    train_df = X_train.copy()
    train_df["cible"] = y_train

    test_df = X_test.copy()
    test_df["cible"] = y_test

    prepare_dir = Path("data/prepare")
    prepare_dir.mkdir(parents=True, exist_ok=True)

    train_path = prepare_dir / "train.csv"
    test_path = prepare_dir / "test.csv"

    train_df.to_csv(train_path, index=False)
    test_df.to_csv(test_path, index=False)

    n_train = len(train_df)
    n_test = len(test_df)

    print(f"Jeu d'entraînement : {n_train} lignes | Jeu de test : {n_test} lignes")
    print(f"Fichiers enregistrés dans data/prepare/")

    if mlflow.active_run():
        mlflow.log_param("test_size", test_size)
        mlflow.log_param("random_state", random_state)
        mlflow.log_param("n_train_samples", n_train)
        mlflow.log_param("n_test_samples", n_test)
        mlflow.log_artifact(str(train_path), artifact_path="data")
        mlflow.log_artifact(str(test_path), artifact_path="data")

    return n_train, n_test


if __name__ == "__main__":
    run_preparation()


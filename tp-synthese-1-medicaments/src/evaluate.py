"""Évaluation du modèle."""

import sys
import json
from pathlib import Path
import joblib
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

from sklearn.metrics import (
    f1_score,
    precision_score,
    recall_score,
    accuracy_score,
    confusion_matrix,
    ConfusionMatrixDisplay
)
import mlflow


def run_evaluation():
    print("Évaluation du modèle...")

    model_path = Path("models/model.joblib")
    test_path = Path("data/prepare/test.csv")

    if not model_path.exists() or not test_path.exists():
        print("Erreur : Modèle ou jeu de test manquant.")
        sys.exit(1)

    model = joblib.load(model_path)
    test_df = pd.read_csv(test_path)
    X_test = test_df.drop(columns=["cible"]).astype(np.float64)
    y_test = test_df["cible"].astype(np.int64)

    preds = model.predict(X_test)

    # Métriques sur la classe 1 (Générique)
    f1 = float(f1_score(y_test, preds, pos_label=1))
    precision = float(precision_score(y_test, preds, pos_label=1))
    recall = float(recall_score(y_test, preds, pos_label=1))
    accuracy = float(accuracy_score(y_test, preds))

    metrics = {
        "f1_score": round(f1, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "accuracy": round(accuracy, 4)
    }

    print("Métriques de test :")
    print(f"  - F1-Score  : {f1:.4f}")
    print(f"  - Précision : {precision:.4f}")
    print(f"  - Rappel    : {recall:.4f}")
    print(f"  - Accuracy  : {accuracy:.4f}")

    reports_dir = Path("reports")
    reports_dir.mkdir(parents=True, exist_ok=True)
    metrics_path = reports_dir / "metrics.json"
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=4)

    # Matrice de confusion
    cm = confusion_matrix(y_test, preds)
    disp = ConfusionMatrixDisplay(
        confusion_matrix=cm,
        display_labels=["Princeps (0)", "Générique (1)"]
    )
    fig, ax = plt.subplots(figsize=(6, 5))
    disp.plot(cmap="Blues", ax=ax, values_format="d")
    plt.title("Matrice de Confusion")
    plt.tight_layout()

    cm_path = reports_dir / "confusion_matrix.png"
    plt.savefig(cm_path, dpi=150)
    plt.close()

    if mlflow.active_run():
        mlflow.log_metrics(metrics)
        mlflow.log_artifact(str(metrics_path), artifact_path="reports")
        mlflow.log_artifact(str(cm_path), artifact_path="reports")

    return metrics


if __name__ == "__main__":
    run_evaluation()


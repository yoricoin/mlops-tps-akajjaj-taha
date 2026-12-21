"""Comparaison de différents algorithmes de classification avec MLflow."""

import sys
import time
from pathlib import Path
import pandas as pd
import numpy as np

if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

import mlflow
import mlflow.sklearn
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.metrics import f1_score, precision_score, recall_score

from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import HistGradientBoostingClassifier

from data_prep import prepare_dataset


def run_model_comparison():
    mlflow_uri = "http://127.0.0.1:5000"
    mlflow.set_tracking_uri(mlflow_uri)
    experiment_name = "medicaments-exploration"
    mlflow.set_experiment(experiment_name)

    print("=" * 75)
    print("Comparaison des modèles dans MLflow")
    print(f"Tracking URI : {mlflow_uri}")
    print(f"Expérience   : {experiment_name}")
    print("=" * 75)

    data_path = Path("data/brut/ref-des-medicaments-cnops-2014.xlsx")
    X, y = prepare_dataset(data_path)

    # Découpage train / test
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42
    )
    print(f"Jeu d'entraînement : {X_train.shape[0]} lignes | Jeu de test : {X_test.shape[0]} lignes")
    print(f"Nombre de variables : {X_train.shape[1]}")
    print("-" * 75)

    # Définition des modèles à tester
    candidats = [
        {
            "name": "01_Regression_Logistique",
            "algo_name": "LogisticRegression",
            "family": "Modele_Lineaire",
            "needs_scaling": True,
            "params": {"max_iter": 1000, "C": 1.0, "solver": "lbfgs"},
            "model": Pipeline([
                ("scaler", StandardScaler()),
                ("classifier", LogisticRegression(max_iter=1000, C=1.0, solver="lbfgs", random_state=42))
            ])
        },
        {
            "name": "02_K_Plus_Proches_Voisins",
            "algo_name": "KNeighborsClassifier",
            "family": "Plus_Proches_Voisins",
            "needs_scaling": True,
            "params": {"n_neighbors": 5, "weights": "uniform"},
            "model": Pipeline([
                ("scaler", StandardScaler()),
                ("classifier", KNeighborsClassifier(n_neighbors=5, weights="uniform"))
            ])
        },
        {
            "name": "03_Arbre_Decision",
            "algo_name": "DecisionTreeClassifier",
            "family": "Arbre_de_Decision",
            "needs_scaling": False,
            "params": {"max_depth": 6, "criterion": "gini"},
            "model": DecisionTreeClassifier(max_depth=6, criterion="gini", random_state=42)
        },
        {
            "name": "04_Hist_Gradient_Boosting",
            "algo_name": "HistGradientBoostingClassifier",
            "family": "Boosting_de_Gradient",
            "needs_scaling": False,
            "params": {"max_iter": 100, "learning_rate": 0.1, "max_depth": 6},
            "model": HistGradientBoostingClassifier(max_iter=100, learning_rate=0.1, max_depth=6, random_state=42)
        }
    ]

    resultats = []

    for cand in candidats:
        run_name = cand["name"]
        print(f"Entraînement de : {run_name} ({cand['family']})...")

        with mlflow.start_run(run_name=run_name):
            # Tags
            mlflow.set_tag("dataset", "ref-des-medicaments-cnops-2014")
            mlflow.set_tag("source", "Open Data Maroc - CNOPS")
            mlflow.set_tag("famille_algorithme", cand["family"])
            mlflow.set_tag("scaling_applique", str(cand["needs_scaling"]))

            # Paramètres
            mlflow.log_param("algorithm", cand["algo_name"])
            mlflow.log_param("num_features", X_train.shape[1])
            mlflow.log_param("test_split_ratio", 0.25)
            mlflow.log_param("random_state", 42)
            for p_name, p_val in cand["params"].items():
                mlflow.log_param(p_name, p_val)

            start_time = time.time()
            cand["model"].fit(X_train, y_train)
            train_duration = time.time() - start_time

            preds = cand["model"].predict(X_test)
            f1 = float(f1_score(y_test, preds, pos_label=1))
            precision = float(precision_score(y_test, preds, pos_label=1))
            recall = float(recall_score(y_test, preds, pos_label=1))

            mlflow.log_metric("f1_score", f1)
            mlflow.log_metric("precision", precision)
            mlflow.log_metric("recall", recall)
            mlflow.log_metric("train_duration_sec", train_duration)

            # Types autorisés pour la sérialisation skops
            trusted = [
                'sklearn.metrics._dist_metrics.EuclideanDistance64',
                'sklearn.neighbors._kd_tree.KDTree',
                'sklearn.tree._tree.Tree',
                'sklearn.ensemble._hist_gradient_boosting.predictor.TreePredictor'
            ]
            mlflow.sklearn.log_model(
                cand["model"],
                artifact_path="model",
                skops_trusted_types=trusted
            )

            statut = "VALIDE (>= 0.75)" if f1 >= 0.75 else "REFUSE (< 0.75)"
            print(f"  -> F1: {f1:.4f} | Précision: {precision:.4f} | Rappel: {recall:.4f} | Durée: {train_duration:.3f}s | {statut}")

            resultats.append({
                "Run": run_name,
                "Famille": cand["family"],
                "F1-Score": f1,
                "Précision": precision,
                "Rappel": recall,
                "Durée (s)": round(train_duration, 4),
                "Statut": statut
            })

    print("\n" + "=" * 75)
    print("Tableau récapitulatif des résultats :")
    print("=" * 75)
    df_res = pd.DataFrame(resultats)
    print(df_res.to_string(index=False))
    print("=" * 75)


if __name__ == "__main__":
    run_model_comparison()

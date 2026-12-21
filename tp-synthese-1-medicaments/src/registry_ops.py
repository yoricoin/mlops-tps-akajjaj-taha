"""Gestion du Registre de Modèles MLflow."""

import sys
from pathlib import Path
import pandas as pd
import numpy as np

if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

import mlflow
from mlflow.tracking import MlflowClient


def manage_registry():
    mlflow_uri = "http://127.0.0.1:5000"
    mlflow.set_tracking_uri(mlflow_uri)
    client = MlflowClient()

    model_name = "medicament-generique"

    print("=" * 70)
    print("Gestion du Registre de Modèles MLflow")
    print(f"Modèle : {model_name}")
    print("=" * 70)

    # Consultation des versions disponibles
    versions = client.search_model_versions(f"name = '{model_name}'")
    if not versions:
        print(f"Erreur : Aucun modèle nommé '{model_name}' dans le registre.")
        sys.exit(1)

    print(f"\nVersions disponibles ({len(versions)}) :")
    for v in versions:
        run = client.get_run(v.run_id)
        f1 = run.data.metrics.get("f1_score", "N/A")
        algo = run.data.params.get("selected_algorithm", "N/A")
        aliases = v.aliases
        print(f"  - Version {v.version} | Algo: {algo} | F1: {f1} | Alias: {aliases} | Statut: {v.status}")

    # Assignation des alias production et staging
    all_v_nums = sorted([int(v.version) for v in versions])
    v_prod = str(all_v_nums[-1])
    v_staging = str(all_v_nums[0] if len(all_v_nums) > 1 else all_v_nums[-1])

    print("\nAttribution des alias :")
    client.set_registered_model_alias(model_name, "production", v_prod)
    print(f"  -> 'production' -> Version {v_prod}")

    if len(all_v_nums) > 1:
        client.set_registered_model_alias(model_name, "staging", v_staging)
        print(f"  -> 'staging' -> Version {v_staging}")

    description_texte = f"Modèle en production (HistGradientBoosting, Version {v_prod}) - F1 > 0.75"
    client.update_model_version(
        name=model_name,
        version=v_prod,
        description=description_texte
    )

    # Chargement par alias
    print("\nChargement du modèle via alias 'production' :")
    prod_uri = f"models:/{model_name}@production"
    loaded_model = mlflow.pyfunc.load_model(prod_uri)

    test_df = pd.read_csv("data/prepare/test.csv")
    sample = test_df.drop(columns=["cible"]).astype(np.float64).head(1)
    true_label = test_df["cible"].iloc[0]

    pred = loaded_model.predict(sample)
    label_str = "Générique (1)" if pred[0] == 1 else "Princeps (0)"
    print(f"  Exemple de test : prédiction={pred[0]} ({label_str}), vraie classe={true_label}")

    # Promotion et Rollback
    if len(all_v_nums) > 1 and v_prod != v_staging:
        print("\nTest de promotion et retour arrière (rollback) :")
        
        # Promotion
        client.set_registered_model_alias(model_name, "production", v_staging)
        model_promoted = mlflow.pyfunc.load_model(f"models:/{model_name}@production")
        pred_promoted = model_promoted.predict(sample)
        print(f"  -> Promotion vers Version {v_staging} validée (pred={pred_promoted[0]}).")

        # Rollback
        client.set_registered_model_alias(model_name, "production", v_prod)
        model_rollback = mlflow.pyfunc.load_model(f"models:/{model_name}@production")
        pred_rollback = model_rollback.predict(sample)
        print(f"  -> Rollback vers Version {v_prod} validé (pred={pred_rollback[0]}).")
    
    print("\n" + "=" * 70)


if __name__ == "__main__":
    manage_registry()


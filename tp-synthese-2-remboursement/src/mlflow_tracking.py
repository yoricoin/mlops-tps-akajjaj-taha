import os
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
import mlflow
import mlflow.sklearn
from mlflow.tracking import MlflowClient
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix, ConfusionMatrixDisplay
from sklearn.model_selection import train_test_split

sys.path.append(os.path.join(os.path.dirname(__file__)))
from preparer import preparer_donnees

# Configuration MLflow
DB_PATH = os.path.abspath("mlflow.db")
TRACKING_URI = f"sqlite:///{DB_PATH}"
mlflow.set_tracking_uri(TRACKING_URI)
EXPERIMENT_NAME = "medicaments-2023000023"
mlflow.set_experiment(EXPERIMENT_NAME)
client = MlflowClient()

os.makedirs("reports/figures", exist_ok=True)

def plot_confusion_matrix(y_true, y_pred, title, filepath):
    cm = confusion_matrix(y_true, y_pred)
    disp = ConfusionMatrixDisplay(confusion_matrix=cm, display_labels=["Remboursé (0)", "Non-remb (1)"])
    fig, ax = plt.subplots(figsize=(6, 5))
    disp.plot(ax=ax, cmap="Blues", values_format="d")
    plt.title(title)
    plt.tight_layout()
    plt.savefig(filepath, dpi=150)
    plt.close()

def log_experiment_models():
    print(f"=== C1: Entraînement et Logging des modèles sur {EXPERIMENT_NAME} ===")
    
    # Charger les données v1
    # On lit le fichier original pour v1
    # Pour garantir la cohérence v1:
    raw_v1_df = pd.read_excel(r"C:\Users\tahaa\OneDrive\Documentos\9rayya3.0\mlops2.0\tpsynthese\ref-des-medicaments-cnops-2014 2.xlsx")
    X_v1, y_v1 = preparer_donnees(raw_v1_df)
    X_tr_v1, X_te_v1, y_tr_v1, y_te_v1 = train_test_split(X_v1, y_v1, test_size=0.25, random_state=23, stratify=y_v1)

    # 1. LogisticRegression (Baseline)
    with mlflow.start_run(run_name="LogisticRegression_Baseline") as run:
        lr = LogisticRegression(max_iter=1000, random_state=23)
        lr.fit(X_tr_v1, y_tr_v1)
        y_pred = lr.predict(X_te_v1)
        
        acc = accuracy_score(y_te_v1, y_pred)
        prec = precision_score(y_te_v1, y_pred, zero_division=0)
        rec = recall_score(y_te_v1, y_pred, zero_division=0)
        f1 = f1_score(y_te_v1, y_pred, zero_division=0)
        
        mlflow.log_param("model_type", "LogisticRegression")
        mlflow.log_param("max_iter", 1000)
        mlflow.log_param("random_state", 23)
        mlflow.log_param("data_version", "v1")
        
        mlflow.log_metrics({"accuracy": acc, "precision": prec, "recall": rec, "f1": f1})
        cm_path = "reports/figures/cm_logreg.png"
        plot_confusion_matrix(y_te_v1, y_pred, "Matrice de Confusion - Logistic Regression", cm_path)
        mlflow.log_artifact(cm_path)
        mlflow.sklearn.log_model(lr, "model", serialization_format="cloudpickle")
        print(f"LogReg -> Acc: {acc:.4f}, Prec: {prec:.4f}, Rec: {rec:.4f}, F1: {f1:.4f}")

    # 2. RF depth 8, 12, 16 sur données v1
    run_ids = {}
    for depth in [8, 12, 16]:
        with mlflow.start_run(run_name=f"RandomForest_depth_{depth}") as run:
            rf = RandomForestClassifier(n_estimators=200, max_depth=depth, random_state=23, n_jobs=-1)
            rf.fit(X_tr_v1, y_tr_v1)
            y_pred = rf.predict(X_te_v1)
            
            acc = accuracy_score(y_te_v1, y_pred)
            prec = precision_score(y_te_v1, y_pred, zero_division=0)
            rec = recall_score(y_te_v1, y_pred, zero_division=0)
            f1 = f1_score(y_te_v1, y_pred, zero_division=0)
            
            mlflow.log_param("model_type", "RandomForest")
            mlflow.log_param("n_estimators", 200)
            mlflow.log_param("max_depth", depth)
            mlflow.log_param("random_state", 23)
            mlflow.log_param("data_version", "v1")
            
            mlflow.log_metrics({"accuracy": acc, "precision": prec, "recall": rec, "f1": f1})
            cm_path = f"reports/figures/cm_rf_depth_{depth}.png"
            plot_confusion_matrix(y_te_v1, y_pred, f"Matrice de Confusion - RF depth {depth}", cm_path)
            mlflow.log_artifact(cm_path)
            mlflow.sklearn.log_model(rf, "model", serialization_format="cloudpickle")
            run_ids[f"v1_depth_{depth}"] = run.info.run_id
            print(f"RF depth {depth} (v1) -> Acc: {acc:.4f}, Prec: {prec:.4f}, Rec: {rec:.4f}, F1: {f1:.4f}")

    # C2: Enregistrement du modèle remboursement-rf
    # Version 1 : RF depth 12 entraîné sur v1
    model_name = "remboursement-rf"
    v1_uri = f"runs:/{run_ids['v1_depth_12']}/model"
    reg_v1 = mlflow.register_model(v1_uri, model_name)
    print(f"Modèle enregistré v1 (données v1): {reg_v1.name} version {reg_v1.version}")

    # Version 2 : RF depth 12 entraîné sur données v2 (PPV > 0)
    raw_v2_df = raw_v1_df[pd.to_numeric(raw_v1_df['PPV'], errors='coerce').fillna(0) > 0]
    X_v2, y_v2 = preparer_donnees(raw_v2_df)
    X_tr_v2, X_te_v2, y_tr_v2, y_te_v2 = train_test_split(X_v2, y_v2, test_size=0.25, random_state=23, stratify=y_v2)

    with mlflow.start_run(run_name="RandomForest_v2_clean") as run_v2:
        rf_v2 = RandomForestClassifier(n_estimators=200, max_depth=12, random_state=23, n_jobs=-1)
        rf_v2.fit(X_tr_v2, y_tr_v2)
        y_pred_v2 = rf_v2.predict(X_te_v2)
        
        acc = accuracy_score(y_te_v2, y_pred_v2)
        prec = precision_score(y_te_v2, y_pred_v2, zero_division=0)
        rec = recall_score(y_te_v2, y_pred_v2, zero_division=0)
        f1 = f1_score(y_te_v2, y_pred_v2, zero_division=0)
        
        mlflow.log_param("model_type", "RandomForest")
        mlflow.log_param("n_estimators", 200)
        mlflow.log_param("max_depth", 12)
        mlflow.log_param("random_state", 23)
        mlflow.log_param("data_version", "v2_clean")
        
        mlflow.log_metrics({"accuracy": acc, "precision": prec, "recall": rec, "f1": f1})
        cm_path = "reports/figures/cm_rf_v2_clean.png"
        plot_confusion_matrix(y_te_v2, y_pred_v2, "Matrice de Confusion - RF v2 Nettoyée", cm_path)
        mlflow.log_artifact(cm_path)
        mlflow.sklearn.log_model(rf_v2, "model", serialization_format="cloudpickle")
        print(f"RF depth 12 (v2 nettoyée) -> Acc: {acc:.4f}, Prec: {prec:.4f}, Rec: {rec:.4f}, F1: {f1:.4f}")
        
    v2_uri = f"runs:/{run_v2.info.run_id}/model"
    reg_v2 = mlflow.register_model(v2_uri, model_name)
    print(f"Modèle enregistré v2 (données v2): {reg_v2.name} version {reg_v2.version}")

    # Attribution des alias:
    # v2 -> production
    # v1 -> staging
    client.set_registered_model_alias(model_name, "production", reg_v2.version)
    client.set_registered_model_alias(model_name, "staging", reg_v1.version)
    print(f"Alias assignés: {model_name}@production -> version {reg_v2.version}, @staging -> version {reg_v1.version}")

    # C3: Requête sur le modèle en production pour le médicament personnel (G=23)
    prod_model_uri = f"models:/{model_name}@production"
    model_prod = mlflow.sklearn.load_model(prod_model_uri)
    
    # Features 9D pour COQUELUSEDAL NOURRISSON (Code 6118010020063)
    med_features = pd.DataFrame([{
        'ppv': 11.4,
        'ph': 7.5,
        'prix_br': 11.4,
        'ecart_br': 0.0,
        'dosage': 0.0,
        'generique': 0,
        'nb_meme_dci': 5,
        'injectable': 0,
        'comprime': 0
    }])
    
    proba_non_remb = float(model_prod.predict_proba(med_features)[0, 1])
    pred_class = int(model_prod.predict(med_features)[0])
    print(f"\n=== C3: Prédiction Médicament Personnel (COQUELUSEDAL NOURRISSON) ===")
    print(f"Probabilité prédite de non-remboursement : {proba_non_remb:.4f} ({proba_non_remb*100:.2f}%)")
    print(f"Classe prédite : {pred_class} ({'NON REMBOURSÉ' if pred_class == 1 else 'REMBOURSÉ'})")
    print(f"Réalité terrain dans la base CNOPS : 1 (NON REMBOURSÉ, TAUX=0%)")
    print(f"Conformité avec la réalité : {'CONFORME' if pred_class == 1 else 'NON CONFORME'}")

    # C4: Test Rollback vers v1
    print("\n=== C4: Scénario de Rollback vers v1 ===")
    client.set_registered_model_alias(model_name, "production", reg_v1.version)
    print(f"Rollback effectué : Alias {model_name}@production pointe désormais sur version {reg_v1.version}")
    
    model_rollback = mlflow.sklearn.load_model(prod_model_uri)
    proba_rollback = float(model_rollback.predict_proba(med_features)[0, 1])
    print(f"Vérification post-rollback (chargement @production) : proba={proba_rollback:.4f} (depuis version {reg_v1.version})")
    
    # Rétablir v2 en production pour le service
    client.set_registered_model_alias(model_name, "production", reg_v2.version)
    print(f"Rétablissement pour le service : {model_name}@production -> version {reg_v2.version}")

if __name__ == "__main__":
    log_experiment_models()

import os
import sys
import time
import json
import joblib
import pandas as pd
import numpy as np
import mlflow
import mlflow.sklearn
from mlflow.tracking import MlflowClient
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
from flaml import AutoML

# Configuration MLflow
DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "mlflow.db"))
TRACKING_URI = f"sqlite:///{DB_PATH}"
mlflow.set_tracking_uri(TRACKING_URI)
mlflow.set_experiment("medicaments-2023000023")
client = MlflowClient()

def run_flaml_experiments(X_train, y_train, X_test, y_test):
    results = {}
    
    for budget in [60, 120]:
        print(f"\n--- FLAML AutoML (Budget: {budget}s) ---")
        automl = AutoML()
        settings = {
            "time_budget": budget,
            "metric": "f1",
            "task": "classification",
            "seed": 23,
            "verbose": 0
        }
        t0 = time.time()
        automl.fit(X_train=X_train, y_train=y_train, **settings)
        elapsed = time.time() - t0
        
        best_algo = automl.best_estimator
        best_model = automl.model.estimator
        y_pred = automl.predict(X_test)
        
        acc = accuracy_score(y_test, y_pred)
        prec = precision_score(y_test, y_pred, zero_division=0)
        rec = recall_score(y_test, y_pred, zero_division=0)
        f1 = f1_score(y_test, y_pred, zero_division=0)
        
        # Save model to disk to check size
        model_path = f"models/flaml_best_{budget}s.joblib"
        os.makedirs("models", exist_ok=True)
        joblib.dump(best_model, model_path)
        size_mb = os.path.getsize(model_path) / (1024 * 1024)
        
        print(f"Meilleur estimateur FLAML ({budget}s) : {best_algo}")
        print(f"F1 Test: {f1:.4f}, Acc: {acc:.4f}, Prec: {prec:.4f}, Rec: {rec:.4f}, Taille: {size_mb:.2f} Mo")
        
        results[f"flaml_{budget}s"] = {
            "algo": best_algo,
            "time_elapsed": elapsed,
            "accuracy": acc,
            "precision": prec,
            "recall": rec,
            "f1": f1,
            "size_mb": size_mb,
            "model": best_model,
            "model_path": model_path
        }
        
    return results

def run_h2o_experiments(train_df, test_df):
    print("\n--- H2O AutoML (max_models=10, exclude DeepLearning) ---")
    import h2o
    from h2o.automl import H2OAutoML
    
    # Initialize H2O
    h2o.init(nthreads=-1, max_mem_size="2G", verbose=False)
    
    h2o_train = h2o.H2OFrame(train_df)
    h2o_test = h2o.H2OFrame(test_df)
    
    features = [
        "ppv", "ph", "prix_br", "ecart_br", "dosage",
        "generique", "nb_meme_dci", "injectable", "comprime"
    ]
    target = "non_rembourse"
    
    # Make target categorical in H2O for classification
    h2o_train[target] = h2o_train[target].asfactor()
    h2o_test[target] = h2o_test[target].asfactor()
    
    t0 = time.time()
    aml = H2OAutoML(
        max_models=10,
        exclude_algos=["DeepLearning"],
        seed=23,
        sort_metric="logloss",
        project_name="medicaments_h2o"
    )
    aml.train(x=features, y=target, training_frame=h2o_train)
    elapsed = time.time() - t0
    
    lb = aml.leaderboard.as_data_frame()
    print("Leaderboard H2O (Top 5) :")
    print(lb.head(5)[["model_id", "auc", "logloss"]])
    
    # Predict on test
    preds = aml.leader.predict(h2o_test).as_data_frame()
    y_pred_h2o = preds["predict"].astype(int).values
    y_test_arr = test_df[target].values
    
    acc = accuracy_score(y_test_arr, y_pred_h2o)
    prec = precision_score(y_test_arr, y_pred_h2o, zero_division=0)
    rec = recall_score(y_test_arr, y_pred_h2o, zero_division=0)
    f1 = f1_score(y_test_arr, y_pred_h2o, zero_division=0)
    
    best_algo = lb.iloc[0]["model_id"]
    print(f"Meilleur modèle H2O : {best_algo}")
    print(f"H2O Test F1: {f1:.4f}, Acc: {acc:.4f}, Prec: {prec:.4f}, Rec: {rec:.4f}")
    
    h2o.cluster().shutdown()
    
    return {
        "algo": best_algo,
        "time_elapsed": elapsed,
        "accuracy": acc,
        "precision": prec,
        "recall": rec,
        "f1": f1,
        "leaderboard_top5": lb.head(5)[["model_id", "auc", "logloss"]].to_dict(orient="records")
    }

def benchmark_latency(rf_model, flaml_model, X_sample, n_requests=50):
    print(f"\n--- Mesure de latence sur {n_requests} requêtes ---")
    
    # Latence RandomForest
    latencies_rf = []
    for _ in range(n_requests):
        t0 = time.perf_counter()
        _ = rf_model.predict_proba(X_sample)
        latencies_rf.append((time.perf_counter() - t0) * 1000)
        
    avg_rf = np.mean(latencies_rf)
    p95_rf = np.percentile(latencies_rf, 95)
    
    # Latence FLAML (LightGBM/XGBoost)
    latencies_flaml = []
    for _ in range(n_requests):
        t0 = time.perf_counter()
        _ = flaml_model.predict_proba(X_sample)
        latencies_flaml.append((time.perf_counter() - t0) * 1000)
        
    avg_flaml = np.mean(latencies_flaml)
    p95_flaml = np.percentile(latencies_flaml, 95)
    
    print(f"RandomForest  -> Moyenne : {avg_rf:.3f} ms | p95 : {p95_rf:.3f} ms")
    print(f"AutoML (FLAML)-> Moyenne : {avg_flaml:.3f} ms | p95 : {p95_flaml:.3f} ms")
    return {
        "rf_latency_ms": avg_rf,
        "rf_p95_ms": p95_rf,
        "automl_latency_ms": avg_flaml,
        "automl_p95_ms": p95_flaml
    }

def main():
    train_df = pd.read_csv("data/prepare/train.csv")
    test_df = pd.read_csv("data/prepare/test.csv")
    
    X_train = train_df.drop(columns=["non_rembourse"])
    y_train = train_df["non_rembourse"]
    X_test = test_df.drop(columns=["non_rembourse"])
    y_test = test_df["non_rembourse"]
    
    # D1: FLAML
    flaml_res = run_flaml_experiments(X_train, y_train, X_test, y_test)
    
    # D2: H2O
    try:
        h2o_res = run_h2o_experiments(train_df, test_df)
    except Exception as e:
        print(f"Erreur H2O AutoML: {e}")
        h2o_res = {"error": str(e)}
        
    # Reference RF
    rf_ref = joblib.load("models/modele.joblib")
    y_pred_rf = rf_ref.predict(X_test)
    rf_f1 = f1_score(y_test, y_pred_rf)
    rf_acc = accuracy_score(y_test, y_pred_rf)
    rf_size = os.path.getsize("models/modele.joblib") / (1024 * 1024)
    
    # D4: Enregistrement du meilleur modèle AutoML dans MLflow
    best_flaml = flaml_res["flaml_120s"]["model"]
    with mlflow.start_run(run_name="FLAML_AutoML_120s") as run:
        mlflow.log_param("automl_tool", "FLAML")
        mlflow.log_param("best_estimator", flaml_res["flaml_120s"]["algo"])
        mlflow.log_metrics({
            "accuracy": flaml_res["flaml_120s"]["accuracy"],
            "precision": flaml_res["flaml_120s"]["precision"],
            "recall": flaml_res["flaml_120s"]["recall"],
            "f1": flaml_res["flaml_120s"]["f1"]
        })
        mlflow.sklearn.log_model(best_flaml, "model", serialization_format="cloudpickle")
        
    reg_automl = mlflow.register_model(f"runs:/{run.info.run_id}/model", "remboursement-automl")
    client.set_registered_model_alias("remboursement-automl", "production", reg_automl.version)
    print(f"\nModèle AutoML enregistré dans MLflow : remboursement-automl version {reg_automl.version} avec alias 'production'")
    
    # D5: Latence d'inférence
    sample = X_test.iloc[[0]]
    lat_res = benchmark_latency(rf_ref, best_flaml, sample, n_requests=50)
    
    # Sauvegarde du bilan
    bilan = {
        "flaml": flaml_res,
        "h2o": h2o_res,
        "rf_reference": {
            "f1": rf_f1,
            "accuracy": rf_acc,
            "size_mb": rf_size
        },
        "latence": lat_res
    }
    
    with open("reports/automl_comparison.json", "w", default=str) as f:
        json.dump(bilan, f, indent=2)
    print("\nBilan complet sauvegardé dans reports/automl_comparison.json")

if __name__ == "__main__":
    main()

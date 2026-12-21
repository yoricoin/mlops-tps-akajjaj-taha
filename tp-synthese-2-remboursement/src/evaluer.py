import os
import sys
import json
import joblib
import pandas as pd
import yaml
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

def evaluer(config_path="params.yaml"):
    with open(config_path, "r") as f:
        params = yaml.safe_load(f)
        
    p_eval = params.get("evaluation", {})
    seuil_f1 = p_eval.get("seuil_f1", 0.65)
    enforce_gate = p_eval.get("enforce_gate", False)
    
    test_df = pd.read_csv("data/prepare/test.csv")
    X_test = test_df.drop(columns=["non_rembourse"])
    y_test = test_df["non_rembourse"]
    
    clf = joblib.load("models/modele.joblib")
    y_pred = clf.predict(X_test)
    
    acc = float(accuracy_score(y_test, y_pred))
    prec = float(precision_score(y_test, y_pred, zero_division=0))
    rec = float(recall_score(y_test, y_pred, zero_division=0))
    f1 = float(f1_score(y_test, y_pred, zero_division=0))
    
    approuve = bool(f1 >= seuil_f1)
    
    metrics = {
        "accuracy": acc,
        "precision": prec,
        "recall": rec,
        "f1": f1,
        "seuil_f1": seuil_f1,
        "approuve": approuve
    }
    
    os.makedirs("reports", exist_ok=True)
    with open("reports/metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)
        
    print(f"Evaluation: Accuracy={acc:.4f}, Precision={prec:.4f}, Recall={rec:.4f}, F1={f1:.4f} (Seuil={seuil_f1})")
    
    if not approuve:
        msg = f"REJET QUALITE: Le score F1 ({f1:.4f}) est inferieur au seuil requis ({seuil_f1}) !"
        print(f"ATTENTION: {msg}")
        if enforce_gate:
            sys.exit(1)
            
    print("Modele conforme aux exigences de qualite.")

if __name__ == "__main__":
    evaluer()

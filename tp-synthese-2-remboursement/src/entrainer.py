import os
import joblib
import pandas as pd
import yaml
from sklearn.ensemble import RandomForestClassifier

def entrainer(config_path="params.yaml"):
    with open(config_path, "r") as f:
        params = yaml.safe_load(f)
        
    p_modele = params.get("modele", {})
    n_estimators = p_modele.get("n_estimators", 200)
    max_depth = p_modele.get("max_depth", 12)
    random_state = p_modele.get("random_state", 23)
    
    print(f"Entrainement RandomForest (n_estimators={n_estimators}, max_depth={max_depth}, random_state={random_state})...")
    
    train_df = pd.read_csv("data/prepare/train.csv")
    X_train = train_df.drop(columns=["non_rembourse"])
    y_train = train_df["non_rembourse"]
    
    clf = RandomForestClassifier(
        n_estimators=n_estimators,
        max_depth=max_depth,
        random_state=random_state,
        n_jobs=-1
    )
    clf.fit(X_train, y_train)
    
    os.makedirs("models", exist_ok=True)
    joblib.dump(clf, "models/modele.joblib")
    print("Modele sauvegarde dans models/modele.joblib")

if __name__ == "__main__":
    entrainer()

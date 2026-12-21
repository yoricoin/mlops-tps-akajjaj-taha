import os
import sys
import json
import joblib
import warnings
warnings.filterwarnings("ignore")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier, export_text
from sklearn.inspection import permutation_importance, PartialDependenceDisplay
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split

import shap
from lime.lime_tabular import LimeTabularExplainer
from fairlearn.metrics import MetricFrame, selection_rate, false_positive_rate, false_negative_rate, demographic_parity_difference, equalized_odds_difference

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FIG_DIR = os.path.join(BASE_DIR, "reports", "figures")
os.makedirs(FIG_DIR, exist_ok=True)

FEATURES = [
    "ppv", "ph", "prix_br", "ecart_br", "dosage",
    "generique", "nb_meme_dci", "injectable", "comprime"
]

# Médicament personnel (G=23) : COQUELUSEDAL NOURRISSON (Code 6118010020063)
MED_PERSO = pd.DataFrame([{
    "ppv": 11.4,
    "ph": 7.5,
    "prix_br": 11.4,
    "ecart_br": 0.0,
    "dosage": 0.0,
    "generique": 0,
    "nb_meme_dci": 5,
    "injectable": 0,
    "comprime": 0
}])[FEATURES]


def main():
    train_df = pd.read_csv(os.path.join(BASE_DIR, "data", "prepare", "train.csv"))
    test_df = pd.read_csv(os.path.join(BASE_DIR, "data", "prepare", "test.csv"))

    X_train, y_train = train_df[FEATURES], train_df["non_rembourse"]
    X_test, y_test = test_df[FEATURES], test_df["non_rembourse"]

    # Modèle de référence RandomForest (n=200, max_depth=12, G=23)
    rf = RandomForestClassifier(n_estimators=200, max_depth=12, random_state=23, n_jobs=-1)
    rf.fit(X_train, y_train)
    y_pred = rf.predict(X_test)
    f1_ref = f1_score(y_test, y_pred)
    acc_ref = accuracy_score(y_test, y_pred)
    print(f"Modèle de référence RF (depth=12, G=23) -> Acc={acc_ref:.4f}, F1={f1_ref:.4f}")

    results = {
        "modele_ref": {"accuracy": float(acc_ref), "f1": float(f1_ref)}
    }

    # =========================================================================
    # F1 : Importance par permutation vs MDI
    # =========================================================================
    print("\n--- F1 : Permutation Importance vs MDI ---")
    mdi = pd.Series(rf.feature_importances_, index=FEATURES).sort_values(ascending=False)
    perm = permutation_importance(rf, X_test, y_test, n_repeats=10, random_state=23, scoring="f1", n_jobs=-1)
    perm_mean = pd.Series(perm.importances_mean, index=FEATURES).sort_values(ascending=False)

    comp_imp = pd.DataFrame({
        "MDI": rf.feature_importances_,
        "Permutation_F1": perm.importances_mean,
        "Permutation_Std": perm.importances_std
    }, index=FEATURES).sort_values(by="Permutation_F1", ascending=False)
    print(comp_imp)
    results["F1_importances"] = comp_imp.to_dict(orient="index")

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    mdi.sort_values().plot(kind="barh", ax=axes[0], color="#2b5c8f")
    axes[0].set_title("Importance MDI (Gini)")
    axes[0].set_xlabel("Importance relative")
    perm_mean.sort_values().plot(kind="barh", ax=axes[1], color="#d95f02")
    axes[1].set_title("Importance par Permutation (F1 sur Test)")
    axes[1].set_xlabel("Baisse moyenne du F1")
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "importance_permutation_vs_mdi.png"), dpi=150)
    plt.close()

    # =========================================================================
    # F2 : PDP et ICE sur nb_meme_dci et ppv
    # =========================================================================
    print("\n--- F2 : PDP et ICE (nb_meme_dci et ppv) ---")
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    PartialDependenceDisplay.from_estimator(
        rf, X_test.sample(300, random_state=23).astype(float), ["nb_meme_dci", "ppv"],
        kind="both", subsample=40, random_state=23, ax=axes,
        ice_lines_kw={"color": "steelblue", "alpha": 0.15, "linewidth": 0.7},
        pd_line_kw={"color": "crimson", "linewidth": 2.5}
    )
    axes[0].set_title("PDP + ICE : nb_meme_dci")
    axes[1].set_title("PDP + ICE : ppv (MAD)")
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "pdp_ice.png"), dpi=150)
    plt.close()
    print("Figure PDP/ICE sauvegardée.")

    # =========================================================================
    # F3 : SHAP Local sur COQUELUSEDAL NOURRISSON (G=23)
    # =========================================================================
    print("\n--- F3 : SHAP Local (COQUELUSEDAL NOURRISSON) ---")
    explainer = shap.TreeExplainer(rf)
    shap_values_med = explainer(MED_PERSO)
    # Classe 1 (non_rembourse)
    if shap_values_med.values.ndim == 3:
        base_val = float(shap_values_med.base_values[0, 1])
        phi_vals = shap_values_med.values[0, :, 1]
        exp_med = shap.Explanation(
            values=phi_vals,
            base_values=base_val,
            data=MED_PERSO.iloc[0].values,
            feature_names=FEATURES
        )
    else:
        base_val = float(shap_values_med.base_values[0])
        phi_vals = shap_values_med.values[0]
        exp_med = shap_values_med[0]

    proba_med = float(rf.predict_proba(MED_PERSO)[0, 1])
    somme_shap = base_val + float(np.sum(phi_vals))
    print(f"Base value (E[f(x)]) : {base_val:.6f}")
    print(f"Somme des phi_i      : {np.sum(phi_vals):.6f}")
    print(f"Base + sum(phi_i)    : {somme_shap:.6f}")
    print(f"Proba prédite P(y=1) : {proba_med:.6f}")
    print(f"Écart numérique      : {abs(somme_shap - proba_med):.2e}")

    shap_dict = {f: float(v) for f, v in zip(FEATURES, phi_vals)}
    print("Contributions SHAP triées :", sorted(shap_dict.items(), key=lambda x: abs(x[1]), reverse=True))
    results["F3_shap_med23"] = {
        "base_value": base_val,
        "sum_phi": float(np.sum(phi_vals)),
        "base_plus_sum": somme_shap,
        "proba_predite": proba_med,
        "contributions": shap_dict
    }

    plt.figure(figsize=(9, 5))
    shap.plots.waterfall(exp_med, show=False)
    plt.title("SHAP Waterfall — COQUELUSEDAL NOURRISSON (G=23)")
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "shap_waterfall_med23.png"), dpi=150, bbox_inches="tight")
    plt.close()

    # =========================================================================
    # F5 : Contrefactuels sur COQUELUSEDAL NOURRISSON
    # =========================================================================
    print("\n--- F5 : Analyse Contrefactuelle ---")
    # Contrefactuel 1 : Inversion du statut générique (0 -> 1)
    cf1 = MED_PERSO.copy()
    cf1["generique"] = 1
    p_cf1 = float(rf.predict_proba(cf1)[0, 1])
    print(f"Original (generique=0) -> P={proba_med:.4f}")
    print(f"CF1 (generique=1)      -> P={p_cf1:.4f} (Delta={p_cf1 - proba_med:+.4f})")

    # Contrefactuel 2 : Scénario réaliste (devient générique + concurrence DCI=40 + comprimé + dosage=500)
    cf2 = MED_PERSO.copy()
    cf2["generique"] = 1
    cf2["nb_meme_dci"] = 40
    cf2["comprime"] = 1
    cf2["dosage"] = 500.0
    p_cf2 = float(rf.predict_proba(cf2)[0, 1])
    print(f"CF2 (generique=1, nb_meme_dci=40, comprime=1, dosage=500) -> P={p_cf2:.4f} (Delta={p_cf2 - proba_med:+.4f})")

    results["F5_contrefactuels"] = {
        "original_proba": proba_med,
        "cf1_generique_1": {"proba": p_cf1, "delta": p_cf1 - proba_med, "decision": int(p_cf1 >= 0.5)},
        "cf2_realiste": {"proba": p_cf2, "delta": p_cf2 - proba_med, "decision": int(p_cf2 >= 0.5)}
    }

    # =========================================================================
    # F6 : Stabilité de LIME sur 5 graines
    # =========================================================================
    print("\n--- F6 : Stabilité de LIME sur 5 graines ---")
    lime_seeds = [23, 24, 25, 26, 27]
    lime_results = {}
    top3_sets = []
    for s in lime_seeds:
        lime_exp = LimeTabularExplainer(
            training_data=X_train.values,
            feature_names=FEATURES,
            class_names=["Remboursé", "Non-remboursé"],
            mode="classification",
            random_state=s
        )
        exp = lime_exp.explain_instance(MED_PERSO.iloc[0].values, rf.predict_proba, num_features=5)
        exp_list = exp.as_list()
        lime_results[f"seed_{s}"] = exp_list
        top3 = [item[0].split(" ")[0] for item in exp_list[:3]]
        top3_sets.append(top3)
        print(f"Seed {s} -> Top 3 : {exp_list[:3]}")

    results["F6_lime_stability"] = lime_results

    # =========================================================================
    # F7 : Équité Fairlearn sur la variable 'generique'
    # =========================================================================
    print("\n--- F7 : Audit d'équité Fairlearn (variable 'generique') ---")
    sf = X_test["generique"].map({0: "Princeps (0)", 1: "Générique (1)"})
    mf = MetricFrame(
        metrics={
            "accuracy": accuracy_score,
            "f1": lambda yt, yp: f1_score(yt, yp, zero_division=0),
            "selection_rate": selection_rate,
            "fpr": false_positive_rate,
            "fnr": false_negative_rate
        },
        y_true=y_test,
        y_pred=y_pred,
        sensitive_features=sf
    )
    print("Métriques par groupe (generique) :")
    print(mf.by_group)
    dp_diff = float(demographic_parity_difference(y_test, y_pred, sensitive_features=sf))
    eo_diff = float(equalized_odds_difference(y_test, y_pred, sensitive_features=sf))
    print(f"Demographic Parity Difference : {dp_diff:.4f}")
    print(f"Equalized Odds Difference     : {eo_diff:.4f}")

    results["F7_fairlearn"] = {
        "by_group": mf.by_group.to_dict(orient="index"),
        "demographic_parity_diff": dp_diff,
        "equalized_odds_diff": eo_diff
    }

    mf.by_group[["selection_rate", "fpr", "fnr"]].plot(kind="bar", figsize=(8, 5), rot=0)
    plt.title("Audit d'Équité Fairlearn selon le statut Princeps / Générique")
    plt.ylabel("Taux")
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "fairlearn_generique.png"), dpi=150)
    plt.close()

    # =========================================================================
    # F8 : Test de fuite de données (retrait de prix_br et ecart_br)
    # =========================================================================
    print("\n--- F8 : Test Fuite de données (retrait prix_br & ecart_br) ---")
    feats_no_br = [f for f in FEATURES if f not in ["prix_br", "ecart_br"]]
    rf_no_br = RandomForestClassifier(n_estimators=200, max_depth=12, random_state=23, n_jobs=-1)
    rf_no_br.fit(X_train[feats_no_br], y_train)
    y_pred_no_br = rf_no_br.predict(X_test[feats_no_br])
    f1_no_br = float(f1_score(y_test, y_pred_no_br))
    acc_no_br = float(accuracy_score(y_test, y_pred_no_br))
    print(f"Avec prix_br & ecart_br : Acc={acc_ref:.4f}, F1={f1_ref:.4f}")
    print(f"Sans prix_br & ecart_br : Acc={acc_no_br:.4f}, F1={f1_no_br:.4f} (Delta F1={f1_no_br - f1_ref:+.4f})")
    results["F8_leakage_test"] = {
        "f1_avec": float(f1_ref),
        "f1_sans": f1_no_br,
        "delta_f1": f1_no_br - float(f1_ref),
        "acc_sans": acc_no_br
    }

    # =========================================================================
    # F9 : Modèles substituts transparents (LogReg et Arbre prof. 2)
    # =========================================================================
    print("\n--- F9 : Modèles substituts transparents ---")
    # Surrogate LogReg
    lr_sur = LogisticRegression(max_iter=1000, random_state=23)
    lr_sur.fit(X_train, y_train)
    y_pred_lr = lr_sur.predict(X_test)
    f1_lr = float(f1_score(y_test, y_pred_lr))
    fid_lr = float(accuracy_score(y_pred, y_pred_lr))

    # Surrogate DecisionTree depth=2 (entraîné sur les prédictions du RF ou sur y_train)
    dt_sur = DecisionTreeClassifier(max_depth=2, random_state=23)
    dt_sur.fit(X_train, y_train)
    y_pred_dt = dt_sur.predict(X_test)
    f1_dt = float(f1_score(y_test, y_pred_dt))
    fid_dt = float(accuracy_score(y_pred, y_pred_dt))
    rules_dt = export_text(dt_sur, feature_names=FEATURES)
    print(f"LogReg         -> F1={f1_lr:.4f}, Fidélité au RF={fid_lr:.4f}")
    print(f"Arbre (prof=2) -> F1={f1_dt:.4f}, Fidélité au RF={fid_dt:.4f}")
    print("Règles de l'arbre de profondeur 2 :\n" + rules_dt)

    results["F9_substituts"] = {
        "logreg": {"f1": f1_lr, "fidelite_rf": fid_lr},
        "arbre_prof2": {"f1": f1_dt, "fidelite_rf": fid_dt, "regles": rules_dt}
    }

    # =========================================================================
    # F13 : Simulation Porte d'Explicabilité (fuite 'decision_cnops')
    # =========================================================================
    print("\n--- F13 : Simulation Porte Qualité d'Explicabilité (fuite decision_cnops) ---")
    X_train_leak = X_train.copy()
    X_train_leak["decision_cnops"] = y_train
    rf_leak = RandomForestClassifier(n_estimators=100, max_depth=12, random_state=23, n_jobs=-1)
    rf_leak.fit(X_train_leak, y_train)
    imp_leak = dict(zip(X_train_leak.columns, rf_leak.feature_importances_))
    top_f = max(imp_leak, key=imp_leak.get)
    top_v = float(imp_leak[top_f])
    print(f"Variable dominante avec fuite : '{top_f}' = {top_v*100:.2f}% (> seuil 60% -> REJETÉ)")
    results["F13_porte_explicabilite"] = {
        "variable_fuite": top_f,
        "importance": top_v,
        "seuil": 0.60,
        "bloque": bool(top_v > 0.60)
    }

    out_json = os.path.join(BASE_DIR, "reports", "explicabilite_results.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\nTous les résultats d'explicabilité sauvegardés dans {out_json}")


if __name__ == "__main__":
    main()

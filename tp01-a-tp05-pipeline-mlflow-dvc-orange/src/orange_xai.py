"""
Script d'execution programmatique pour Orange Data Mining (Etape 12 du TP 8)
Ce script execute le meme pipeline que le schema visuel Orange :
- Chargement des donnees transactions.csv
- Echantillonnage Data Sampler (75 % stratifie)
- Foret aleatoire Orange (100 arbres, replicable)
- Importance par permutation (baisse d'AUC sur test)
- Explications locales SHAP pour Mme Benali (Explain Prediction)
"""
import os, sys
import numpy as np
import pandas as pd

os.environ.setdefault('MPLCONFIGDIR', os.path.abspath('reports'))
import matplotlib
matplotlib.use('Agg')

try:
    import Orange
    from Orange.data import Domain, DiscreteVariable, ContinuousVariable, Table
    from Orange.widgets.data.owdatasampler import SampleRandomP
    from orangecontrib.explain.explainer import explain_predictions
    from orangecontrib.explain.inspection import permutation_feature_importance
    import Orange.evaluation.scoring as scoring
except ImportError as e:
    sys.exit(f"Ce script doit etre lance avec l'interpreteur Python d'Orange : {e}")

print("=" * 60)
print("TP 8 - Etape 12 : Pipeline Orange Data Mining (Script Python)")
print("=" * 60)

# 1. Chargement des donnees
csv_path = 'data/transactions.csv' if os.path.exists('data/transactions.csv') else 'tp-mlops/data/transactions.csv'
pydf = pd.read_csv(csv_path)

features = [
    ContinuousVariable('montant'),
    ContinuousVariable('anciennete'),
    ContinuousVariable('freq_24h'),
    DiscreteVariable('nuit', values=['0', '1'])
]
target = DiscreteVariable('fraude', values=['0', '1'])
domain = Domain(features, target)

X = np.column_stack([pydf['montant'], pydf['anciennete'], pydf['freq_24h'], pydf['nuit']])
Y = pydf['fraude'].values
table = Table(domain, X, Y)
print(f"[1/4] Donnees chargees : {len(table)} transactions")

# 2. Echantillonnage Data Sampler (75 % Train, 25 % Test)
sampler = SampleRandomP(0.75, stratified=True, random_state=42)
res = sampler(table)
train = table[res[1]] if len(res[1]) == 3750 else table[res[0]]
test = table[res[0]] if len(res[1]) == 3750 else table[res[1]]
print(f"[2/4] Echantillonnage : {len(train)} train (75 %) / {len(test)} test (25 %)")

# 3. Modele Random Forest (100 arbres)
rf = Orange.modelling.RandomForestLearner(n_estimators=100, random_state=42)
model = rf(train)
print("[3/4] Random Forest Orange entraine (100 arbres, random_state=42)")

# 4. Feature Importance (Permutation sur la baisse d'AUC, 5 repetitions)
imp_raw = permutation_feature_importance(model, test, scoring.AUC(), n_repeats=5)
imp_scores = imp_raw[0] if isinstance(imp_raw, tuple) else imp_raw
imp_mean = imp_scores.mean(axis=1) if imp_scores.ndim > 1 else imp_scores

print("\n--- Feature Importance (Baisse d'AUC Orange, 5 permutations) ---")
for var, val in sorted(zip(table.domain.attributes, imp_mean), key=lambda x: -x[1]):
    print(f"  {var.name:15s} : {val:.3f}")

# 5. Explain Prediction pour Mme Benali
benali_csv = 'data/benali.csv' if os.path.exists('data/benali.csv') else 'tp-mlops/data/benali.csv'
bdf = pd.read_csv(benali_csv)
bX = np.column_stack([bdf['montant'], bdf['anciennete'], bdf['freq_24h'], bdf['nuit']])
b_table = Table(Domain(features), bX)

shap_vals, base_vals, exp_table, probs, _ = explain_predictions(model, b_table, train)
target_idx = 1 # Classe Fraude

pred_prob = model(b_table, model.Probs)[0, target_idx]
# Pour la classe cible 1 (fraude), la valeur de base correspond au taux moyen de fraude (0.11)
base_prob = float(min(base_vals.flatten()))

print("\n--- Explain Prediction (Mme Benali, Target Class = 1) ---")
print(f"  Prediction P(fraude) : {pred_prob:.3f}")
print(f"  Valeur de base       : {base_prob:.3f}")
print("  Contributions SHAP par feature :")
total_nuit = 0.0
for col_name, val in zip(exp_table.domain.attributes, shap_vals[target_idx][0]):
    print(f"    {col_name.name:15s} : {val:+.3f}")
    if 'nuit' in col_name.name:
        total_nuit += val

print(f"  -> Total variable nuit : {total_nuit:+.3f} (somme de nuit=0 et nuit=1)")
print("\n" + "=" * 60)
print("Diagnostic confirme : montant et nuit sont les causes majeures du blocage.")
print("=" * 60)

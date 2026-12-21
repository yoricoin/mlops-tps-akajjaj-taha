"""Figures de synthèse supplémentaires pour le compte-rendu (valeurs issues des runs réels)."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

FIG = os.path.join(os.path.dirname(__file__), "..", "reports", "figures")
os.makedirs(FIG, exist_ok=True)
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})

# 1. Comparaison F1 de tous les modèles
noms = ["Naive Bayes", "Log. Reg.", "RF prof. 8", "RF prof. 12\n(réf.)", "RF prof. 16",
        "H2O\nStackedEns.", "FLAML 60s\nLightGBM", "FLAML 120s\nLightGBM"]
f1 = [0.1146, 0.5410, 0.6612, 0.7374, 0.7923, 0.8126, 0.8574, 0.8648]
couleurs = ["#b0b7c3"] * 2 + ["#4c78a8"] * 3 + ["#f58518"] * 3
fig, ax = plt.subplots(figsize=(10, 4.2))
bars = ax.bar(noms, f1, color=couleurs)
ax.axhline(0.65, color="crimson", ls="--", lw=1.5, label="Seuil qualité F1 = 0,65")
for b, v in zip(bars, f1):
    ax.text(b.get_x() + b.get_width() / 2, v + 0.015, f"{v:.3f}", ha="center", fontsize=9)
ax.set_ylim(0, 1)
ax.set_ylabel("F1 (jeu de test, G = 23)")
ax.set_title("Comparaison des modèles — F1 sur le jeu de test")
ax.legend(loc="upper left")
plt.tight_layout()
plt.savefig(os.path.join(FIG, "comparaison_f1.png"), dpi=170)
plt.close()

# 2. Latence RF vs LightGBM
fig, ax = plt.subplots(figsize=(6, 3.2))
labels = ["RandomForest\n(remboursement-rf)", "LightGBM FLAML\n(remboursement-automl)"]
moy, p95 = [74.355, 1.907], [95.323, 2.510]
x = range(2)
ax.bar([i - 0.18 for i in x], moy, width=0.36, label="Moyenne", color="#4c78a8")
ax.bar([i + 0.18 for i in x], p95, width=0.36, label="p95", color="#f58518")
for i in x:
    ax.text(i - 0.18, moy[i] + 2, f"{moy[i]:.1f}", ha="center", fontsize=9)
    ax.text(i + 0.18, p95[i] + 2, f"{p95[i]:.1f}", ha="center", fontsize=9)
ax.set_xticks(list(x)); ax.set_xticklabels(labels)
ax.set_ylabel("Latence (ms)")
ax.set_title("Latence d'inférence sur 50 requêtes")
ax.legend()
plt.tight_layout()
plt.savefig(os.path.join(FIG, "latence.png"), dpi=170)
plt.close()
print("Figures générées.")

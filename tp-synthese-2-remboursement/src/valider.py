import os
import sys
import json
import pandas as pd
import yaml

def valider_donnees(chemin_fichier, config_path="params.yaml"):
    if not os.path.exists(chemin_fichier):
        raise FileNotFoundError(f"ERREUR VALIDATION: Le fichier de donnees n'existe pas: {chemin_fichier}")
    
    df = pd.read_excel(chemin_fichier)
    colonnes_obligatoires = [
        "PPV", "PH", "PRIX_BR", "DOSAGE1", "PRINCEPS_GENERIQUE",
        "DCI1", "FORME", "TAUX_REMBOURSEMENT", "CODE", "NOM"
    ]
    
    colonnes_manquantes = [col for col in colonnes_obligatoires if col not in df.columns]
    if colonnes_manquantes:
        raise ValueError(f"ERREUR VALIDATION: Colonne(s) obligatoire(s) manquante(s): {colonnes_manquantes}")
    
    # Verification des valeurs aberrantes
    ppv_negatif = (pd.to_numeric(df["PPV"], errors="coerce") < 0).sum()
    prix_negatif = (pd.to_numeric(df["PRIX_BR"], errors="coerce") < 0).sum()
    
    if ppv_negatif > 0 or prix_negatif > 0:
        raise ValueError(f"ERREUR VALIDATION: Valeurs negatives detectees (PPV: {ppv_negatif}, PRIX_BR: {prix_negatif})")
        
    os.makedirs("reports", exist_ok=True)
    rapport = {
        "status": "CONFORME",
        "fichier": chemin_fichier,
        "nb_lignes": len(df),
        "nb_colonnes": len(df.columns),
        "colonnes_validees": colonnes_obligatoires,
        "lignes_ppv_zero": int((pd.to_numeric(df["PPV"], errors="coerce") == 0).sum())
    }
    
    with open("reports/validation.json", "w", encoding="utf-8") as f:
        json.dump(rapport, f, indent=2, ensure_ascii=False)
        
    print(f"Validation reussie : {len(df)} lignes conformes.")
    return rapport

if __name__ == "__main__":
    chemin = sys.argv[1] if len(sys.argv) > 1 else "data/brut/ref-des-medicaments-cnops-2014.xlsx"
    valider_donnees(chemin)

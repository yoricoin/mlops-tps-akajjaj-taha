"""Exploration des données brutes - Projet Médicaments."""

import sys
import hashlib
from pathlib import Path
import pandas as pd


def check_file_integrity(filepath: Path):
    """Vérifie l'intégrité du fichier brut (taille et empreinte MD5)."""
    print("=" * 60)
    print("Vérification de l'intégrité du fichier brut")
    print("=" * 60)
    
    if not filepath.exists():
        print(f"Erreur : Le fichier {filepath} est introuvable.")
        sys.exit(1)
        
    taille = filepath.stat().st_size
    md5_hash = hashlib.md5()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            md5_hash.update(chunk)
            
    print(f"Chemin du fichier : {filepath}")
    print(f"Taille du fichier : {taille:,} octets")
    print(f"Empreinte MD5    : {md5_hash.hexdigest()}")
    print()


def explore_dataset(filepath: Path):
    """Exploration statistique du jeu de données."""
    print("=" * 60)
    print("Exploration statistique des données")
    print("=" * 60)
    
    df = pd.read_excel(filepath)
    
    n_rows, n_cols = df.shape
    print(f"Dimensions : {n_rows} lignes x {n_cols} colonnes")
    print("-" * 60)
    
    print("Liste des 12 colonnes :")
    for i, col in enumerate(df.columns, 1):
        print(f"  {i:2d}. {col} (type: {df[col].dtype})")
    print("-" * 60)
    
    print("Valeurs manquantes par colonne :")
    missing = df.isnull().sum()
    for col, count in missing.items():
        if count > 0:
            print(f"  - {col:18s} : {count} manquantes ({count / n_rows * 100:.2f}%)")
    print("  (Toutes les autres colonnes ont 0 valeur manquante)")
    print("-" * 60)
    
    print("Répartition de la cible (PRINCEPS_GENERIQUE) :")
    target_counts = df['PRINCEPS_GENERIQUE'].value_counts()
    for label, count in target_counts.items():
        nom = "Princeps (original)" if label == 'P' else "Générique (copie)"
        print(f"  - {label} ({nom:20s}) : {count} ({count / n_rows * 100:.2f}%)")
    print("-" * 60)
    
    print("Répartition des taux de remboursement :")
    taux_counts = df['TAUX_REMBOURSEMENT'].value_counts()
    for taux, count in taux_counts.items():
        print(f"  - Taux {taux:5s} : {count} lignes ({count / n_rows * 100:.2f}%)")
    print("-" * 60)
    
    print("Statistiques du Prix Public de Vente (PPV en DH) :")
    ppv = df['PPV']
    print(f"  - Minimum : {ppv.min():.2f} DH (Présence de prix nuls : {(ppv == 0).sum()} lignes)")
    print(f"  - Médiane : {ppv.median():.2f} DH")
    print(f"  - Moyenne : {ppv.mean():.2f} DH")
    print(f"  - Maximum : {ppv.max():.2f} DH")
    print("-" * 60)
    
    n_dci = df['DCI1'].nunique()
    print(f"Nombre de molécules uniques (DCI1) : {n_dci} molécules")
    print("=" * 60)


if __name__ == "__main__":
    data_path = Path("data/brut/ref-des-medicaments-cnops-2014.xlsx")
    check_file_integrity(data_path)
    explore_dataset(data_path)

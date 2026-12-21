"""Préparation et nettoyage des données - Projet Médicaments."""

from pathlib import Path
import re
import pandas as pd
import numpy as np


def clean_dosage(series: pd.Series) -> pd.Series:
    """Extrait la valeur numérique du dosage."""
    s = series.astype(str).str.replace(',', '.', regex=False)
    extracted = s.str.extract(r'(\d+(?:\.\d+)?)')[0]
    numeric = pd.to_numeric(extracted, errors='coerce')
    mediane = numeric.median()
    return numeric.fillna(mediane).astype(np.float64)


def clean_taux_remboursement(series: pd.Series) -> pd.Series:
    """Convertit le taux de remboursement en proportion décimale."""
    cleaned = series.astype(str).str.replace('%', '', regex=False).str.strip()
    numeric = pd.to_numeric(cleaned, errors='coerce').fillna(0.0)
    return (numeric / 100.0).astype(np.float64)


def prepare_dataset(filepath: Path | str) -> tuple[pd.DataFrame, pd.Series]:
    """Nettoie le jeu de données brut et génère la matrice de features X et la cible y."""
    df = pd.read_excel(filepath)

    # Cible : Générique (1) vs Princeps (0)
    y = (df['PRINCEPS_GENERIQUE'].astype(str).str.strip().str.upper() == 'G').astype(np.int64)

    # Variables numériques de base
    ppv = df['PPV'].fillna(0.0).astype(np.float64)
    ph = df['PH'].fillna(0.0).astype(np.float64)
    prix_br = df['PRIX_BR'].fillna(0.0).astype(np.float64)
    taux_remb = clean_taux_remboursement(df['TAUX_REMBOURSEMENT'])
    dosage = clean_dosage(df['DOSAGE1'])

    # Nouvelles variables (feature engineering)
    dci_count = df.groupby('DCI1')['CODE'].transform('count').astype(np.float64)
    marge_ppv_ph = (ppv - ph).astype(np.float64)
    ecart_remboursement = (ppv - prix_br).astype(np.float64)
    ratio_ppv_ph = (ppv / (ph + 1.0)).astype(np.float64)

    X = pd.DataFrame({
        'ppv': ppv,
        'ph': ph,
        'prix_br': prix_br,
        'taux_remboursement': taux_remb,
        'dosage': dosage,
        'dci_count': dci_count,
        'marge_ppv_ph': marge_ppv_ph,
        'ecart_remboursement': ecart_remboursement,
        'ratio_ppv_ph': ratio_ppv_ph
    }, dtype=np.float64)

    return X, y


if __name__ == "__main__":
    path = Path("data/brut/ref-des-medicaments-cnops-2014.xlsx")
    X, y = prepare_dataset(path)
    print("Test de la préparation des données :")
    print(f"X shape: {X.shape}, y shape: {y.shape}")
    print("\nTypes des variables :")
    print(X.dtypes)
    print(f"\nType de la cible y : {y.dtype}")
    print("\nValeurs manquantes :")
    print(X.isnull().sum())
    print("\nAperçu des 3 premières lignes :")
    print(X.head(3))

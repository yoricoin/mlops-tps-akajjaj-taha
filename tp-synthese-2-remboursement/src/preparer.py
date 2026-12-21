import os
import sys
import hashlib
import json
import pandas as pd
import numpy as np
import yaml
from sklearn.model_selection import train_test_split

FILE_PATH = "data/brut/ref-des-medicaments-cnops-2014.xlsx"

def get_file_stats(filepath):
    size = os.path.getsize(filepath)
    hasher = hashlib.md5()
    with open(filepath, 'rb') as f:
        buf = f.read(65536)
        while len(buf) > 0:
            hasher.update(buf)
            buf = f.read(65536)
    return size, hasher.hexdigest()

def preparer_donnees(df):
    """
    Fonction unique et figée de préparation des données.
    Exactement 9 features ordonnées:
    1. ppv (float)
    2. ph (float)
    3. prix_br (float)
    4. ecart_br (float)
    5. dosage (float)
    6. generique (int)
    7. nb_meme_dci (int)
    8. injectable (int)
    9. comprime (int)
    """
    df = df.copy()
    
    # Target: non_rembourse = 1 si TAUX_REMBOURSEMENT == "0%", 0 sinon
    y = (df['TAUX_REMBOURSEMENT'].astype(str).str.strip() == '0%').astype(int)
    
    # 1. ppv
    ppv = pd.to_numeric(df['PPV'], errors='coerce').fillna(0.0).astype(float)
    
    # 2. ph
    ph = pd.to_numeric(df['PH'], errors='coerce').fillna(0.0).astype(float)
    
    # 3. prix_br
    prix_br = pd.to_numeric(df['PRIX_BR'], errors='coerce').fillna(0.0).astype(float)
    
    # 4. ecart_br = PPV - PRIX_BR
    ecart_br = (ppv - prix_br).astype(float)
    
    # 5. dosage = DOSAGE1 converti en nombre, 0 si vide ou non numérique
    def parse_dosage(v):
        if pd.isna(v):
            return 0.0
        s = str(v).strip().replace(',', '.')
        try:
            return float(s)
        except ValueError:
            return 0.0
            
    dosage = df['DOSAGE1'].apply(parse_dosage).astype(float)
    
    # 6. generique = 1 si PRINCEPS_GENERIQUE == "G", 0 sinon
    generique = (df['PRINCEPS_GENERIQUE'].astype(str).str.strip().str.upper() == 'G').astype(int)
    
    # 7. nb_meme_dci = nombre de lignes dans le fichier ayant la même DCI1
    dci_counts = df['DCI1'].value_counts()
    nb_meme_dci = df['DCI1'].map(dci_counts).fillna(0).astype(int)
    
    # 8. injectable = 1 si FORME contient "INJECT", 0 sinon
    injectable = df['FORME'].astype(str).str.upper().str.contains('INJECT', na=False).astype(int)
    
    # 9. comprime = 1 si FORME commence par "COMPRIME", 0 sinon
    comprime = df['FORME'].astype(str).str.upper().str.startswith('COMPRIME', na=False).astype(int)
    
    X = pd.DataFrame({
        'ppv': ppv,
        'ph': ph,
        'prix_br': prix_br,
        'ecart_br': ecart_br,
        'dosage': dosage,
        'generique': generique,
        'nb_meme_dci': nb_meme_dci,
        'injectable': injectable,
        'comprime': comprime
    })
    
    return X, y

def main():
    config_file = "params.yaml"
    if os.path.exists(config_file):
        with open(config_file, "r") as f:
            params = yaml.safe_load(f)
        random_state = params.get("preparation", {}).get("random_state", 23)
        test_size = params.get("preparation", {}).get("test_size", 0.25)
    else:
        random_state = 23
        test_size = 0.25

    input_file = sys.argv[1] if len(sys.argv) > 1 else FILE_PATH
    print(f"Chargement des donnees depuis {input_file}...")
    df = pd.read_excel(input_file)
    
    X, y = preparer_donnees(df)
    
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state, stratify=y
    )
    
    os.makedirs("data/prepare", exist_ok=True)
    
    train_df = X_train.copy()
    train_df['non_rembourse'] = y_train
    train_df.to_csv("data/prepare/train.csv", index=False)
    
    test_df = X_test.copy()
    test_df['non_rembourse'] = y_test
    test_df.to_csv("data/prepare/test.csv", index=False)
    
    print(f"Donnees preparees : Train={len(train_df)} lignes, Test={len(test_df)} lignes sauvegardees dans data/prepare/")

if __name__ == '__main__':
    main()

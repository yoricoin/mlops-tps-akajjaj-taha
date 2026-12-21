import os
import sys
import pandas as pd
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field, ConfigDict
import mlflow
import mlflow.sklearn
from mlflow.tracking import MlflowClient

# Configuration MLflow
DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "mlflow.db"))
TRACKING_URI = f"sqlite:///{DB_PATH}"
mlflow.set_tracking_uri(TRACKING_URI)

MODEL_NAME = "remboursement-rf"
MODEL_ALIAS = "production"
MODEL_URI = f"models:/{MODEL_NAME}@{MODEL_ALIAS}"

model = None
model_version = None

def get_model():
    global model, model_version
    if model is None:
        try:
            client = MlflowClient()
            alias_info = client.get_model_version_by_alias(MODEL_NAME, MODEL_ALIAS)
            model_version = alias_info.version
            model = mlflow.sklearn.load_model(MODEL_URI)
            print(f"Modèle {MODEL_NAME} version {model_version} chargé avec succès.")
        except Exception as e:
            print(f"Erreur chargement modèle: {e}")
    return model, model_version

# Tentative de chargement initial
get_model()

@asynccontextmanager
async def lifespan(app: FastAPI):
    get_model()
    yield

app = FastAPI(
    title="API de Décision de Remboursement Médicaments (CNOPS)",
    description="Service d'inférence en production orchestré par MLflow Model Registry",
    version="1.0.0",
    lifespan=lifespan
)

class MedicamentInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    
    ppv: float = Field(..., ge=0, description="Prix Public de Vente (MAD)")
    ph: float = Field(..., ge=0, description="Prix Hospitalier (MAD)")
    prix_br: float = Field(..., ge=0, description="Prix Base de Remboursement (MAD)")
    ecart_br: float = Field(..., description="Écart PPV - PRIX_BR (MAD)")
    dosage: float = Field(..., ge=0, description="Dosage numérique principal")
    generique: int = Field(..., ge=0, le=1, description="1 si générique (G), 0 si princeps (P)")
    nb_meme_dci: int = Field(..., ge=0, description="Nombre de présentations partageant la même DCI1")
    injectable: int = Field(..., ge=0, le=1, description="1 si forme injectable, 0 sinon")
    comprime: int = Field(..., ge=0, le=1, description="1 si comprimé, 0 sinon")

class PredictionResponse(BaseModel):
    prediction: int
    decision: str
    probabilite_non_rembourse: float
    modele: str
    version: str

@app.get("/health")
def health_check():
    m, v = get_model()
    return {
        "status": "healthy" if m is not None else "degraded",
        "modele_charge": m is not None,
        "modele_nom": MODEL_NAME,
        "modele_alias": MODEL_ALIAS,
        "modele_version": v
    }

@app.get("/model-info")
def model_info():
    m, v = get_model()
    if m is None:
        raise HTTPException(status_code=503, detail="Modèle non initialisé")
    return {
        "nom": MODEL_NAME,
        "alias": MODEL_ALIAS,
        "version": v,
        "uri": MODEL_URI,
        "features_requises": [
            "ppv", "ph", "prix_br", "ecart_br", "dosage",
            "generique", "nb_meme_dci", "injectable", "comprime"
        ]
    }

@app.post("/predict", response_model=PredictionResponse)
def predict(data: MedicamentInput):
    m, v = get_model()
    if m is None:
        raise HTTPException(status_code=503, detail="Service non disponible : modèle absent")
    
    features_order = [
        "ppv", "ph", "prix_br", "ecart_br", "dosage",
        "generique", "nb_meme_dci", "injectable", "comprime"
    ]
    df_in = pd.DataFrame([data.model_dump()])[features_order]
    
    try:
        proba = float(m.predict_proba(df_in)[0, 1])
        pred = int(m.predict(df_in)[0])
        decision_str = "NON REMBOURSE" if pred == 1 else "REMBOURSE"
        
        return PredictionResponse(
            prediction=pred,
            decision=decision_str,
            probabilite_non_rembourse=round(proba, 4),
            modele=f"{MODEL_NAME}@{MODEL_ALIAS}",
            version=str(v)
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur d'inférence : {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("servir:app", host="127.0.0.1", port=8000, reload=False)


from pathlib import Path
import json
import math

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field


# --------------------------------------------------
# 1. Project paths and configuration
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
MODEL_PATH = PROJECT_ROOT / "MODELS" / "deployment_model.joblib"
CONFIG_PATH = PROJECT_ROOT / "MODELS" / "deployment_config.json"

if not MODEL_PATH.exists():
    raise FileNotFoundError(f"Model file not found: {MODEL_PATH}")

if not CONFIG_PATH.exists():
    raise FileNotFoundError(f"Configuration file not found: {CONFIG_PATH}")

with CONFIG_PATH.open("r", encoding="utf-8") as file:
    CONFIG = json.load(file)

MODEL = joblib.load(MODEL_PATH)

FEATURE_COLUMNS = CONFIG["feature_columns"]
THRESHOLD = float(CONFIG["classification_threshold"])

if len(FEATURE_COLUMNS) != 30:
    raise RuntimeError(
        f"Expected 30 features, found {len(FEATURE_COLUMNS)}."
    )

if not 0 < THRESHOLD < 1:
    raise RuntimeError("The classification threshold is invalid.")


# --------------------------------------------------
# 2. Create the FastAPI application
# --------------------------------------------------

app = FastAPI(
    title="Student Dropout Early-Warning API",
    description=(
        "A machine-learning API that estimates dropout risk "
        "from student data. Predictions support screening and "
        "should not be treated as certain outcomes."
    ),
    version="1.0.0",
)


# --------------------------------------------------
# 3. Define the request format
# --------------------------------------------------

class PredictionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    features: dict[str, float | int] = Field(
        ...,
        description=(
            "All 30 model features, using the exact feature "
            "names in deployment_config.json."
        ),
    )


# --------------------------------------------------
# 4. Health-check endpoint
# --------------------------------------------------

@app.get("/")
def home():
    return {
        "message": "Student Dropout Early-Warning API is running.",
        "status": "online",
        "model": CONFIG["model_name"],
        "features_required": len(FEATURE_COLUMNS),
        "threshold": THRESHOLD,
        "documentation": "/docs",
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "model_loaded": MODEL is not None,
        "configuration_loaded": bool(FEATURE_COLUMNS),
    }


# --------------------------------------------------
# 5. Prediction endpoint
# --------------------------------------------------

@app.post("/predict")
def predict_dropout(request: PredictionRequest):
    supplied = request.features

    missing = sorted(set(FEATURE_COLUMNS) - set(supplied))
    unexpected = sorted(set(supplied) - set(FEATURE_COLUMNS))

    if missing or unexpected:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "The supplied features do not match the model.",
                "missing_features": missing,
                "unexpected_features": unexpected,
            },
        )

    # Reject NaN and infinity before model prediction.
    for name, value in supplied.items():
        if not math.isfinite(float(value)):
            raise HTTPException(
                status_code=422,
                detail=f"Feature '{name}' must be a finite number.",
            )

    # Preserve the exact feature order used by the model.
    row = {name: supplied[name] for name in FEATURE_COLUMNS}
    student_data = pd.DataFrame([row], columns=FEATURE_COLUMNS)

    try:
        probability = float(MODEL.predict_proba(student_data)[0][1])
    except (ValueError, TypeError) as error:
        raise HTTPException(
            status_code=422,
            detail=f"Unable to process the supplied feature values: {error}",
        ) from error

    predicted_dropout = probability >= THRESHOLD

    return {
        "model": CONFIG["model_name"],
        "dropout_probability": round(probability, 4),
        "dropout_probability_percent": round(probability * 100, 2),
        "threshold": THRESHOLD,
        "predicted_class": 1 if predicted_dropout else 0,
        "risk_label": "At risk" if predicted_dropout else "Lower risk",
        "interpretation": (
            "The estimated dropout probability meets or exceeds "
            "the screening threshold. Review the student's situation."
            if predicted_dropout
            else
            "The estimated dropout probability is below the screening "
            "threshold. This does not guarantee student retention."
        ),
        "disclaimer": (
            "This is a decision-support estimate, not a certainty. "
            "It should not be used as the sole basis for decisions "
            "about a student."
        ),
    }
python -m uvicorn main:app --reload
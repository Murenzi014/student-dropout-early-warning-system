import json
import math
from pathlib import Path

from sqlalchemy import select

from extensions import db
from models import Prediction, Student, SystemSetting
from services.alert_service import create_alert_for_prediction
from services.audit_service import record_audit


PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = PROJECT_ROOT / "models" / "deployment_model.joblib"
CONFIG_PATH = PROJECT_ROOT / "models" / "deployment_config.json"


class ModelUnavailableError(Exception):
    pass


def get_model_contract():
    if not MODEL_PATH.is_file() or not CONFIG_PATH.is_file():
        raise ModelUnavailableError("The trained model artifact is not installed")
    try:
        contract = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        if not contract.get("feature_columns") or not contract.get("model_name"):
            raise ValueError("Model configuration is incomplete")
        return contract
    except (OSError, ValueError, TypeError) as error:
        raise ModelUnavailableError("The model configuration is invalid") from error


def get_predictions():
    items = db.session.scalars(select(Prediction).order_by(Prediction.prediction_timestamp.desc())).all()
    return [item.to_dict() for item in items]


def create_prediction(student_id, features):
    import joblib
    import pandas as pd

    contract = get_model_contract()
    expected = contract["feature_columns"]
    supplied = set(features)
    missing = sorted(set(expected) - supplied)
    unexpected = sorted(supplied - set(expected))
    if missing or unexpected:
        raise ValueError({"missing_features": missing, "unexpected_features": unexpected})
    for name in expected:
        value = features[name]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
            raise ValueError({"feature": name, "message": "must be a finite number"})

    student = db.session.get(Student, int(student_id)) if str(student_id).isdigit() else None
    if student is None:
        student = db.session.scalar(select(Student).where(Student.student_number == str(student_id)))
    if student is None:
        raise LookupError("Student not found")

    try:
        model = joblib.load(MODEL_PATH)
        sample = pd.DataFrame([{name: features[name] for name in expected}], columns=expected)
        positive_index = list(model.classes_).index(contract.get("positive_class", 1))
        probability = float(model.predict_proba(sample)[0][positive_index])
    except (OSError, ValueError, ImportError, AttributeError) as error:
        raise ModelUnavailableError("The model artifact could not be loaded or used") from error

    threshold = float(contract["classification_threshold"])
    moderate_threshold = 0.3
    configured_threshold = db.session.get(SystemSetting, "risk_moderate_threshold")
    if configured_threshold:
        moderate_threshold = float(configured_threshold.value)
    risk_level = "High" if probability >= threshold else "Moderate" if probability >= moderate_threshold else "Low"
    prediction = Prediction(
        student_id=student.id,
        probability=probability,
        risk_level=risk_level,
        model_version=contract["model_name"],
    )
    db.session.add(prediction)
    db.session.flush()
    create_alert_for_prediction(prediction)
    record_audit("prediction_created", "prediction", prediction.id, {"risk_level": risk_level})
    db.session.commit()
    return prediction.to_dict()

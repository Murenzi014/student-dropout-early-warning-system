from sqlalchemy import select

from extensions import db
from models import Alert, Prediction
from services.audit_service import record_audit


def get_alerts():
    alerts = db.session.scalars(select(Alert).order_by(Alert.created_at.desc())).all()
    return [alert.to_dict() for alert in alerts]


def update_alert(alert_id, payload):
    alert = db.session.get(Alert, int(alert_id)) if str(alert_id).isdigit() else None
    if alert is None or payload.get("review_status") not in {"Open", "In Review", "Resolved", "Closed"}:
        return None
    alert.review_status = payload["review_status"]
    record_audit("alert_status_updated", "alert", alert.id, {"review_status": alert.review_status})
    db.session.commit()
    return alert.to_dict()


def create_alert_for_prediction(prediction):
    if prediction.risk_level == "Low":
        return None
    alert = Alert(
        student_id=prediction.student_id,
        priority="High" if prediction.risk_level == "High" else "Medium",
    )
    db.session.add(alert)
    db.session.commit()
    return alert

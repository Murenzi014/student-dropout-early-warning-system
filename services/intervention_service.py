from datetime import date

from sqlalchemy import select

from extensions import db
from models import Intervention, Student
from services.audit_service import record_audit


def get_interventions():
    items = db.session.scalars(select(Intervention).order_by(Intervention.start_date.desc())).all()
    return [item.to_dict() for item in items]


def create_intervention(payload):
    student = db.session.scalar(select(Student).where(Student.student_number == payload["student_number"].strip()))
    if student is None:
        return None
    start_date = date.fromisoformat(payload["start_date"])
    follow_up_date = date.fromisoformat(payload["follow_up_date"]) if payload.get("follow_up_date") else None
    if follow_up_date and follow_up_date < start_date:
        raise ValueError("Follow-up date must not precede the start date")
    intervention = Intervention(
        student_id=student.id,
        assigned_to=payload["assigned_to"].strip(),
        intervention_type=payload["type"].strip(),
        status="Planned",
        start_date=start_date,
        follow_up_date=follow_up_date,
    )
    db.session.add(intervention)
    db.session.flush()
    record_audit("intervention_created", "intervention", intervention.id)
    db.session.commit()
    return intervention.to_dict()


def update_intervention(intervention_id, payload):
    item = db.session.get(Intervention, int(intervention_id)) if str(intervention_id).isdigit() else None
    if item is None:
        return None
    allowed_statuses = {"Planned", "In Progress", "Completed", "Follow-up Required"}
    if "status" in payload:
        if payload["status"] not in allowed_statuses:
            raise ValueError("Invalid intervention status")
        item.status = payload["status"]
    if "assigned_to" in payload:
        item.assigned_to = str(payload["assigned_to"]).strip()
    record_audit("intervention_updated", "intervention", item.id, {"status": item.status})
    db.session.commit()
    return item.to_dict()

from collections import Counter

from sqlalchemy import select

from extensions import db
from models import Prediction, Student


def get_reports():
    students = db.session.scalars(select(Student)).all()
    predictions = db.session.scalars(select(Prediction).order_by(Prediction.prediction_timestamp.desc())).all()
    latest_by_student = {}
    for prediction in predictions:
        latest_by_student.setdefault(prediction.student_id, prediction)
    risk_counts = Counter(item.risk_level for item in latest_by_student.values())
    programme_data = {}
    for student in students:
        prediction = latest_by_student.get(student.id)
        if prediction:
            values = programme_data.setdefault(student.programme, [0, 0])
            values[1] += 1
            values[0] += prediction.risk_level in {"High", "Moderate"}
    return {
        "risk_distribution": [
            {"name": label, "value": risk_counts[level]}
            for label, level in (("Low", "Low"), ("Moderate", "Moderate"), ("High", "High"))
        ],
        "risk_trends": [],
        "programme_comparison": [
            {"programme": name, "assessed": counts[1], "risk": round(100 * counts[0] / counts[1]) if counts[1] else 0}
            for name, counts in sorted(programme_data.items())
        ],
    }

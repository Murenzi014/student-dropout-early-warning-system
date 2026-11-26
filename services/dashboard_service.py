
from collections import Counter, defaultdict

from sqlalchemy import case, desc, func, select

from extensions import db
from models import Alert, Intervention, Prediction, Student


def get_dashboard_summary():
    # Identify the latest prediction for each student.
    ranked_predictions = (
        select(
            Prediction.id.label("prediction_id"),
            Prediction.student_id.label("student_id"),
            Prediction.risk_level.label("risk_level"),
            Prediction.prediction_timestamp.label("prediction_timestamp"),
            func.row_number()
            .over(
                partition_by=Prediction.student_id,
                order_by=(
                    desc(Prediction.prediction_timestamp),
                    desc(Prediction.id),
                ),
            )
            .label("row_number"),
        )
        .subquery()
    )

    latest_predictions = (
        select(
            ranked_predictions.c.prediction_id,
            ranked_predictions.c.student_id,
            ranked_predictions.c.risk_level,
            ranked_predictions.c.prediction_timestamp,
        )
        .where(ranked_predictions.c.row_number == 1)
        .subquery()
    )

    # Count students directly in PostgreSQL.
    total_students = db.session.scalar(
        select(func.count(Student.id))
    ) or 0

    # Calculate risk distribution using only the latest predictions.
    risk_rows = db.session.execute(
        select(
            latest_predictions.c.risk_level,
            func.count().label("total"),
        ).group_by(latest_predictions.c.risk_level)
    ).all()

    risk_counts = Counter({
        level: count for level, count in risk_rows
    })

    # Calculate risk percentages by programme.
    programme_rows = db.session.execute(
        select(
            Student.programme,
            func.count().label("total"),
            func.sum(
                case(
                    (
                        latest_predictions.c.risk_level.in_(
                            ("High", "Moderate")
                        ),
                        1,
                    ),
                    else_=0,
                )
            ).label("higher_risk"),
        )
        .join(
            latest_predictions,
            latest_predictions.c.student_id == Student.id,
        )
        .group_by(Student.programme)
    ).all()

    programme_counts = [
        {
            "programme": programme,
            "value": round(100 * higher_risk / total) if total else 0,
        }
        for programme, total, higher_risk in programme_rows
    ]

    # Calculate monthly high-risk prediction trends.
    trend_rows = db.session.execute(
        select(
            func.date_trunc(
                "month",
                latest_predictions.c.prediction_timestamp,
            ).label("month"),
            func.sum(
                case(
                    (latest_predictions.c.risk_level == "High", 1),
                    else_=0,
                )
            ).label("high_risk"),
        )
        .group_by("month")
        .order_by("month")
    ).all()

    trend_labels = [
        month.strftime("%b %Y")
        for month, _ in trend_rows
    ]

    trend_values = [
        high_risk or 0
        for _, high_risk in trend_rows
    ]

    # Calculate intervention statistics in PostgreSQL.
    intervention_rows = db.session.execute(
        select(
            Intervention.status,
            func.count().label("total"),
        )
        .group_by(Intervention.status)
    ).all()

    intervention_counts = Counter({
        status: count
        for status, count in intervention_rows
    })

    # Retrieve only the five most recent alerts.
    recent_alert_rows = db.session.execute(
        select(
            Student.student_number,
            Alert.priority,
            Alert.review_status,
            Alert.created_at,
        )
        .join(Student, Alert.student_id == Student.id)
        .order_by(
            desc(Alert.created_at),
            desc(Alert.id),
        )
        .limit(5)
    ).all()

    # Retrieve only the five most recent predictions.
    recent_prediction_rows = db.session.execute(
        select(
            Student.student_number,
            Prediction.prediction_timestamp,
            Prediction.probability,
            Prediction.risk_level,
        )
        .join(Student, Prediction.student_id == Student.id)
        .order_by(
            desc(Prediction.prediction_timestamp),
            desc(Prediction.id),
        )
        .limit(5)
    ).all()

    return {
        "totals": {
            "students": total_students,
            "higher_risk": risk_counts["High"],
            "moderate_risk": risk_counts["Moderate"],
            "lower_risk": risk_counts["Low"],
            "follow_up_required": intervention_counts[
                "Follow-up Required"
            ],
        },
        "risk_distribution": [
            {"label": label, "value": risk_counts[level]}
            for label, level in (
                ("Low", "Low"),
                ("Moderate", "Moderate"),
                ("High", "High"),
            )
        ],
        "trend_labels": trend_labels,
        "trend_values": trend_values,
        "risk_by_programme": programme_counts,
        "recent_alerts": [
            {
                "student": student_number,
                "priority": priority,
                "risk": review_status,
                "time": created_at.strftime("%Y-%m-%d"),
            }
            for student_number, priority, review_status, created_at
            in recent_alert_rows
        ],
        "recent_predictions": [
            {
                "student": student_number,
                "time": timestamp.strftime("%Y-%m-%d %H:%M"),
                "probability": probability,
                "status": risk_level,
            }
            for student_number, timestamp, probability, risk_level
            in recent_prediction_rows
        ],
        "intervention_activity": [
            {"name": status, "count": count}
            for status, count in sorted(intervention_counts.items())
        ],
    }

from flask import Blueprint, jsonify, render_template, request
from sqlalchemy import select

from extensions import db
from models import AcademicRecord, Student
from security import roles_required
from services.audit_service import record_audit

academic_records_bp = Blueprint("academic_records", __name__)


@academic_records_bp.route("/academic-records")
def index():
    records = db.session.scalars(select(AcademicRecord).order_by(AcademicRecord.created_at.desc())).all()
    return render_template("academic_records.html", records=[record.to_dict() for record in records])


@academic_records_bp.route("/api/academic-records")
def api_records():
    records = db.session.scalars(select(AcademicRecord).order_by(AcademicRecord.created_at.desc())).all()
    return jsonify({"success": True, "data": [record.to_dict() for record in records]})


@academic_records_bp.route("/api/academic-records", methods=["POST"])
@roles_required("Administrator", "Registrar")
def create_record():
    payload = request.get_json(silent=True) or {}
    try:
        student = db.session.scalar(select(Student).where(Student.student_number == str(payload["student_number"]).strip()))
        period = str(payload["academic_period"]).strip()
        gpa = float(payload["gpa"])
        credits = int(payload["credits_earned"])
        failed_courses = int(payload["failed_courses"])
        attendance = float(payload["attendance_rate"])
        if student is None:
            return jsonify({"success": False, "error": "Student not found"}), 404
        if not period or not 0 <= gpa <= 4 or credits < 0 or failed_courses < 0 or not 0 <= attendance <= 100:
            raise ValueError
    except (KeyError, TypeError, ValueError):
        return jsonify({"success": False, "error": "Provide valid student, period, GPA (0-4), credits, failed courses, and attendance (0-100)"}), 400
    record = AcademicRecord(
        student_id=student.id,
        academic_period=period,
        gpa=gpa,
        credits_earned=credits,
        failed_courses=failed_courses,
        attendance_rate=attendance,
    )
    student.gpa = gpa
    db.session.add(record)
    db.session.flush()
    record_audit("academic_record_created", "academic_record", record.id)
    db.session.commit()
    return jsonify({"success": True, "data": record.to_dict()}), 201

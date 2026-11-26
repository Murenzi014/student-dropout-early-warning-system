from flask import Blueprint, jsonify, render_template, request
from sqlalchemy import select

from extensions import db
from models import AcademicRecord, Student
from models import Intervention, Prediction
from security import roles_required
from services.student_service import create_student, get_student_by_id, get_students, update_student

students_bp = Blueprint("students", __name__)


@students_bp.route("/students")
def list_students():
    items = get_students(request.args.get("q", ""))
    return render_template("students.html", students=items)


@students_bp.route("/students/<student_id>")
def student_detail(student_id):
    student = get_student_by_id(student_id)
    if student is None:
        return render_template("errors/404.html"), 404
    model_student = db.session.get(Student, int(student["id"]))
    latest_prediction = db.session.scalar(
        select(Prediction).where(Prediction.student_id == model_student.id).order_by(Prediction.prediction_timestamp.desc())
    )
    interventions = db.session.scalars(
        select(Intervention).where(Intervention.student_id == model_student.id).order_by(Intervention.start_date.desc())
    ).all()
    return render_template(
        "student_detail.html",
        student=student,
        latest_prediction=latest_prediction.to_dict() if latest_prediction else None,
        interventions=[item.to_dict() for item in interventions],
    )


@students_bp.route("/api/students")
def api_students():
    return jsonify({"success": True, "data": get_students(request.args.get("q", ""))})


@students_bp.route("/api/students", methods=["POST"])
@roles_required("Administrator", "Registrar")
def create_student_api():
    payload = request.get_json(silent=True) or {}
    required = ("student_number", "name", "programme", "study_year")
    if any(not payload.get(key) for key in required):
        return jsonify({"success": False, "error": "student_number, name, programme, and study_year are required"}), 400
    try:
        study_year = int(payload["study_year"])
        gpa = float(payload["gpa"]) if payload.get("gpa") not in (None, "") else None
        if not 1 <= study_year <= 12 or (gpa is not None and not 0 <= gpa <= 4):
            raise ValueError
        return jsonify({"success": True, "data": create_student(payload)}), 201
    except ValueError:
        db.session.rollback()
        return jsonify({"success": False, "error": "study_year must be 1-12 and GPA must be 0-4"}), 400
    except Exception:
        db.session.rollback()
        return jsonify({"success": False, "error": "Student number already exists or data is invalid"}), 409


@students_bp.route("/api/students/<student_id>", methods=["PUT"])
@roles_required("Administrator", "Registrar")
def update_student_api(student_id):
    payload = request.get_json(silent=True) or {}
    student = db.session.get(Student, int(student_id)) if student_id.isdigit() else None
    if student is None:
        return jsonify({"success": False, "error": "Student not found"}), 404
    try:
        if "study_year" in payload and not 1 <= int(payload["study_year"]) <= 12:
            raise ValueError
        if "gpa" in payload and payload["gpa"] not in (None, "") and not 0 <= float(payload["gpa"]) <= 4:
            raise ValueError
        return jsonify({"success": True, "data": update_student(student, payload)})
    except ValueError:
        db.session.rollback()
        return jsonify({"success": False, "error": "study_year must be 1-12 and GPA must be 0-4"}), 400


@students_bp.route("/api/students/<student_id>")
def api_student_detail(student_id):
    student = get_student_by_id(student_id)
    if student is None:
        return jsonify({"success": False, "error": "Student not found"}), 404
    return jsonify({"success": True, "data": student})


@students_bp.route("/api/students/<int:student_id>/academic-records")
def api_student_records(student_id):
    if db.session.get(Student, student_id) is None:
        return jsonify({"success": False, "error": "Student not found"}), 404
    records = db.session.scalars(
        select(AcademicRecord).where(AcademicRecord.student_id == student_id).order_by(AcademicRecord.created_at.desc())
    ).all()
    return jsonify({"success": True, "data": [record.to_dict() for record in records]})


from sqlalchemy import select

from extensions import db
from models import Student
from services.audit_service import record_audit


def get_students(query=None):
    statement = select(Student)
    if query and query.strip():
        term = f"%{query.strip()}%"
        statement = statement.where(Student.student_number.ilike(term) | Student.name.ilike(term) | Student.programme.ilike(term))
    students = db.session.scalars(statement.order_by(Student.student_number)).all()
    return [student.to_dict() for student in students]


def get_student_by_id(student_id):
    student = db.session.get(Student, student_id) if str(student_id).isdigit() else None
    if student is None:
        student = db.session.scalar(select(Student).where(Student.student_number == str(student_id)))
    return student.to_dict() if student else None


def create_student(payload):
    student = Student(
        student_number=payload["student_number"].strip(),
        name=payload["name"].strip(),
        programme=payload["programme"].strip(),
        study_year=int(payload["study_year"]),
        gpa=float(payload["gpa"]) if payload.get("gpa") not in (None, "") else None,
        status=payload.get("status", "Active"),
    )
    db.session.add(student)
    db.session.flush()
    record_audit("student_created", "student", student.id)
    db.session.commit()
    return student.to_dict()


def update_student(student, payload):
    for field in ("name", "programme", "status"):
        if field in payload:
            setattr(student, field, str(payload[field]).strip())
    if "study_year" in payload:
        student.study_year = int(payload["study_year"])
    if "gpa" in payload:
        student.gpa = float(payload["gpa"]) if payload["gpa"] not in (None, "") else None
    record_audit("student_updated", "student", student.id)
    db.session.commit()
    return student.to_dict()

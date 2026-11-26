from extensions import db


class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_number = db.Column(db.String(50), unique=True, nullable=False, index=True)
    name = db.Column(db.String(255), nullable=False)
    programme = db.Column(db.String(180), nullable=False)
    study_year = db.Column(db.Integer, nullable=False)
    gpa = db.Column(db.Float)
    status = db.Column(db.String(30), nullable=False, default="Active")
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.now())
    academic_records = db.relationship("AcademicRecord", back_populates="student", cascade="all, delete-orphan")
    predictions = db.relationship("Prediction", back_populates="student", cascade="all, delete-orphan")

    def to_dict(self):
        latest = max(self.predictions, key=lambda item: item.prediction_timestamp, default=None)
        return {
            "id": self.id,
            "student_number": self.student_number,
            "name": self.name,
            "programme": self.programme,
            "study_year": self.study_year,
            "gpa": self.gpa,
            "status": self.status,
            "risk_category": latest.risk_level if latest else "Not assessed",
        }


class AcademicRecord(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"), nullable=False, index=True)
    academic_period = db.Column(db.String(80), nullable=False)
    gpa = db.Column(db.Float)
    credits_earned = db.Column(db.Integer)
    failed_courses = db.Column(db.Integer)
    attendance_rate = db.Column(db.Float)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.now())
    student = db.relationship("Student", back_populates="academic_records")

    def to_dict(self):
        return {
            "id": self.id,
            "student_id": self.student_id,
            "student_number": self.student.student_number,
            "academic_period": self.academic_period,
            "gpa": self.gpa,
            "credits_earned": self.credits_earned,
            "failed_courses": self.failed_courses,
            "attendance_rate": self.attendance_rate,
            "status": "Recorded",
        }


class Prediction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"), nullable=False, index=True)
    probability = db.Column(db.Float, nullable=False)
    risk_level = db.Column(db.String(20), nullable=False)
    model_version = db.Column(db.String(120), nullable=False)
    prediction_timestamp = db.Column(db.DateTime, nullable=False, server_default=db.func.now())
    student = db.relationship("Student", back_populates="predictions")

    def to_dict(self):
        return {
            "id": self.id,
            "student_id": self.student_id,
            "student_number": self.student.student_number,
            "probability": self.probability,
            "risk_level": self.risk_level,
            "model_version": self.model_version,
            "prediction_timestamp": self.prediction_timestamp.isoformat(),
        }


class Alert(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"), nullable=False, index=True)
    priority = db.Column(db.String(20), nullable=False)
    review_status = db.Column(db.String(30), nullable=False, default="Open")
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.now())
    student = db.relationship("Student")

    def to_dict(self):
        return {
            "id": self.id,
            "student_id": self.student_id,
            "student_number": self.student.student_number,
            "priority": self.priority,
            "review_status": self.review_status,
            "programme": self.student.programme,
            "date": self.created_at.date().isoformat(),
        }


class Intervention(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"), nullable=False, index=True)
    assigned_to = db.Column(db.String(255), nullable=False)
    intervention_type = db.Column(db.String(120), nullable=False)
    status = db.Column(db.String(30), nullable=False, default="Planned")
    start_date = db.Column(db.Date, nullable=False)
    follow_up_date = db.Column(db.Date)
    student = db.relationship("Student")

    def to_dict(self):
        return {
            "id": self.id,
            "student_id": self.student_id,
            "student_number": self.student.student_number,
            "assigned_to": self.assigned_to,
            "type": self.intervention_type,
            "status": self.status,
            "start_date": self.start_date.isoformat(),
            "follow_up_date": self.follow_up_date.isoformat() if self.follow_up_date else "",
        }


class SystemSetting(db.Model):
    key = db.Column(db.String(120), primary_key=True)
    value = db.Column(db.String(255), nullable=False)


class AuditLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    actor_user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    action = db.Column(db.String(120), nullable=False)
    entity_type = db.Column(db.String(80), nullable=False)
    entity_id = db.Column(db.String(120))
    metadata_json = db.Column(db.JSON, nullable=False, default=dict)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.now())
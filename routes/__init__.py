from routes.academic_records import academic_records_bp
from routes.alerts import alerts_bp
from routes.auth import auth_bp
from routes.dashboard import dashboard_bp
from routes.interventions import interventions_bp
from routes.predictions import predictions_bp
from routes.reports import reports_bp
from routes.settings import settings_bp
from routes.students import students_bp
from routes.users import users_bp


def register_blueprints(app):
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(students_bp)
    app.register_blueprint(academic_records_bp)
    app.register_blueprint(predictions_bp)
    app.register_blueprint(alerts_bp)
    app.register_blueprint(interventions_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(settings_bp)

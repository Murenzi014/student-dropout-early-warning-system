from flask import Blueprint, jsonify, render_template

from services.dashboard_service import get_dashboard_summary


dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard")
def index():
    return render_template("dashboard.html", dashboard=get_dashboard_summary())


@dashboard_bp.route("/api/dashboard")
def api_dashboard():
    return jsonify({"success": True, "data": get_dashboard_summary()})

from flask import Blueprint, jsonify, render_template, request

from extensions import db
from security import roles_required
from services.intervention_service import create_intervention, get_interventions, update_intervention

interventions_bp = Blueprint("interventions", __name__)


@interventions_bp.route("/interventions")
def index():
    return render_template("interventions.html", interventions=get_interventions())


@interventions_bp.route("/api/interventions")
def api_interventions():
    return jsonify({"success": True, "data": get_interventions()})


@interventions_bp.route("/api/interventions", methods=["POST"])
@roles_required("Administrator", "Registrar", "Lecturer", "Academic Advisor")
def api_create_intervention():
    payload = request.get_json(silent=True) or {}
    required = ("student_number", "assigned_to", "type", "start_date")
    if any(not payload.get(key) for key in required):
        return jsonify({"success": False, "error": "student_number, assigned_to, type, and start_date are required"}), 400
    try:
        created = create_intervention(payload)
    except ValueError as error:
        db.session.rollback()
        return jsonify({"success": False, "error": str(error)}), 400
    if created is None:
        return jsonify({"success": False, "error": "Student not found"}), 404
    return jsonify({"success": True, "data": created}), 201


@interventions_bp.route("/api/interventions/<intervention_id>", methods=["PUT"])
@roles_required("Administrator", "Registrar", "Lecturer", "Academic Advisor")
def api_update_intervention(intervention_id):
    payload = request.get_json(silent=True) or {}
    if not payload:
        return jsonify({"success": False, "error": "No update payload provided"}), 400
    try:
        updated = update_intervention(intervention_id, payload)
    except ValueError as error:
        return jsonify({"success": False, "error": str(error)}), 400
    if updated is None:
        return jsonify({"success": False, "error": "Intervention not found"}), 404
    return jsonify({"success": True, "data": updated})

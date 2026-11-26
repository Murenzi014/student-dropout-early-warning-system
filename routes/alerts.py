from flask import Blueprint, jsonify, render_template, request

from services.alert_service import get_alerts, update_alert

alerts_bp = Blueprint("alerts", __name__)


@alerts_bp.route("/alerts")
def index():
    return render_template("alerts.html", alerts=get_alerts())


@alerts_bp.route("/api/alerts")
def api_alerts():
    return jsonify({"success": True, "data": get_alerts()})


@alerts_bp.route("/api/alerts/<alert_id>", methods=["PATCH"])
def api_update_alert(alert_id):
    payload = request.get_json(silent=True) or {}
    if set(payload) != {"review_status"}:
        return jsonify({"success": False, "error": "review_status is required"}), 400
    if payload["review_status"] not in {"Open", "In Review", "Resolved", "Closed"}:
        return jsonify({"success": False, "error": "Invalid review_status"}), 400
    updated = update_alert(alert_id, payload)
    if updated is None:
        return jsonify({"success": False, "error": "Alert not found"}), 404
    return jsonify({"success": True, "data": updated})

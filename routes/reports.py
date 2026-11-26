import csv
from io import StringIO

from flask import Blueprint, Response, jsonify, render_template

from services.reporting_service import get_reports

reports_bp = Blueprint("reports", __name__)


@reports_bp.route("/reports")
def index():
    return render_template("reports.html", reports=get_reports())


@reports_bp.route("/api/reports")
def api_reports():
    return jsonify({"success": True, "data": get_reports()})


@reports_bp.route("/reports/export.csv")
def export_reports():
    report = get_reports()
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["Programme", "Students assessed", "At-risk share (%)"])
    for item in report["programme_comparison"]:
        writer.writerow([item["programme"], item["assessed"], item["risk"]])
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=student-risk-report.csv"},
    )

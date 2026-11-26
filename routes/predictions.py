from flask import Blueprint, jsonify, render_template, request

from services.prediction_service import ModelUnavailableError, create_prediction, get_model_contract, get_predictions

predictions_bp = Blueprint("predictions", __name__)


@predictions_bp.route("/predictions")
def index():
    try:
        contract = get_model_contract()
    except ModelUnavailableError:
        contract = None
    return render_template("predictions.html", predictions=get_predictions(), contract=contract)


@predictions_bp.route("/api/predictions")
def api_predictions():
    return jsonify({"success": True, "data": get_predictions()})


@predictions_bp.route("/api/predictions", methods=["POST"])
def create_api_prediction():
    data = request.get_json(silent=True) or {}
    student_id = data.get("student_id")
    features = data.get("features")
    if not student_id or not isinstance(features, dict):
        return jsonify({"success": False, "error": "student_id and a features object are required"}), 400
    try:
        result = create_prediction(student_id, features)
    except ValueError as error:
        details = error.args[0] if error.args else "Invalid feature data"
        return jsonify({"success": False, "error": "Feature validation failed", "details": details}), 422
    except LookupError as error:
        return jsonify({"success": False, "error": str(error)}), 404
    except ModelUnavailableError as error:
        return jsonify({"success": False, "error": str(error)}), 503
    return jsonify({"success": True, "data": result}), 201


@predictions_bp.route("/api/predictions/contract")
def api_prediction_contract():
    try:
        contract = get_model_contract()
    except ModelUnavailableError as error:
        return jsonify({"success": False, "error": str(error)}), 503
    return jsonify({
        "success": True,
        "data": {
            "model_name": contract["model_name"],
            "feature_columns": contract["feature_columns"],
            "categorical_features": contract["categorical_features"],
            "numerical_features": contract["numerical_features"],
            "threshold": contract["classification_threshold"],
        },
    })

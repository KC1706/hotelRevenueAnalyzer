from flask import Blueprint, jsonify, request

from services.metrics_service import fetch_metrics_data, transform_metrics_data, fetch_pickup_report
from services.ai_service import analyze_with_gpt
from services.recommendation_service import generate_recommendations
from utils.params import get_common_params
from utils.logger import get_logger


analytics_bp = Blueprint("analytics", __name__)
logger = get_logger(__name__)


@analytics_bp.route("/analyze", methods=["POST"])
def analyze():
    """Main analysis endpoint for hotel metrics"""
    try:
        logger.info("Received analysis request")
        request_data = request.get_json() or {}

        # Get common parameters from request
        params = get_common_params({
            "channel": request.args.get("channel", request_data.get("channel", "All")),
            "property": request.args.get("property", request_data.get("property", "All")),
            "city": request.args.get("city", request_data.get("city", "All")),
        })

        # Validate request
        required_fields = ["query", "reportType", "channel", "property", "city"]
        if not all(field in request_data for field in required_fields):
            return jsonify({
                "error": "Missing required fields",
                "required": required_fields,
            }), 400

        logger.info(f"Fetching metrics data with params: {params}")
        metrics_data = fetch_metrics_data(params)
        logger.info("Successfully fetched all metrics data")

        # Transform data
        csv_data = transform_metrics_data(metrics_data.get("metrics", []))

        # Prepare context with common parameters
        context = request_data.get("context", {})
        context.update(params)

        # Get query from request
        query = request_data.get("query", "Provide an analysis of the current metrics and pickup trends.")

        logger.info("Sending data to GPT for analysis")
        analysis = analyze_with_gpt(
            csv_data=csv_data,
            query=query,
            context=context,
        )

        logger.info("Analysis completed successfully")
        return jsonify({
            "status": "success",
            "analysis": analysis,
            "metrics_data": metrics_data,
        })

    except Exception as e:
        logger.error(f"Error in analysis: {str(e)}", exc_info=True)
        return jsonify({
            "status": "error",
            "message": str(e),
        }), 500


@analytics_bp.route("/analyze/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


@analytics_bp.route("/analyze/recommendations", methods=["POST"])
def recommendations():
    try:
        body = request.get_json() or {}
        context = {
            "channel": body.get("channel", "All"),
            "property": body.get("property", "All"),
            "city": body.get("city", "All"),
        }
        recs = generate_recommendations(context)
        return jsonify({"status": "success", "recommendations": recs})
    except Exception as e:
        logger.error(f"Error generating recommendations: {str(e)}", exc_info=True)
        return jsonify({"status": "error", "message": str(e)}), 500



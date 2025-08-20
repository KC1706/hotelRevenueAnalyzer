from flask import Blueprint, jsonify, request
import io
import csv
import requests

from services.campaign_service import analyze_campaign_performance
from utils.logger import get_logger


campaign_bp = Blueprint("campaign", __name__)
from services.llm_service import generate_text

logger = get_logger(__name__)


@campaign_bp.route("/analyze/audit", methods=["POST"])
def audit_campaigns():
    """
    Analyze campaign performance based on the provided filters.
    Expected JSON body:
    {
        "startDate": "YYYY-MM-DD",
        "endDate": "YYYY-MM-DD",
        "cohort": "campaign",
        "platform": "meta",
        "client": ["Client1", "Client2"],
        "campaign": [],
        "groupBy": "campaign"
    }
    """
    try:
        data = request.get_json()

        # Validate required fields
        required_fields = ["startDate", "endDate"]
        missing_fields = [field for field in required_fields if field not in data]

        if missing_fields:
            return jsonify({
                "error": f"Missing required fields: {', '.join(missing_fields)}",
            }), 400

        # Set default values for optional fields
        data.setdefault("cohort", "campaign")
        data.setdefault("platform", "meta")
        data.setdefault("client", [])
        data.setdefault("campaign", [])
        data.setdefault("groupBy", "campaign")

        # Build the API URL with query parameters
        base_url = "http://13.203.126.248:3005/table_data.php"
        params = {
            "startDate": data["startDate"],
            "endDate": data["endDate"],
            "cohort": data["cohort"],
            "platform": data["platform"],
            "client": str(data["client"]),
            "campaign": str(data["campaign"]),
            "groupBy": data["groupBy"],
        }

        # Make the API request
        response = requests.get(base_url, params=params)
        response.raise_for_status()

        # Analyze the campaign data
        campaign_data = response.json()
        analysis = analyze_campaign_performance(campaign_data)

        # Convert campaign data to CSV (kept for future GPT use)
        try:
            if not campaign_data:
                raise ValueError("No campaign data available for analysis")

            fieldnames = set()
            for campaign in campaign_data:
                fieldnames.update(campaign.keys())
            fieldnames = sorted(fieldnames)

            output = io.StringIO()
            writer = csv.DictWriter(output, fieldnames=fieldnames, quoting=csv.QUOTE_NONNUMERIC)
            writer.writeheader()
            for campaign in campaign_data:
                row = {field: campaign.get(field, "") for field in fieldnames}
                writer.writerow(row)
            csv_content = output.getvalue()
            output.close()
            _ = csv_content  # silence linter for now
        except Exception as e:
            logger.error(f"Error generating CSV: {str(e)}")
            return jsonify({
                "status": "error",
                "message": f"Failed to generate CSV: {str(e)}",
            }), 500

        return jsonify({
            "status": "success",
            "campaign_data": campaign_data,
            "analysis": analysis,
        })

    except requests.exceptions.RequestException as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to fetch campaign data: {str(e)}",
        }), 500
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"An error occurred: {str(e)}",
        }), 500


@campaign_bp.route("/analyze/audit-campaign", methods=["POST"])
def audit_campaign():
    try:
        request_data = request.get_json()
        campaigns = request_data.get("campaigns", [])

        # Prepare prompt
        query = (
            "For the data set I provide, analyze the performance and give me a 3–4 point summary "
            "covering:\n\n1. *What's Working*\n2. *What's Not Working*\n3. *What Needs Attention or Improvement*\n\n"
            "Be sure to interpret metrics like CTR, CPC, CPM, conversions, and video views based on the "
            "objective of that campaign type, and return the result in a dict with campaign names as keys "
            "and the analysis as values."
        )

        analysis_text = generate_text(
            system=query,
            user=str(campaigns),
            model=None,
            temperature=0.7,
            max_tokens=1500,
        )

        result = {"status": "success", "analysis": analysis_text}
        return jsonify(result)

    except Exception as e:
        logger.error(f"Error in campaign analysis: {str(e)}", exc_info=True)
        return jsonify({"status": "error", "message": str(e)}), 500



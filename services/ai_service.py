from typing import Dict
from utils.logger import get_logger
from services.metrics_service import fetch_pickup_report
from services.llm_service import generate_text


logger = get_logger(__name__)


def analyze_with_gpt(csv_data: str, query: str, context: Dict) -> str:
    """Send data to GPT for analysis"""
    try:
        pickup_csv, _ = fetch_pickup_report(
            {
                "channel": context.get("channel", "All"),
                "property": context.get("property", "All"),
                "city": context.get("city", "All"),
            }
        )

        prompt = f"""
        You are a hotel data analyst. Please analyze the following hotel metrics data and provide insights.

        CONTEXT:
        - Property: {context.get('property', 'N/A')}
        - City: {context.get('city', 'N/A')}
        - Channel: {context.get('channel', 'All Channels')}
        - Report Type: {context.get('reportType', 'daily').capitalize()}

        USER QUERY: {query}

        METRICS DATA (in CSV format):
        {csv_data}

        PICKUP REPORT ANALYSIS:
        Please analyze the following pickup report data which shows booking trends and pickup patterns:
        {pickup_csv}
        """

        system_message = (
            "You are an expert hotel revenue management system. Your role is to analyze hotel metrics "
            "and provide specific, actionable recommendations to optimize revenue and occupancy. "
            "Always provide clear, concise recommendations with specific actions and expected outcomes."
        )

        # Use a lighter default model if provided to reduce quota impact
        return generate_text(
            system=system_message,
            user=prompt,
            model=None,  # override via GEMINI_MODEL env
            temperature=0.7,
            max_tokens=1500,
        )
    except Exception as e:
        logger.error(f"Error in GPT analysis: {str(e)}")
        return f"Error in analysis: {str(e)}"



from typing import Dict, List
from utils.logger import get_logger
from services.metrics_service import fetch_pickup_report
from services.llm_service import generate_text


logger = get_logger(__name__)


def generate_recommendations(context: Dict) -> List[str]:
    """Generate concise, actionable recommendations in the requested tone/style."""
    pickup_csv, _ = fetch_pickup_report(
        {
            "channel": context.get("channel", "All"),
            "property": context.get("property", "All"),
            "city": context.get("city", "All"),
        }
    )

    system = (
        "You are an expert hotel revenue manager. Return only recommendations as a JSON array of strings. "
        "Write each item as a short paragraph like the examples, starting with 'Recommendation' only when "
        "it is a general note; otherwise start directly with 'On <date>, current occupancy ...'. Be specific, "
        "actionable, and concise."
    )

    examples = (
        "Examples of tone and format:"\
        "\nOn 29th May, current occupancy is 15%. Based on historical data, if we go at this pace, we would be able to achieve 75% occupancy. To achieve the target of 95% occupancy, try dropping prices by 1 Million to increase occupancy."\
        "\n\nOn 29th May, current occupancy is 35%. Based on historical data, if we go at this pace, we would be able to achieve target occupancy. So try increasing price by 2 Million to gain higher ADR."\
        "\n\nOn 29th May, current occupancy is 35%. Based on historical data, if we go at this pace, we would be able to achieve target occupancy. So try increasing price by 2 Million between 12 p.m. and 4 p.m to gain higher ADR."\
        "\n\nFor next week, Deluxe Queen Room With Balcony is above 70% occupancy. This room category has highest cancellation among all. So confirm these bookings with customers to avoid last minute cancellations."
    )

    user = (
        f"Property: {context.get('property', 'All')} | City: {context.get('city', 'All')} | Channel: {context.get('channel', 'All')}\n"
        "Use the following pickup report CSV to ground your suggestions. If data is missing for an idea, skip that idea. "
        "Return a JSON array of 3-6 recommendation strings.\n\nPICKUP_CSV:\n" + pickup_csv
    )

    text = generate_text(
        system=system,
        user=f"{examples}\n\n{user}",
        model=None,  # override via GEMINI_MODEL env
        temperature=0.6,
        max_tokens=800,
    ) or "[]"
    try:
        import json

        data = json.loads(text)
        if isinstance(data, list):
            return [str(x) for x in data if x]
        # Fallback: single string to list
        return [str(text)]
    except Exception:
        logger.warning("Recommendation response was not valid JSON; returning as single-item list")
        return [text]



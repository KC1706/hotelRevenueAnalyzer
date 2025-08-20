from typing import Dict, List
import re
from utils.logger import get_logger
from services.metrics_service import fetch_pickup_report
from services.llm_service import generate_text


logger = get_logger(__name__)


def _split_recommendations(text: str) -> List[str]:
    """Split model output into separate recommendation paragraphs.
    - Split on 2+ newlines
    - Trim whitespace
    - Drop empties
    """
    parts = [p.strip() for p in re.split(r"\n{2,}", text) if p and p.strip()]
    return parts[:6]  # cap at 6


def generate_recommendations(context: Dict) -> List[str]:
    """Generate concise, actionable recommendations in the requested tone/style."""
    pickup_csv, _ = fetch_pickup_report(
        {
            "channel": context.get("channel", "All"),
            "property": context.get("property", "All"),
            "city": context.get("city", "All"),
        }
    )
    # Debug: log first few lines of the pickup CSV to verify alignment
    try:
        sample_lines = "\n".join(pickup_csv.splitlines()[:6]) if pickup_csv else "<empty>"
        logger.info(f"Pickup CSV sample:\n{sample_lines}")
    except Exception:
        pass

    system = (
        "You are an expert hotel revenue manager. Produce 3–6 ACTIONABLE recommendations. "
        "Write each as a short paragraph in plain text. DO NOT use bullets or numbering. DO NOT return JSON. "
        "Separate each recommendation with a blank line (two newlines). "
        "Start with 'Recommendation' only for general notes; otherwise start directly with 'On <date>, current occupancy ...'. "
        "Be specific about amounts, time windows, room types, and expected outcomes when grounded by data."
    )

    examples = (
        "Examples of tone and format:"\
        "\nRecommendation\nOn 29th May, current occupancy is 15%. Based on historical data, if we go at this pace, we would be able to achieve 75% occupancy. To achieve the target of 95% occupancy, try dropping prices by 1 Million to increase occupancy."\
        "\n\nRecommendation\nOn 29th May, current occupancy is 35%. Based on historical data, if we go at this pace, we would be able to achieve target occupancy. So try increasing price by 2 Million to gain higher ADR."\
        "\n\nOn 29th May, current occupancy is 35%. Based on historical data, if we go at this pace, we would be able to achieve target occupancy. So try increasing price by 2 Million between 12 p.m. and 4 p.m to gain higher ADR."\
        "\n\nFor next week, Deluxe Queen Room With Balcony is above 70% occupancy. This room category has highest cancellation among all. So confirm these bookings with customers to avoid last minute cancellations."
    )

    user = (
        f"Property: {context.get('property', 'All')} | City: {context.get('city', 'All')} | Channel: {context.get('channel', 'All')}\n"
        "Use the following pickup report CSV to ground your suggestions. If data is missing for an idea, skip that idea. "
        "Return ONLY 3–6 plain-text paragraphs separated by a blank line. No JSON, no lists, no headings beyond the word 'Recommendation' when appropriate.\n\nPICKUP_CSV:\n" + pickup_csv
    )

    text = generate_text(
        system=system,
        user=f"{examples}\n\n{user}",
        model=None,  # override via GEMINI_MODEL env
        temperature=0.5,
        max_tokens=900,
    ) or ""

    # Parse into a list of paragraphs
    recs = _split_recommendations(text) if text else []
    if not recs:
        # Fallback: return single paragraph if model gave one block
        return [text.strip()] if text.strip() else []
    return recs



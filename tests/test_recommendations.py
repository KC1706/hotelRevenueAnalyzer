import json
from services import recommendation_service as rs


def mock_generate_text(system, user, model=None, temperature=0.5, max_tokens=900):
    # Simulate the exact user-required style: 4 paragraphs separated by blank lines
    paragraphs = [
        "Recommendation\nOn 29th May, current occupancy is 15%. Based on historical data, if we go at this pace, we would be able to achieve 75% occupancy. To achieve the target of 95% occupancy, try dropping prices by 1 Million to increase occupancy",
        "Recommendation\nOn 29th May, current occupancy is 35%. Based on historical data, if we go at this pace, we would be able to achieve target occupancy. So try increasing price by 2 Million to gain higher ADR",
        "On 29th May, current occupancy is 35%. Based on historical data, if we go at this pace, we would be able to achieve target occupancy. So try increasing price by 2 Million between 12 p.m. and 4 p.m to gain higher ADR",
        "For next week, Deluxe Queen Room With Balcony is above 70% occupancy. This room category has highest cancellation among all. So confirm these bookings with customers to avoid last minute cancellations.",
    ]
    return "\n\n".join(paragraphs)


def mock_fetch_pickup_report(params):
    csv = "stay_date,day_of_week,occupancy_as_of_today\n2025-05-29,Thu,0.35\n"
    return csv, []


def run():
    # Monkeypatch service functions
    rs.generate_text = mock_generate_text
    rs.fetch_pickup_report = mock_fetch_pickup_report

    context = {"channel": "All", "property": "All", "city": "All"}
    recs = rs.generate_recommendations(context)

    print("COUNT:", len(recs))
    for i, r in enumerate(recs, 1):
        print(f"--- REC {i} ---")
        print(r)


if __name__ == "__main__":
    run()

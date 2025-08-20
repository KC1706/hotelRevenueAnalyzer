import requests
from typing import Dict, List, Any, Tuple
from datetime import datetime, timedelta
from utils.logger import get_logger


logger = get_logger(__name__)

BASE_URL = "http://13.203.126.248/api/v1/dashboard/metrics"
ENDPOINTS = {"metrics": ""}


def fetch_metrics_data(params: Dict[str, str]) -> Dict[str, Any]:
    """Fetch data from all metric endpoints with given query parameters"""
    all_data: Dict[str, Any] = {}
    for name, endpoint in ENDPOINTS.items():
        try:
            url = f"{BASE_URL}{endpoint}"
            logger.info(f"Fetching data from {url} with params: {params}")
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            all_data[name] = response.json()
            logger.info(f"Successfully fetched data for {name}")
        except Exception as e:
            logger.error(f"Error fetching {name}: {str(e)}")
            all_data[name] = {"error": str(e)}
    return all_data


def transform_metrics_data(data: List[Dict]) -> str:
    """Transform metrics data into CSV format"""
    if not data or not isinstance(data, list):
        return ""

    months = set()
    for item in data:
        if item.get("data") and isinstance(item["data"], list) and len(item["data"]) > 0:
            months.update(item["data"][0].keys())
    months = sorted(months, reverse=True)
    # Limit to last 6 months to control prompt size
    months = months[:6]

    csv_lines = ["Metric,MoM (%)" + ("," + ",".join(months) if months else "")]

    for item in data:
        metric_name = item.get("name", "")
        if not metric_name or not item.get("data") or not isinstance(item["data"], list):
            continue

        values = item["data"][0]
        row = [metric_name]

        def safe_float_convert(value):
            if value is None:
                return 0.0
            if isinstance(value, (int, float)):
                return float(value)
            if isinstance(value, str):
                value = value.strip().rstrip("%")
                try:
                    return float(value)
                except ValueError:
                    return 0.0
            return 0.0

        try:
            values_list = [safe_float_convert(values.get(month, 0)) for month in months]
            if len(values_list) > 1 and any(values_list[1:]):
                current = values_list[0]
                previous = values_list[1]
                if previous != 0:
                    mom_pct = ((current - previous) / previous) * 100
                    row.append(f"{mom_pct:.2f}%")
                else:
                    row.append("N/A" if current == 0 else "∞%")
            else:
                row.append("N/A")

            row.extend([str(values.get(month, 0)) for month in months])
        except Exception as e:
            logger.error(f"Error processing values for {metric_name}: {str(e)}")
            row.append("ERROR")
            row.extend(["ERROR"] * len(months))
        csv_lines.append(",".join(row))

    return "\n".join(csv_lines)


def fetch_pickup_report(params: Dict[str, str]) -> Tuple[str, List[Dict]]:
    """Fetch and transform pickup report data"""
    try:
        request_params = dict(params)
        request_params.update(
            {
                "start_date": (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d"),
                "end_date": (datetime.now() + timedelta(days=90)).strftime("%Y-%m-%d"),
            }
        )

        response = requests.get(
            "http://13.203.126.248/api/v1/dashboard/metrics/pick-up-report",
            params=request_params,
        )
        response.raise_for_status()

        pickup_data = response.json()
        # Reduce payload size using env overrides
        import os
        try:
            ratio = float(os.getenv("PICKUP_RATIO", "0.3"))
            max_rows = int(os.getenv("PICKUP_MAX_ROWS", "120"))
        except Exception:
            ratio, max_rows = 0.3, 120
        trimmed = pickup_data[: max(1, int(len(pickup_data) * ratio))]
        pickup_data = trimmed[:max_rows]

        if not pickup_data:
            return "No pickup data available", []

        all_fields = set()
        for item in pickup_data:
            all_fields.update(item.keys())

        field_order = [
            "stay_date",
            "day_of_week",
            "occupancy_as_of_today",
            "rooms_sold_as_of_today",
            "adr_as_of_today",
            "net_revenue_as_of_today",
            "pickup_2_days_rooms",
            "pickup_2_days_adr",
            "pickup_2_days_revenue",
            "pickup_7_days_rooms",
            "pickup_7_days_adr",
            "pickup_7_days_revenue",
            "pickup_14_days_rooms",
            "pickup_14_days_adr",
            "pickup_14_days_revenue",
            "pickup_21_days_rooms",
            "pickup_21_days_adr",
            "pickup_21_days_revenue",
        ]
        field_order = [f for f in field_order if f in all_fields]

        csv_lines = [",".join(field_order)]
        for item in pickup_data:
            row = [str(item.get(field, "0")).replace(",", "") for field in field_order]
            csv_lines.append(",".join(row))

        return "\n".join(csv_lines), pickup_data

    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching pickup report: {str(e)}")
        return f"Error fetching pickup report: {str(e)}", []
    except Exception as e:
        logger.error(f"Unexpected error in fetch_pickup_report: {str(e)}")
        return f"Unexpected error: {str(e)}", []



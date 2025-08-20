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
    """Fetch and transform pickup report data
    - Receives JSON from the pickup endpoint
    - Converts to CSV with a preferred column order
    - Includes all remaining fields to ensure full coverage
    - Adds diagnostics and a fallback if the dataset is all zeros
    """
    try:
        request_params = dict(params)
        request_params.update(
            {
                "start_date": (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d"),
                "end_date": (datetime.now() + timedelta(days=90)).strftime("%Y-%m-%d"),
            }
        )

        # Allow overriding URL via env; default to current host
        import os
        pickup_url = os.getenv(
            "PICKUP_URL",
            "http://13.203.126.248/api/v1/dashboard/metrics/pick-up-report",
        )

        def _fetch(params_for_call: Dict[str, str]) -> List[Dict]:
            logger.info("Pickup request -> url=%s params=%s", pickup_url, {
                'channel': params_for_call.get('channel'),
                'property': params_for_call.get('property'),
                'city': params_for_call.get('city'),
                'start_date': params_for_call.get('start_date'),
                'end_date': params_for_call.get('end_date'),
            })
            resp = requests.get(pickup_url, params=params_for_call, timeout=20)
            resp.raise_for_status()
            data = resp.json()
            # Log first 2 rows for diagnostics
            try:
                preview = data[:2] if isinstance(data, list) else data
                logger.info(f"Pickup JSON preview: {preview}")
            except Exception:  # noqa: BLE001
                pass
            return data if isinstance(data, list) else []

        def _all_zero(rows: List[Dict]) -> bool:
            if not rows:
                return True
            keys = [
                "occupancy_as_of_today",
                "rooms_sold_as_of_today",
                "adr_as_of_today",
                "net_revenue_as_of_today",
                "pickup_7_days_rooms",
                "pickup_14_days_rooms",
            ]
            # Check first 20 rows for any signal
            for r in rows[:20]:
                for k in keys:
                    v = str(r.get(k, "")).strip()
                    if v not in ("", "0", "0.0", "0%"):
                        return False
            return True

        # 1) Primary fetch
        pickup_data = _fetch(request_params)

        # 2) Fallbacks if all zeros
        if _all_zero(pickup_data):
            logger.warning("Pickup data appears to be all zeros; retrying without 'channel' and 'property'")
            retry_params = dict(request_params)
            retry_params.pop("channel", None)
            retry_params.pop("property", None)
            pickup_data = _fetch(retry_params)

        if _all_zero(pickup_data):
            logger.warning("Pickup still zeros; retrying without 'city' as well")
            retry_params2 = dict(request_params)
            retry_params2.pop("channel", None)
            retry_params2.pop("property", None)
            retry_params2.pop("city", None)
            pickup_data = _fetch(retry_params2)

        # Reduce payload size using env overrides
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

        # Preferred order (add 1-day metrics and keep existing)
        preferred = [
            "stay_date",
            "day_of_week",
            "occupancy_as_of_today",
            "rooms_sold_as_of_today",
            "adr_as_of_today",
            "net_revenue_as_of_today",
            # 1-day pickup
            "pickup_1_day_rooms",
            "pickup_1_day_adr",
            "pickup_1_day_revenue",
            # 2-day pickup
            "pickup_2_days_rooms",
            "pickup_2_days_adr",
            "pickup_2_days_revenue",
            # 7-day pickup
            "pickup_7_days_rooms",
            "pickup_7_days_adr",
            "pickup_7_days_revenue",
            # 14-day pickup
            "pickup_14_days_rooms",
            "pickup_14_days_adr",
            "pickup_14_days_revenue",
            # 21-day pickup (if present)
            "pickup_21_days_rooms",
            "pickup_21_days_adr",
            "pickup_21_days_revenue",
        ]

        preferred_present = [f for f in preferred if f in all_fields]
        remaining = sorted(all_fields - set(preferred_present))
        field_order = preferred_present + remaining

        csv_lines = [",".join(field_order)]
        for item in pickup_data:
            # Remove commas so CSV stays well-formed
            row = [str(item.get(field, "")).replace(",", "") for field in field_order]
            csv_lines.append(",".join(row))

        return "\n".join(csv_lines), pickup_data

    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching pickup report: {str(e)}")
        return f"Error fetching pickup report: {str(e)}", []
    except Exception as e:
        logger.error(f"Unexpected error in fetch_pickup_report: {str(e)}")
        return f"Unexpected error: {str(e)}", []


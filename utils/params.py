from typing import Dict


def get_common_params(params: Dict[str, str]) -> Dict[str, str]:
    """Extract and validate common parameters for API requests"""
    return {
        "channel": str(params.get("channel", "All")),
        "property": str(params.get("property", "All")),
        "city": str(params.get("city", "All")),
    }



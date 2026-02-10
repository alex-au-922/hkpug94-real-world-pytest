import httpx
from typing import Optional, Dict, Any


class WeatherClient:
    """
    A client for the Open-Meteo weather API.

    Retry/resilience is configured at the httpx.Client transport layer
    (caller's responsibility), not inside this class.
    """

    BASE_URL = "https://api.open-meteo.com/v1"

    def __init__(self, client: Optional[httpx.Client] = None):
        self.client = client or httpx.Client(base_url=self.BASE_URL)

    def get_current_weather(self, latitude: float, longitude: float) -> Dict[str, Any]:
        response = self.client.get(
            "/forecast",
            params={
                "latitude": latitude,
                "longitude": longitude,
                "current_weather": "true",
            },
        )
        response.raise_for_status()
        return response.json()

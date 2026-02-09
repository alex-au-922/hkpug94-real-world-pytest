import httpx
from typing import Optional, Dict, Any

class WeatherClient:
    """
    Step 1: Dependency Injection.
    We inject the client so we CAN test it properly later (though we haven't added VCR yet).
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
                "current_weather": "true"
            }
        )
        response.raise_for_status()
        return response.json()

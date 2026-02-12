from datetime import date

import httpx

from schemas import NasaFeedResponse, NtfyResponse


class NEODataClient:
    """Fetch the NEO (Near Earth Object) data from provider"""

    URL = "https://api.nasa.gov/neo/rest/v1/feed"

    def __init__(self, client: httpx.Client):
        self._client = client

    def fetch_asteroid_data(self, date: date) -> NasaFeedResponse:
        """Get NEO (Near Earth Object) data from NASA."""
        resp = self._client.get(
            self.URL,
            params={
                "start_date": date.strftime("%Y-%m-%d"),
                "end_date": date.strftime("%Y-%m-%d"),
            },
        )
        resp.raise_for_status()
        return NasaFeedResponse.model_validate(resp.json())


class NotificationClient:
    """Sends emergency alerts to ntfy.sh"""

    URL = "https://ntfy.sh/hkpug-alert"

    def __init__(self, client: httpx.Client):
        self._client = client

    def send_alert(self, message: str) -> NtfyResponse:
        """Real World Side Effect: Sends a push notification."""
        resp = self._client.post(
            self.URL,
            content=message,
            headers={"Title": "ASTEROID DETECTED", "Priority": "urgent"},
        )
        resp.raise_for_status()
        return NtfyResponse.model_validate(resp.json())

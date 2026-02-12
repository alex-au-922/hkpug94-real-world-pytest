import logging
from datetime import date

import httpx

from schemas import NasaFeedResponse, NtfyResponse

logger = logging.getLogger("defense_system")


class NEODataClient:
    """Fetch the NEO (Near Earth Object) data from provider"""

    NASA_URL = "https://api.nasa.gov/neo/rest/v1/feed"
    CACHE_URL = "http://asteroid-cache.internal/neo/feed"

    def __init__(self, client: httpx.Client):
        self._client = client

    def fetch_asteroid_data(self, date: date) -> NasaFeedResponse:
        """
        Strategy:
        1. Try Cache.
        2. If Cache fails (Down/404), call NASA.
        """

        try:
            # Hitting a local filecache server!
            resp = self._client.get(
                self.CACHE_URL, params={"date": date.strftime("%Y-%m-%d")}
            )
            resp.raise_for_status()
            return NasaFeedResponse.model_validate(resp.json())
        except Exception:
            logger.warning("⚠️ Cache Miss/Down. Falling back to NASA.")

        resp = self._client.get(
            self.NASA_URL,
            params={
                "start_date": date.strftime("%Y-%m-%d"),
                "end_date": date.strftime("%Y-%m-%d"),
            },
        )
        resp.raise_for_status()
        return NasaFeedResponse.model_validate(resp.json())


class NotificationClient:
    """Sends emergency alerts to ntfy.sh"""

    URL = "https://ntfy.sh"

    def __init__(self, client: httpx.Client, topic: str):
        self._client = client
        self._topic = topic

    def send_alert(self, message: str) -> NtfyResponse:
        """Real World Side Effect: Sends a push notification."""
        resp = self._client.post(
            f"{self.URL}/{self._topic}",
            content=message,
            headers={"Title": "ASTEROID DETECTED", "Priority": "urgent"},
        )
        resp.raise_for_status()
        return NtfyResponse.model_validate(resp.json())

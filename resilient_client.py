import time
import logging
import httpx
from functools import wraps
from typing import Optional, Dict, Any, Union

# Configure logging to see what's happening
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class WeatherAPIError(Exception):
    """Base exception for Weather API issues."""
    pass

class TransientError(WeatherAPIError):
    """Errors that might resolve if we try again (5xx, Network)."""
    pass

class PermanentError(WeatherAPIError):
    """Errors that won't resolve (4xx)."""
    pass

def retry_with_backoff(retries: int = 3, initial_delay: float = 1.0):
    """
    Decorator that retries the function if it raises a TransientError.
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            delay = initial_delay
            last_exception = None
            
            for attempt in range(retries + 1):
                try:
                    return func(*args, **kwargs)
                except TransientError as e:
                    last_exception = e
                    if attempt < retries:
                        logger.warning(f"Attempt {attempt + 1} failed: {e}. Retrying in {delay}s...")
                        time.sleep(delay)
                        delay *= 2  # Exponential backoff
                    else:
                        logger.error(f"All {retries + 1} attempts failed.")
                except Exception as e:
                    # Non-transient errors bubble up immediately
                    raise e
            
            if last_exception:
                raise last_exception
        return wrapper
    return decorator

class ResilientWeatherClient:
    """
    A robust weather client that handles transient failures gracefully.
    Uses Open-Meteo for the demo (no API key required).
    """
    BASE_URL = "https://api.open-meteo.com/v1"

    def __init__(self, client: Optional[httpx.Client] = None):
        self.client = client or httpx.Client(base_url=self.BASE_URL)

    @retry_with_backoff(retries=3)
    def get_current_weather(self, latitude: float, longitude: float) -> Dict[str, Any]:
        """
        Fetches weather. Retries on 500s or connection errors.
        Fails fast on 400s.
        """
        try:
            # We simulate a "flaky" connection logic in our head, 
            # but the code deals with the reality of HTTP.
            response = self.client.get(
                "/forecast",
                params={
                    "latitude": latitude,
                    "longitude": longitude,
                    "current_weather": "true"
                }
            )
            
            # Raise for status, but catch and categorize
            response.raise_for_status()
            return response.json()
            
        except httpx.HTTPStatusError as e:
            status = e.response.status_code
            if 500 <= status < 600:
                raise TransientError(f"Server error {status}") from e
            else:
                raise PermanentError(f"Client error {status}") from e
        except httpx.NetworkError as e:
            raise TransientError("Network connectivity issue") from e

    def close(self):
        self.client.close()

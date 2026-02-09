import pytest
from weather_client import WeatherClient

# Step 2: VCR - Integration is Truth
# We stop mocking manually. We record reality.

@pytest.fixture
def client():
    return WeatherClient()

@pytest.mark.vcr
def test_get_current_weather_integration(client):
    """
    End-to-end integration test:
    1. Calls Geocoding API (Berlin -> 52.52, 13.41)
    2. Calls Forecast API
    3. Returns combined result
    """
    # Berlin coordinates
    result = client.get_current_weather(latitude=52.52, longitude=13.41)
    
    # Assert on the real data structure
    assert "current_weather" in result
    assert "temperature" in result["current_weather"]

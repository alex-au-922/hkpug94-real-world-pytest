import pytest
from weather_client import get_weather

@pytest.mark.vcr
def test_get_weather_success():
    api_key = "dummy_key"
    city = "London"
    
    data = get_weather(city, api_key)
    assert "weather" in data
    assert data["name"] == "London"

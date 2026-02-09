from unittest import mock
from weather_client import get_weather

# The "Bad Test" - Manual Mocking
def test_get_weather():
    with mock.patch("httpx.get") as mock_get:
        mock_get.return_value.json.return_value = {"main": {"temp": 20}}
        mock_get.return_value.status_code = 200
        
        result = get_weather("London", "dummy_key")
        assert result["main"]["temp"] == 20

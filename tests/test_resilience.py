import pytest
import httpx
from unittest.mock import patch, call
from resilient_client import ResilientWeatherClient, TransientError, PermanentError

@pytest.fixture
def client():
    """Fixture for our resilient client."""
    client = ResilientWeatherClient()
    yield client
    client.close()

def test_happy_path_no_retries(client, respx_mock):
    """Test that a 200 OK returns immediately without retrying."""
    respx_mock.get("https://api.open-meteo.com/v1/forecast").mock(
        return_value=httpx.Response(200, json={"current_weather": {"temperature": 20}})
    )

    data = client.get_current_weather(latitude=52.52, longitude=13.41)
    assert data["current_weather"]["temperature"] == 20
    assert respx_mock.calls.call_count == 1

def test_retry_eventually_succeeds(client, respx_mock):
    """
    The 'Flickering Light' test.
    1st call: 500 Error
    2nd call: 502 Error
    3rd call: 200 OK
    Expect: Success, but with 3 total calls.
    """
    route = respx_mock.get("https://api.open-meteo.com/v1/forecast")
    
    # We define a side_effect sequence for the mocked route
    route.side_effect = [
        httpx.Response(500), # Fail 1
        httpx.Response(502), # Fail 2
        httpx.Response(200, json={"current_weather": {"temperature": 15}}) # Success
    ]

    # Patch time.sleep so we don't actually wait seconds during the test
    with patch("time.sleep") as mock_sleep:
        data = client.get_current_weather(latitude=48.85, longitude=2.35)
        
        assert data["current_weather"]["temperature"] == 15
        assert respx_mock.calls.call_count == 3
        
        # Verify backoff happened: sleep(1.0), then sleep(2.0)
        assert mock_sleep.call_count == 2
        mock_sleep.assert_has_calls([call(1.0), call(2.0)])

def test_retry_exhaustion(client, respx_mock):
    """
    Test that we give up after N retries if the server stays down.
    """
    # Always return 503
    respx_mock.get("https://api.open-meteo.com/v1/forecast").mock(
        return_value=httpx.Response(503)
    )

    with patch("time.sleep"):  # Speed up test
        with pytest.raises(TransientError) as exc_info:
            client.get_current_weather(latitude=51.50, longitude=-0.12)
    
    assert "Server error 503" in str(exc_info.value)
    # 1 initial + 3 retries = 4 calls total
    assert respx_mock.calls.call_count == 4

def test_fail_fast_on_permanent_error(client, respx_mock):
    """
    Test that we DO NOT retry on 404/401/403 errors.
    This saves resources and is critical behavior to verify.
    """
    respx_mock.get("https://api.open-meteo.com/v1/forecast").mock(
        return_value=httpx.Response(404)
    )

    with patch("time.sleep") as mock_sleep:
        with pytest.raises(PermanentError):
            client.get_current_weather(latitude=0.0, longitude=0.0)
    
    # Should only call once
    assert respx_mock.calls.call_count == 1
    # Should never sleep
    mock_sleep.assert_not_called()

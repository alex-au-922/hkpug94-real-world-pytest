import pytest
import httpx
from httpx_retries import RetryTransport, Retry
from weather_client import WeatherClient


def _make_client(retries: int = 3, base_url: str = "https://api.open-meteo.com/v1") -> WeatherClient:
    """Helper: build a WeatherClient with httpx-retries transport."""
    retry = Retry(
        total=retries,
        status_forcelist=[500, 502, 503, 504],
        backoff_factor=0,       # no delay in tests
        backoff_jitter=0,       # deterministic
    )
    transport = RetryTransport(retry=retry)
    client = httpx.Client(base_url=base_url, transport=transport)
    return WeatherClient(client=client)


def test_happy_path_no_retries(respx_mock):
    """Test that a 200 OK returns immediately without retrying."""
    respx_mock.get("https://api.open-meteo.com/v1/forecast").mock(
        return_value=httpx.Response(200, json={"current_weather": {"temperature": 20}})
    )

    wc = _make_client(retries=3)
    data = wc.get_current_weather(latitude=52.52, longitude=13.41)
    assert data["current_weather"]["temperature"] == 20
    assert respx_mock.calls.call_count == 1


def test_retry_eventually_succeeds(respx_mock):
    """
    The 'Flickering Light' test.
    1st call: 500 Error
    2nd call: 502 Error
    3rd call: 200 OK
    Expect: Success after retries, 3 total calls.
    """
    route = respx_mock.get("https://api.open-meteo.com/v1/forecast")
    route.side_effect = [
        httpx.Response(500),
        httpx.Response(502),
        httpx.Response(200, json={"current_weather": {"temperature": 15}}),
    ]

    wc = _make_client(retries=3)
    data = wc.get_current_weather(latitude=48.85, longitude=2.35)

    assert data["current_weather"]["temperature"] == 15
    assert respx_mock.calls.call_count == 3


def test_retry_exhaustion(respx_mock):
    """
    Test that we give up after N retries if the server stays down.
    Configure with only 2 retries so exhaustion is quick.
    """
    respx_mock.get("https://api.open-meteo.com/v1/forecast").mock(
        return_value=httpx.Response(503)
    )

    wc = _make_client(retries=2)
    with pytest.raises(httpx.HTTPStatusError) as exc_info:
        wc.get_current_weather(latitude=51.50, longitude=-0.12)

    assert exc_info.value.response.status_code == 503
    # 1 initial + 2 retries = 3 calls total
    assert respx_mock.calls.call_count == 3


def test_fail_fast_on_permanent_error(respx_mock):
    """
    Test that we DO NOT retry on 404/401/403 errors.
    These are not in the status_forcelist, so no retry.
    """
    respx_mock.get("https://api.open-meteo.com/v1/forecast").mock(
        return_value=httpx.Response(404)
    )

    wc = _make_client(retries=3)
    with pytest.raises(httpx.HTTPStatusError):
        wc.get_current_weather(latitude=0.0, longitude=0.0)

    # Should only call once — 404 is not retried
    assert respx_mock.calls.call_count == 1

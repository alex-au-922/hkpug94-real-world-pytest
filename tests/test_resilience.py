from http import HTTPStatus
from unittest.mock import patch

import httpx
import pytest
from click.testing import CliRunner
from hookdns import hosts
from pytest_httpserver import HTTPServer

from main import main


@pytest.mark.vcr
@pytest.mark.vcr_delete_on_fail
@pytest.mark.usefixtures("socket_redirect")
def test_filecache_server_fails_resilience(
    httpserver: HTTPServer,
    test_model_id: str,
    ancient_big_asteroids_date: str,
    fake_target_host: str,
):
    """
    DEMO: Fallback Scenario (DNS Spoofing + Socket Redirect)
    1. Local Filecache Server Fails
    2. Fallback to NASA
    """

    httpserver.expect_request("/neo/feed").respond_with_data(
        "Internal Server Error", status=HTTPStatus.INTERNAL_SERVER_ERROR
    )

    with (
        hosts({"asteroid-cache.internal": fake_target_host}),
        patch.object(
            httpx.Client, "get", side_effect=httpx.Client.get, autospec=True
        ) as mock_http_get,
    ):
        result = CliRunner().invoke(
            main,
            ["--model", test_model_id, "--date", ancient_big_asteroids_date],
        )

    assert result.exit_code == 0
    assert "✅ Status: Safe" in result.output

    # --- Verification Logic ---

    # 1. Filter the calls specifically for the cache and NASA
    # Note: args[0] is 'self', args[1] is the URL
    cache_calls = [
        c for c in mock_http_get.call_args_list if "asteroid-cache.internal" in str(c)
    ]
    nasa_calls = [c for c in mock_http_get.call_args_list if "api.nasa.gov" in str(c)]

    # 2. Assert the sequence
    assert len(cache_calls) == 1, "Should attempt cache once"
    assert len(nasa_calls) == 1, "Should fall back to NASA once"

    # Optional: Verify the cache call happened BEFORE the NASA call
    # We find the index of the calls in the global list of mock calls
    cache_index = mock_http_get.call_args_list.index(cache_calls[0])
    nasa_index = mock_http_get.call_args_list.index(nasa_calls[0])

    assert cache_index < nasa_index, "Cache should be checked before NASA"

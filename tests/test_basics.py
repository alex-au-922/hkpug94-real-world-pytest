import os
from hashlib import md5
from http import HTTPStatus
from unittest.mock import patch

import httpx
import pytest
import time_machine
from click.testing import CliRunner
from hookdns import hosts
from pytest_httpserver import HTTPServer

from main import main


@pytest.mark.vcr
@pytest.mark.vcr_delete_on_fail
def test_ancient_big_asteroids(test_model_id: str, ancient_big_asteroids_date: str):
    """
    DEMO: VCR
    1. First Run: Hitting real Kimi-2.5 API (slow) and get expected result
    2. Second Run: With VCR the record is replayed deterministically (feel breeze!)
    """

    result = CliRunner().invoke(
        main,
        ["--model", test_model_id, "--date", ancient_big_asteroids_date],
    )

    assert result.exit_code == 0
    assert "✅ Status: Safe" in result.output


@pytest.mark.vcr
@pytest.mark.vcr_delete_on_fail
def test_big_asteroids_with_alerts(test_model_id: str, ancient_big_asteroids_date: str):
    """
    DEMO: Time "Trap"
    Constraint: Agent prompt says "Only alert if impact is < 48 hours from now."
    """

    topic_name = "hkpug94-realworld-pytest"
    topic_name = f"{topic_name}{md5(topic_name.encode("utf-8")).hexdigest()}"

    with (
        time_machine.travel(f"{ancient_big_asteroids_date} 00:00:00"),
        patch.dict(os.environ, {"NOTIFICATION_TOPIC": topic_name}),
    ):
        result = CliRunner().invoke(
            main,
            ["--model", test_model_id, "--date", ancient_big_asteroids_date],
        )

    # If we didn't freeze time, the Agent (running in 2026) would see
    # 2015 as "9 years away" and return Safe.
    # Because we froze time, it sees "few hours away" -> Dangerous.
    assert "⚠️ Status: Dangerous ⚠️" in result.output

    resp = httpx.get(f"https://ntfy.sh/{topic_name}/json?poll=1")
    assert "IMMINENT THREAT:" in resp.text


@pytest.mark.vcr
@pytest.mark.vcr_delete_on_fail
@pytest.mark.usefixtures("socket_redirect")
def test_neo_rate_limited(
    httpserver: HTTPServer,
    test_model_id: str,
    ancient_big_asteroids_date: str,
    fake_target_host: str,
):
    """
    DEMO: The "Worst Case Scenario" (DNS Spoofing + Socket Redirect)
    1. NASA is RATE LIMITED (429).
    2. System must report failure correctly.
    """

    httpserver.expect_request("/neo/rest/v1/feed").respond_with_data(
        "Too Many Requests",
        status=HTTPStatus.TOO_MANY_REQUESTS,
        headers={
            "X-Ratelimit-Limit": "2000",
            "X-Ratelimit-Remaining": "0",  # No calls left!
        },
    )

    with hosts({"api.nasa.gov": fake_target_host}):
        result = CliRunner().invoke(
            main,
            ["--model", test_model_id, "--date", ancient_big_asteroids_date],
        )
        assert "TOO MANY REQUESTS" in result.output

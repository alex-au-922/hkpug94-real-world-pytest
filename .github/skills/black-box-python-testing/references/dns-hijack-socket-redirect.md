# DNS Hijack & Socket Redirect

Intercept traffic to real hostnames and route it to a local mock server. Use this to simulate errors, rate limits, timeouts, and malformed responses that real APIs won't produce on demand.

## Table of Contents

- [When to Use](#when-to-use)
- [How It Works](#how-it-works)
- [Basic Pattern](#basic-pattern)
- [Simulating Rate Limits](#simulating-rate-limits)
- [Simulating Server Errors](#simulating-server-errors)
- [Combining with VCR](#combining-with-vcr)
- [HTTPS Interception](#https-interception)

## When to Use

- The real API cannot produce a specific error on demand (429 rate limit, 503, timeouts)
- You need to test resilience/fallback logic
- You need to verify behavior against a malformed or unexpected response
- You want the full application stack to run (auth headers, serialization, retry logic) but control the server response

## How It Works

Two layers work together:

1. **DNS hijack (`hookdns`)** — resolves `api.example.com` to `127.0.0.1` so the application's HTTP client connects to localhost instead of the real server.
2. **Socket redirect (`conftest` fixture)** — intercepts socket connections to `127.0.0.1:443` and redirects them to `pytest-httpserver`'s actual port.

The application code never changes. It still calls `https://api.example.com/path` — but the traffic lands on your local mock server.

## Basic Pattern

```python
from http import HTTPStatus
from hookdns import hosts
from pytest_httpserver import HTTPServer

@pytest.mark.usefixtures("socket_redirect")   # redirect 127.0.0.1:443 -> httpserver
def test_api_error(httpserver: HTTPServer, fake_target_host: str):
    # 1. Program the mock server's response
    httpserver.expect_request("/api/v1/data").respond_with_data(
        "Service Unavailable",
        status=HTTPStatus.SERVICE_UNAVAILABLE,
    )

    # 2. Hijack DNS: api.example.com -> 127.0.0.1
    with hosts({"api.example.com": fake_target_host}):
        result = run_my_app()

    # 3. Assert the app handled the error correctly
    assert "error" in result.output.lower()
```

### Required fixtures (defined in conftest.py)

```python
@pytest.fixture(scope="session")
def fake_target_host() -> str:
    return "127.0.0.1"

@pytest.fixture
def socket_redirect(httpserver: HTTPServer, fake_target_host: str):
    """Redirect connections to fake_target_host:443 -> httpserver's actual port."""
    real_connect = socket.socket.connect

    def redirect_connect(self, address):
        ip, port = address
        if ip == fake_target_host and port == 443:
            return real_connect(self, (ip, httpserver.port))
        return real_connect(self, address)

    with patch("socket.socket.connect", new=redirect_connect):
        yield httpserver
```

## Simulating Rate Limits

```python
@pytest.mark.usefixtures("socket_redirect")
def test_rate_limited(httpserver: HTTPServer, fake_target_host: str):
    httpserver.expect_request("/api/v1/data").respond_with_data(
        "Too Many Requests",
        status=HTTPStatus.TOO_MANY_REQUESTS,
        headers={
            "X-Ratelimit-Limit": "1000",
            "X-Ratelimit-Remaining": "0",
            "Retry-After": "60",
        },
    )

    with hosts({"api.example.com": fake_target_host}):
        result = run_my_app()

    assert "rate limit" in result.output.lower()
```

## Simulating Server Errors

```python
@pytest.mark.usefixtures("socket_redirect")
def test_internal_server_error(httpserver: HTTPServer, fake_target_host: str):
    httpserver.expect_request("/api/v1/data").respond_with_data(
        "Internal Server Error",
        status=HTTPStatus.INTERNAL_SERVER_ERROR,
    )

    with hosts({"api.example.com": fake_target_host}):
        result = run_my_app()

    assert result.exit_code != 0 or "error" in result.output.lower()
```

## Combining with VCR

When a test uses both DNS hijack (for one service) and VCR (for another), configure VCR to ignore localhost traffic:

```python
@pytest.mark.vcr
@pytest.mark.vcr_delete_on_fail
@pytest.mark.usefixtures("socket_redirect")
def test_fallback_with_vcr(httpserver: HTTPServer, fake_target_host: str):
    # DNS-hijacked service returns error
    httpserver.expect_request("/cache/data").respond_with_data(
        "Error", status=HTTPStatus.INTERNAL_SERVER_ERROR
    )

    # VCR records/replays the fallback API call
    with hosts({"cache-server.internal": fake_target_host}):
        result = run_my_app()

    assert "success" in result.output.lower()
```

Ensure `vcr_config` has `"ignore_hosts": ["testserver", "127.0.0.1"]` so VCR doesn't try to record the hijacked traffic.

## HTTPS Interception

When the target uses HTTPS, you need a hybrid SSL context. See [conftest-ssl-fixtures.md](conftest-ssl-fixtures.md) for the full setup with `trustme`.

Key points:
- `trustme` generates a fake CA and server certificate for `127.0.0.1` and the real hostname
- A combined CA bundle merges system CAs with the fake CA
- `SSL_CERT_FILE` and `REQUESTS_CA_BUNDLE` environment variables are patched
- The application's HTTPS client trusts both real servers and your local mock

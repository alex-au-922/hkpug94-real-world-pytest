# Conftest & SSL Fixtures

Reusable pytest fixtures for DNS hijacking, socket redirection, and HTTPS interception.

## Table of Contents

- [Overview](#overview)
- [Hybrid SSL Context](#hybrid-ssl-context)
- [Socket Redirect Fixture](#socket-redirect-fixture)
- [Target Host Fixtures](#target-host-fixtures)
- [VCR Configuration](#vcr-configuration)
- [Complete conftest.py Template](#complete-conftest-template)

## Overview

When intercepting HTTPS traffic to real hostnames (e.g., `api.example.com`), the application's TLS client must trust both:
1. **Real CAs** (for VCR-recorded traffic to real services)
2. **Fake CA** (for DNS-hijacked traffic to `pytest-httpserver` on localhost)

`trustme` generates a fake Certificate Authority and server certificates. We merge these with the system CA bundle so `httpx`, `requests`, and `urllib` trust both real and fake servers.

## Hybrid SSL Context

This fixture creates a combined CA bundle (system + fake) and patches the environment.

```python
import os
import ssl
import tempfile
from unittest.mock import patch

import certifi
import pytest
import trustme


@pytest.fixture(scope="session")
def httpserver_ssl_context(real_target_hosts: list[str], fake_target_host: str):
    """
    Hybrid SSL context:
    1. Generate fake CA + server cert for intercepted domains
    2. Merge with system CA bundle (certifi)
    3. Patch environment so httpx/requests trust both
    """
    # 1. Create fake CA and server certificate
    ca = trustme.CA()
    server_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server_cert = ca.issue_cert(fake_target_host, *real_target_hosts)
    server_cert.configure_cert(server_context)

    # 2. Create combined CA bundle (system CAs + fake CA)
    with tempfile.NamedTemporaryFile(mode="wb", delete=False) as combined:
        with open(certifi.where(), "rb") as system_certs:
            combined.write(system_certs.read())
        combined.write(b"\n")
        combined.write(ca.cert_pem.bytes())
        combined_path = combined.name

    # 3. Patch env vars for httpx/requests/urllib
    env_patch = {
        "SSL_CERT_FILE": combined_path,
        "REQUESTS_CA_BUNDLE": combined_path,
    }

    # 4. Override default SSL context for stdlib
    client_context = ssl.create_default_context(cafile=combined_path)
    ssl._create_default_https_context = lambda: client_context

    try:
        with patch.dict(os.environ, env_patch):
            yield server_context
    finally:
        os.unlink(combined_path)
```

### How it works

| Step | What happens |
|---|---|
| `trustme.CA()` | Generates an ephemeral CA (lives only in memory) |
| `ca.issue_cert(...)` | Creates a server cert valid for `127.0.0.1` + real hostnames |
| Combined bundle | System CAs let VCR traffic work; fake CA lets hijacked traffic work |
| `SSL_CERT_FILE` patch | Makes `httpx` and `ssl` module trust the combined bundle |
| `REQUESTS_CA_BUNDLE` patch | Makes `requests` library trust the combined bundle |

## Socket Redirect Fixture

Routes connections from `fake_target_host:443` to `pytest-httpserver`'s actual port.

```python
import socket
from unittest.mock import patch

import pytest
from pytest_httpserver import HTTPServer


@pytest.fixture
def socket_redirect(httpserver: HTTPServer, fake_target_host: str):
    """Redirect HTTPS connections to the local mock server."""
    real_connect = socket.socket.connect

    def redirect_connect(self, address):
        ip, port = address
        if ip == fake_target_host and port == 443:
            return real_connect(self, (ip, httpserver.port))
        return real_connect(self, address)

    with patch("socket.socket.connect", new=redirect_connect):
        yield httpserver
```

### Why socket redirect is needed

`hookdns` resolves `api.example.com` to `127.0.0.1`, but the app still connects to port 443. `pytest-httpserver` runs on a random high port. The socket redirect bridges this gap transparently.

## Target Host Fixtures

```python
@pytest.fixture(scope="session")
def real_target_hosts() -> list[str]:
    """Hostnames that will be DNS-hijacked. The SSL cert must cover all of them."""
    return ["api.example.com", "notifications.example.com"]

@pytest.fixture(scope="session")
def fake_target_host() -> str:
    """IP that DNS-hijacked hostnames resolve to."""
    return "127.0.0.1"
```

## VCR Configuration

Filter secrets and ignore hijacked traffic:

```python
@pytest.fixture(scope="module")
def vcr_config():
    return {
        "filter_headers": [
            ("authorization", "Bearer DUMMY_KEY"),
        ],
        "filter_query_parameters": [
            ("api_key", "DUMMY_KEY"),
        ],
        "ignore_hosts": ["testserver", "127.0.0.1"],
        "record_mode": "once",
    }
```

## Complete conftest Template

A minimal `conftest.py` combining all fixtures:

```python
import os
import socket
import ssl
import tempfile
from unittest.mock import patch

import certifi
import pytest
import trustme
from pytest_httpserver import HTTPServer


# --- Configuration ---

@pytest.fixture(scope="module")
def vcr_config():
    return {
        "filter_headers": [("authorization", "Bearer DUMMY_KEY")],
        "filter_query_parameters": [("api_key", "DUMMY_KEY")],
        "ignore_hosts": ["testserver", "127.0.0.1"],
        "record_mode": "once",
    }


# --- Target Hosts ---

@pytest.fixture(scope="session")
def real_target_hosts() -> list[str]:
    return ["api.example.com"]  # Add all hostnames to intercept

@pytest.fixture(scope="session")
def fake_target_host() -> str:
    return "127.0.0.1"


# --- SSL ---

@pytest.fixture(scope="session")
def httpserver_ssl_context(real_target_hosts, fake_target_host):
    ca = trustme.CA()
    server_ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    cert = ca.issue_cert(fake_target_host, *real_target_hosts)
    cert.configure_cert(server_ctx)

    with tempfile.NamedTemporaryFile(mode="wb", delete=False) as f:
        with open(certifi.where(), "rb") as sys_certs:
            f.write(sys_certs.read())
        f.write(b"\n")
        f.write(ca.cert_pem.bytes())
        bundle_path = f.name

    env = {"SSL_CERT_FILE": bundle_path, "REQUESTS_CA_BUNDLE": bundle_path}
    client_ctx = ssl.create_default_context(cafile=bundle_path)
    ssl._create_default_https_context = lambda: client_ctx

    try:
        with patch.dict(os.environ, env):
            yield server_ctx
    finally:
        os.unlink(bundle_path)


# --- Socket Redirect ---

@pytest.fixture
def socket_redirect(httpserver: HTTPServer, fake_target_host: str):
    real_connect = socket.socket.connect

    def redirect_connect(self, address):
        ip, port = address
        if ip == fake_target_host and port == 443:
            return real_connect(self, (ip, httpserver.port))
        return real_connect(self, address)

    with patch("socket.socket.connect", new=redirect_connect):
        yield httpserver
```

Adapt `real_target_hosts` and `vcr_config` filters to match your project's external services and secret locations.

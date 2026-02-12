import os
import socket
import ssl
from unittest.mock import patch

import pytest
import trustme
from pytest_httpserver import HTTPServer


@pytest.fixture(scope="module")
def vcr_config():
    """Update the VCR to filter out auth headers"""
    return {
        # IMPORTANT: Replace real API key with "DUMMY" in the YAML file
        # 1. Scrub Headers (For OpenAI / Bearer Tokens)
        "filter_headers": [
            ("authorization", "Bearer DUMMY_OPENAI_KEY"),
            ("api-key", "DUMMY_AZURE_KEY"),
        ],
        # 2. Scrub URL Query Params (For NASA & Pentagon)
        # This replaces the value with 'clean' in the cassette
        "filter_query_parameters": [
            ("api_key", "DUMMY_NASA_KEY"),  # Since we use QueryApiKey for NASA too
        ],
        "ignore_hosts": ["testserver"],  # Don't record localhost traffic
        "record_mode": "once",
    }


@pytest.fixture(scope="session")
def test_model_id() -> str:
    return "fireworks:accounts/fireworks/models/kimi-k2p5"


@pytest.fixture(scope="session")
def real_target_hosts() -> list[str]:
    return ["api.nasa.gov", "ntfy.sh"]


@pytest.fixture(scope="session")
def fake_target_host() -> str:
    return "127.0.0.1"


@pytest.fixture(scope="session")
def httpserver_ssl_context(real_target_hosts: list[str], fake_target_host: str):
    """Patch pytest-httpserver's SSL Context"""
    ca = trustme.CA()

    server_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server_cert = ca.issue_cert(fake_target_host, *real_target_hosts)
    server_cert.configure_cert(server_context)

    # The client needs a context that trusts the CA
    client_context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ca.configure_trust(client_context)

    # Monkeypatch the default ssl context used by clients like 'requests'
    # so they automatically trust our CA
    ssl._create_default_https_context = lambda: client_context

    with (
        ca.cert_pem.tempfile() as ca_path,
        patch.dict(
            os.environ,
            {"REQUESTS_CA_BUNDLE": str(ca_path), "SSL_CERT_FILE": str(ca_path)},
        ),
    ):
        yield server_context


@pytest.fixture
def socket_redirect(httpserver: HTTPServer, fake_target_host: str):
    real_socket_connect = socket.socket.connect

    def redirect_connect(self, address):
        ip, port = address
        # Only intercept our specific target IP and the HTTPS port
        if ip == fake_target_host and port == 443:
            return real_socket_connect(self, (ip, httpserver.port))
        return real_socket_connect(self, address)

    with patch("socket.socket.connect", new=redirect_connect):
        yield httpserver

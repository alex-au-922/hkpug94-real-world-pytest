import os
import socket
import ssl
from unittest.mock import patch

import certifi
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


@pytest.fixture
def ancient_big_asteroids_date() -> str:
    return "2015-09-06"


@pytest.fixture(scope="session")
def real_target_hosts() -> list[str]:
    return ["api.nasa.gov", "ntfy.sh"]


@pytest.fixture(scope="session")
def fake_target_host() -> str:
    return "127.0.0.1"


@pytest.fixture(scope="session")
def httpserver_ssl_context(real_target_hosts: list[str], fake_target_host: str):
    """
    Creates a Hybrid SSL Context:
    1. Generates a fake CA for our intercepted domains.
    2. Merges it with the Real System CA Bundle (certifi).
    3. Configures the environment so httpx trusts BOTH.
    """
    # 1. Create the Fake CA and Server Certs
    ca = trustme.CA()
    server_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server_cert = ca.issue_cert(fake_target_host, *real_target_hosts)
    server_cert.configure_cert(server_context)

    # 2. Create a "Combined" CA Bundle (System + Fake)
    # This allows the client to talk to localhost (Fake CA) AND api.nasa.gov (System CA)
    import tempfile

    with tempfile.NamedTemporaryFile(mode="wb", delete=False) as combined_cert_file:
        # Read the real system/certifi bundle
        with open(certifi.where(), "rb") as system_cert_file:
            combined_cert_file.write(system_cert_file.read())

        # Append our fake CA
        combined_cert_file.write(b"\n")
        combined_cert_file.write(ca.cert_pem.bytes())

        combined_bundle_path = combined_cert_file.name

    # 3. Patch the Environment to use this Combined Bundle
    # We patch SSL_CERT_FILE (standard) and REQUESTS_CA_BUNDLE (requests/httpx legacy)
    patch_dict = {
        "SSL_CERT_FILE": combined_bundle_path,
        "REQUESTS_CA_BUNDLE": combined_bundle_path,
    }

    # 4. Also force the default SSL context for libraries that ignore env vars (like standard urllib)
    # We create a context that trusts the combined bundle
    client_context = ssl.create_default_context(cafile=combined_bundle_path)
    ssl._create_default_https_context = lambda: client_context

    try:
        with patch.dict(os.environ, patch_dict):
            yield server_context
    finally:
        # Cleanup the temp file
        os.unlink(combined_bundle_path)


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

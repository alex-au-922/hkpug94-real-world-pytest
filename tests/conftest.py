import pytest
import time_machine
import sys
import os
import threading
import trustme
import ssl
from unittest.mock import patch
from http.server import HTTPServer, BaseHTTPRequestHandler
from hookdns import hosts
from github_client import GitHubClient

@pytest.fixture(scope="session")
def ca():
    """Generates a fake Certificate Authority for our tests."""
    return trustme.CA()

@pytest.fixture(scope="session")
def server_cert(ca):
    """Generates a fake server certificate for localhost."""
    return ca.issue_cert("localhost", "127.0.0.1", "api.github.com", "api.example.com")

class MockServerHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"message": "Hello from Localhost Mock!", "status": "intercepted"}')

@pytest.fixture(scope="session")
def mock_server(server_cert):
    """
    Spins up a REAL HTTPS server on localhost:8888.
    """
    httpd = HTTPServer(("127.0.0.1", 8888), MockServerHandler)
    
    # Wrap in SSL using our fake cert
    # This makes it a valid HTTPS server!
    ctx = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
    server_cert.configure_cert(ctx)
    httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)

    thread = threading.Thread(target=httpd.serve_forever)
    thread.daemon = True
    thread.start()
    yield httpd
    httpd.shutdown()

@pytest.fixture()
def chaos_dns(mock_server, ca):
    """
    The Full "Last Mile" Solution:
    1. HookDNS redirects 'api.github.com' -> '127.0.0.1' (DNS Spoofing).
    2. We patch the port to 8888 because we can't bind 443 in CI.
    3. Trustme injects our Fake CA into the SSL Context so the client trusts us.
    
    This allows us to test the *exact* code that runs in production (which hits api.github.com)
    against our local mock server, without changing a single line of application code.
    """
    
    # Magic Step: Trust the Fake CA globally for this test session
    with ca.cert_pem.tempfile() as ca_bundle:
        # Use patch.dict to safely set/unset env vars
        with patch.dict(os.environ, {"SSL_CERT_FILE": str(ca_bundle), "REQUESTS_CA_BUNDLE": str(ca_bundle)}):
            
            # Save original URL
            original_base = GitHubClient.BASE_URL
            
            # Redirect domain to localhost IP
            with hosts({"api.github.com": "127.0.0.1", "api.example.com": "127.0.0.1"}):
                 # Patch the URL to use our local port
                GitHubClient.BASE_URL = "https://api.github.com:8888"
                try:
                    yield
                finally:
                    GitHubClient.BASE_URL = original_base

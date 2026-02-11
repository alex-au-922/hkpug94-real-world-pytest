import pytest
import time_machine
import sys
import os
import threading
import trustme
import ssl
from http.server import HTTPServer, BaseHTTPRequestHandler

sys.path.append(os.path.join(os.path.dirname(__file__), "."))
import hookdns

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

@pytest.fixture(autouse=True)
def chaos_dns(mock_server, ca):
    """
    The Full "Last Mile" Solution:
    1. HookDNS redirects 'api.github.com' -> '127.0.0.1' (DNS Spoofing).
    2. HookDNS redirects Port 443 -> 8888 (Port Forwarding Patch).
    3. Trustme injects our Fake CA into the SSL Context so the client trusts us.
    """
    
    # Magic Step: Trust the Fake CA globally for this test session
    # (httpx will look at SSL_CERT_FILE or we can patch ssl.create_default_context)
    with ca.cert_pem.tempfile() as ca_bundle:
        os.environ["SSL_CERT_FILE"] = str(ca_bundle)
        os.environ["REQUESTS_CA_BUNDLE"] = str(ca_bundle)
        
        # Enable the redirection
        with hookdns.block(allow=["localhost", "127.0.0.1"], redirect="127.0.0.1", redirect_port=8888):
            yield

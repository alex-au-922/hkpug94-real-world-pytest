import socket
import os
import contextlib
import pytest
import requests
from hookdns import hosts
from unittest.mock import patch
from urllib.parse import urlparse
from pytest_localserver.https import SecureContentServer

@contextlib.contextmanager
def socket_redirect(target_port, destination_port):
    """
    Context manager that monkeypatches socket.connect to redirect connections.
    If connecting to 127.0.0.1:target_port, redirect to 127.0.0.1:destination_port.
    """
    original_connect = socket.socket.connect

    def new_connect(self, address):
        if isinstance(address, tuple) and len(address) >= 2:
            ip, port = address
            if ip == "127.0.0.1" and port == target_port:
                address = (ip, destination_port)
        return original_connect(self, address)

    with patch("socket.socket.connect", new=new_connect):
        yield

@contextlib.contextmanager
def trust_cert(cert_path):
    """
    Context manager that temporarily sets REQUESTS_CA_BUNDLE to trust a specific cert.
    """
    old_env = os.environ.get("REQUESTS_CA_BUNDLE")
    os.environ["REQUESTS_CA_BUNDLE"] = str(cert_path)
    try:
        yield
    finally:
        if old_env is None:
            if "REQUESTS_CA_BUNDLE" in os.environ:
                del os.environ["REQUESTS_CA_BUNDLE"]
        else:
            os.environ["REQUESTS_CA_BUNDLE"] = old_env

@pytest.fixture
def httpsserver(request, ca, server_cert):
    """
    Custom httpsserver fixture that uses the project's 'trustme' CA/Cert 
    (valid for api.example.com) instead of a random self-signed cert.
    """
    # Create temp files for key, cert, and CA
    # We manually manage context entry/exit to keep files alive during test
    key_ctx = server_cert.private_key_pem.tempfile()
    cert_ctx = server_cert.cert_chain_pems[0].tempfile()
    ca_ctx = ca.cert_pem.tempfile()
    
    key_path = key_ctx.__enter__()
    cert_path = cert_ctx.__enter__()
    ca_path = ca_ctx.__enter__()
    
    # Start the server with our trusted certs
    server = SecureContentServer(key=key_path, cert=cert_path)
    server.start()
    
    # Attach the CA path so the test can reference it easily
    server.ssl_certificate_file = ca_path
    
    def fin():
        server.stop()
        key_ctx.__exit__(None, None, None)
        cert_ctx.__exit__(None, None, None)
        ca_ctx.__exit__(None, None, None)
        
    request.addfinalizer(fin)
    return server

def test_perfect_blackbox(httpsserver):
    """
    Test 'Perfect Blackbox' network hijacking.
    
    Goal: Test `requests.get("https://api.example.com/foo")` (implicit port 443) 
    and have it successfully hit a local `httpserver` on a random high port, 
    completely transparently.
    """
    # 1. Setup Mock Server Response
    httpsserver.serve_content(
        '{"status": "hacked"}', 
        headers={"Content-Type": "application/json"}
    )
    
    # 2. The Magic
    # - hookdns: maps api.example.com -> 127.0.0.1
    # - socket_redirect: maps 127.0.0.1:443 -> 127.0.0.1:<random_port>
    # - trust_cert: tells requests to trust the CA that signed the server's cert
    
    real_port = urlparse(httpsserver.url).port
    
    with hosts({"api.example.com": "127.0.0.1"}), \
         socket_redirect(target_port=443, destination_port=real_port), \
         trust_cert(httpsserver.ssl_certificate_file):
         
        # 3. Execute Request
        # Note: We use the REAL domain and implicit port 443.
        # We do NOT use verify=False.
        resp = requests.get("https://api.example.com/foo")
        
        # 4. Verify
        assert resp.status_code == 200
        assert resp.json() == {"status": "hacked"}

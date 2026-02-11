import socket
import pytest
import requests
from hookdns import hosts
from urllib.parse import urlparse

@pytest.fixture
def socket_hijack(monkeypatch):
    """
    Fixture that monkeypatches socket.connect to redirect connections
    destined for 127.0.0.1:443 (or 80) to a target local port.
    """
    def _hijack(target_port):
        original_connect = socket.socket.connect

        def new_connect(self, address):
            ip, port = address
            # We assume HookDNS has already mapped the domain to 127.0.0.1.
            # Now we intercept the default port (443 or 80) and redirect to our high-port mock.
            if ip == "127.0.0.1" and port in [80, 443]:
                # print(f"DEBUG: Hijacking socket {address} -> ('127.0.0.1', {target_port})")
                address = ("127.0.0.1", target_port)
            return original_connect(self, address)

        monkeypatch.setattr(socket.socket, "connect", new_connect)
    return _hijack

def test_true_blackbox_hijack(httpserver, socket_hijack):
    """
    Demonstrate TRUE Blackbox Network Hijacking.
    
    The URL remains 'http://api.example.com' (implying port 80).
    1. HookDNS maps 'api.example.com' -> '127.0.0.1'
    2. Socket Monkeypatch maps '127.0.0.1:80' -> '127.0.0.1:12345' (mock server)
    
    Result: The application code doesn't change, but it hits our mock.
    """
    # 1. Setup Mock Server
    httpserver.serve_content(
        '{"status": "hijacked"}', 
        headers={"Content-Type": "application/json"}
    )
    real_port = urlparse(httpserver.url).port
    
    # 2. Activate Socket Hijack (Port 80 -> Real Port)
    socket_hijack(real_port)
    
    # 3. Activate DNS Hijack (Domain -> 127.0.0.1)
    with hosts({"api.example.com": "127.0.0.1"}):
        # 4. Make the call with the ORIGINAL URL (No port hacks!)
        url = "http://api.example.com/foo"
        
        # Verify it works
        resp = requests.get(url)
        assert resp.status_code == 200
        assert resp.json() == {"status": "hijacked"}

def test_true_blackbox_hijack_https(httpsserver, socket_hijack):
    """
    Demonstrate HTTPS Hijacking (Port 443).
    Requires 'verify=False' because the mock server has a self-signed cert
    that won't match 'api.example.com'.
    """
    # 1. Setup Secure Mock Server
    httpsserver.serve_content(
        '{"status": "secure_hijacked"}', 
        headers={"Content-Type": "application/json"}
    )
    real_port = urlparse(httpsserver.url).port
    
    # 2. Activate Socket Hijack (Port 443 -> Real Port)
    socket_hijack(real_port)
    
    # 3. Activate DNS Hijack
    with hosts({"secure.example.com": "127.0.0.1"}):
        # 4. Call HTTPS URL
        url = "https://secure.example.com/bar"
        
        # We must disable verification for this demo unless we inject CA trust
        resp = requests.get(url, verify=False)
        assert resp.status_code == 200
        assert resp.json() == {"status": "secure_hijacked"}

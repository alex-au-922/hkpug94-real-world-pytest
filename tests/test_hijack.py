import requests
from hookdns import hosts
import pytest

def test_dns_hijack(httpserver):
    """
    Demonstrate DNS hijacking to redirect traffic to a local test server.
    
    NOTE: hookdns (and /etc/hosts tricks) work at the IP level. 
    They map 'example.com' -> '127.0.0.1'.
    They DO NOT map ports (e.g. 80 -> 12345).
    
    So if we want to intercept 'http://example.com', we ideally need our local server
    running on port 80. Since we can't easily bind port 80 in user-mode CI,
    we cheat slightly by using the domain but specifying the local port.
    
    This still proves the DNS resolution is hijacked (example.com resolves to localhost),
    allowing us to talk to our local server.
    """
    
    # 1. Setup local server to respond
    httpserver.expect_request("/foo").respond_with_json({"status": "hijacked"})
    
    # 2. Hijack DNS: example.com -> 127.0.0.1
    with hosts({"example.com": "127.0.0.1"}):
        # 3. Request example.com BUT on the local server's port
        # In a real root/container environment, we'd bind httpserver to port 80
        # and just call http://example.com/foo.
        url = f"http://example.com:{httpserver.port}/foo"
        
        print(f"Requesting: {url}")
        resp = requests.get(url)
        
        assert resp.status_code == 200
        assert resp.json() == {"status": "hijacked"}

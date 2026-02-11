import requests
from hookdns import hosts
import pytest
from urllib.parse import urlparse

def test_dns_hijack(httpserver):
    """
    Demonstrate DNS hijacking to redirect traffic to a local test server.
    """
    
    # 1. Setup local server to respond with simple content for any request
    httpserver.serve_content(
        '{"status": "hijacked"}', 
        headers={"Content-Type": "application/json"}
    )
    
    # Get the port
    port = urlparse(httpserver.url).port
    
    # 2. Hijack DNS: example.com -> 127.0.0.1
    with hosts({"example.com": "127.0.0.1"}):
        # 3. Request example.com BUT on the local server's port
        url = f"http://example.com:{port}/foo"
        
        print(f"Requesting: {url}")
        resp = requests.get(url)
        
        assert resp.status_code == 200
        assert resp.json() == {"status": "hijacked"}

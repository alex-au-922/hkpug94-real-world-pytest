import pytest
import requests

def test_hijack_requests(chaos_dns):
    """
    Demonstrate that requests to api.example.com are hijacked to localhost.
    requests.get calls are intercepted by hookdns (in chaos_dns fixture)
    and redirected to our local HTTPS server.
    """
    # Attempt to hit the external domain
    response = requests.get("https://api.example.com/test")
    
    # Check that we got the mock server response
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "Hello from Localhost Mock!"
    assert data["status"] == "intercepted"

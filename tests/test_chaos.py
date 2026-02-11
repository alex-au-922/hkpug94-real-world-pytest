import httpx
import pytest
from github_client import GitHubClient

def test_chaos_dns_hijack(chaos_dns):
    """
    Demonstrates 'God Mode':
    1. 'api.github.com' is hijacked by HookDNS -> 127.0.0.1.
    2. The port is redirected to 8888 (our mock server).
    3. The client trusts our fake CA.
    
    Result: Client thinks it's hitting GitHub, but gets our mock response.
    """
    
    # We create a client that thinks it's hitting the real GitHub API
    # No mock adapter, no VCR. Just raw HTTP.
    
    # Note: GitHubClient is sync.
    with httpx.Client() as http_client:
        # We expect the mock server to return specific JSON
        # The mock server in conftest.py returns {"message": "Hello from Localhost Mock!", ...}
        
        # Let's call a raw request to verify hijacking first
        # We use GitHubClient.BASE_URL because chaos_dns patches it to include the port (8888)
        resp = http_client.get(f"{GitHubClient.BASE_URL}/zen")
        assert resp.status_code == 200
        assert resp.json() == {"message": "Hello from Localhost Mock!", "status": "intercepted"}

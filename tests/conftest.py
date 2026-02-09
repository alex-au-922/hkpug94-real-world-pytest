import pytest
import time_machine
import sys
import os

# Ensure we can import our local helper
sys.path.append(os.path.join(os.path.dirname(__file__), "."))
import hookdns

@pytest.fixture(scope="session")
def vcr_config():
    return {
        "filter_headers": ["authorization", "x-api-key"],
        "filter_query_parameters": ["appid", "token"],
    }

@pytest.fixture(autouse=True)
def chaos_dns():
    """
    Enforces the 'HookDNS' philosophy:
    1. Allow localhost (for our tests to run).
    2. Redirect 'api.github.com' to localhost (demonstrating the mock server redirect).
    3. Block everything else (unless VCR captures it).
    
    NOTE: VCR.py patches socket BEFORE this, so VCR playback works fine.
    This only kicks in when VCR is NOT playing back or when we make new requests.
    """
    # In a real demo, we might run a local server on port 8080.
    # Here we demonstrate the wiring.
    with hookdns.block(allow=["localhost", "127.0.0.1"], redirect="127.0.0.1"):
        yield

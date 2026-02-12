import pytest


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

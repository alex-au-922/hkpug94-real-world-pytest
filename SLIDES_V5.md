---
marp: true
theme: default
paginate: true
header: 'High-Rigor Testing Workshop: Taming Regression'
footer: '© 2026 | pytest-workshop-demo'
style: |
  section {
    background-color: #ffffff;
    font-family: 'Inter', 'Segoe UI', sans-serif;
    color: #333;
    font-size: 24px;
    padding: 40px;
  }
  h1 { color: #2c3e50; font-size: 1.6em; margin-bottom: 0.5em; }
  h2 { color: #e74c3c; font-size: 1.1em; margin-bottom: 0.8em; }
  h3 { color: #2980b9; margin-bottom: 0.5em; }
  code { background-color: #f0f0f0; color: #d63384; font-family: 'Fira Code', monospace; padding: 0.1em; border-radius: 4px; font-size: 0.75em; }
  pre { background-color: #f8f9fa; padding: 12px; border-radius: 8px; border: 1px solid #e9ecef; box-shadow: 0 4px 6px rgba(0,0,0,0.05); margin-bottom: 20px; }
  .grid-2 {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 30px;
    align-items: start;
  }
  blockquote {
    border-left: 8px solid #3498db;
    padding: 15px 25px;
    background: #f1f8ff;
    font-style: italic;
    color: #2c3e50;
    margin: 20px 0;
  }
  img { box-shadow: 0 10px 20px rgba(0,0,0,0.15); border-radius: 8px; }
---

# Taming Regression
## Real-World PyTest & The "Integration is Truth" Philosophy

**AgentCon HK 2026**
*Workshop Demo*

---

# The Problem: The "Green Suite" Illusion

![w:600 center](https://i.redd.it/0m6r628d67k41.jpg)
*Expectation: 100% Coverage | Reality: Production Crash*

- **Mocking Debt**: `mock.patch('requests.get')` is a lie you tell yourself.
- **Drift**: APIs change. Your mocks don't.
- **Fragility**: Refactoring internal code breaks tests even if behavior is correct.

---

# The Philosophy: "Sociable" Unit Tests

> "I get paid for code that works, not for tests, so my philosophy is to test as little as possible to reach a given level of confidence." — Kent Beck

We stop writing "Solitary" unit tests that mock everything. 
We start writing **Sociable** tests that verify the system *and* its collaborators.

### The Rules:
1. **No Manual Mocks** for network calls.
2. **Record Reality** using VCR (pytest-recording).
3. **Inject Dependencies** to maintain control.

---

# Step 1: Refactoring for Rigor (The Problem)

Stop writing "bags of functions". 

### ❌ Before (Global State)

```python
import httpx

# Hardcoded dependency
# Hard to test without patching
def get_weather(city):
    return httpx.get(
        f"https://api.weather/{city}"
    ).json()
```

Hard to test. Hard to change. Hard to trust.

---

# Step 1: Refactoring for Rigor (The Solution)

Build **Domain Clients**.

### ✅ After (Dependency Injection)

```python
import httpx

class WeatherClient:
    def __init__(self, client=None):
        # Injectable!
        self.client = client or httpx.Client()

    def get_weather(self, city):
        resp = self.client.get(
            f"https://api.weather/{city}"
        )
        resp.raise_for_status()
        return resp.json()
```

---

# Step 2: The Test (VCR > Mocks)

Don't guess what the API returns. **Record it.**

```python
import pytest
from weather_client import WeatherClient

@pytest.fixture
def client():
    # We use the REAL client logic
    return WeatherClient()

@pytest.mark.vcr
def test_get_weather_integration(client):
    """
    This test hits the network ONCE (recording),
    then replays deterministic YAML forever.
    """
    result = client.get_weather("London")
    
    # Assert on STRUCTURE, not just existence
    assert result["location"]["name"] == "London"
    assert "temp" in result["current"]
```

---

# Step 3: Managing the "Magic" (VCR Config)

VCR cassettes are **Snapshot Contracts**. Treat them like code.

### `pyproject.toml` config:

```toml
[tool.pytest.ini_options]
addopts = "--record-mode=once"  # CI fails if new requests happen
```

CI should never make unexpected calls. `once` guarantees this.

---

# Step 3: Managing the "Magic" (Security)

ALWAYS scrub secrets before committing cassettes!

```python
# conftest.py
@pytest.fixture(scope="module")
def vcr_config():
    return {
        "filter_headers": ["authorization", "x-api-key"],
        "filter_query_parameters": ["appid", "token"],
    }
```

If you commit a token, it's burned. Automate the scrubbing.

---

# Step 4: Chaos & Control (DNS)

We control the environment to force determinism.

### 🛑 hookdns: Redirect to Localhost
We don't just block; we **redirect** production domains to our local mock server.

```python
# conftest.py
import hookdns

@pytest.fixture(autouse=True)
def redirect_dns():
    # api.github.com -> 127.0.0.1
    # Your local mock server answers the call!
    with hookdns.block(allow=["localhost"], redirect="127.0.0.1"):
        yield
```

---

# Step 4: Chaos & Control (Time)

### ⏳ Freeze Time
Tests relying on `datetime.now()` are flaky by definition.

```python
import time_machine

def test_token_expiry():
    with time_machine.travel("2026-02-09 12:00:00"):
        # Test logic that depends on 'now'
        assert token.is_expired() is False
```

---

# Step 5: The "Aha!" Moment (Resilience)

Can your code take a punch? And can you **test** it?

### The Implementation
```python
@retry_with_backoff(retries=3)
def get_weather(self, city):
    # This might fail transiently (502, Network)
    # The decorator handles the backoff loop
    ...
```

The decorator abstracts the complexity, but the behavior must be verified.

---

# Step 5: The Test (Flickering Light)

Simulate: Fail (500) -> Fail (502) -> Success (200).
Mock `time.sleep` so the test is instant!

```python
def test_retry_success(client, respx_mock):
    route = respx_mock.get("...")
    route.side_effect = [
        httpx.Response(500), 
        httpx.Response(502), 
        httpx.Response(200, json={"temp": 15})
    ]
    
    with patch("time.sleep") as mock_sleep:
        data = client.get_weather("London")
        
    assert respx_mock.call_count == 3
    assert mock_sleep.call_count == 2  # Verify backoff!
```

---

# Summary: The High-Rigor Checklist

1. **Refactor to Classes**: Encapsulate logic, inject dependencies.
2. **Delete `unittest.mock`**: If you're mocking `requests`, you're sinning.
3. **Record Everything**: Use `pytest-recording` to capture ground truth.
4. **Commit Cassettes**: They are your integration contract.

### Next Steps
- Clone the repo: `gitea.alexhomelab.app/agent/pytest-workshop-demo`
- Run `uv sync`
- Run `pytest` (and watch the magic replay)

**Questions?**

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
  .center { text-align: center; }
  .ponder { border-left: 8px solid #e67e22; padding: 20px; background: #fdf2e9; font-style: italic; }
---

# Taming Regression
## Real-World PyTest & The "Integration is Truth" Philosophy

**AgentCon HK 2026**
*Workshop Demo*

---

# The Setup: A Simple Client

Here is code we write every day.

```python
def get_weather(city):
    resp = httpx.get(f"https://api.weather/{city}")
    return resp.json()["temp"]
```

And the test:

```python
def test_get_weather():
    with mock.patch("httpx.get") as m:
        m.return_value.json.return_value = {"temp": 20}
        assert get_weather("London") == 20
```

**Green light.** Ship it?

---

# Reflection: The "What If" Game

<div class="ponder">

### 🛑 Pause and Ponder.

1.  What if the API changes `temp` to `temperature` tomorrow?
2.  What if the network hangs for 30 seconds?
3.  What if the API returns a 502 Bad Gateway?

</div>

Your test passes. **Does your code survive?**

---

# The Realization: Production Reality

*Monday, 3:00 AM. PagerDuty Alert.*

```
Traceback (most recent call last):
  File "main.py", line 10, in get_weather
    return resp.json()["temp"]
KeyError: 'temp'
```

or...

```
httpx.ConnectTimeout: timed out after 5.0s
```

The mock lied to us. It promised a world that doesn't exist.

---

# The Solution: Integration is Truth

We stop guessing. We start **Recording**.

1.  **VCR.py**: Record the *real* API response.
2.  **No Manual Mocks**: If the API changes `temp` to `temperature`, the recording updates (or fails), and we know *before* shipping.

```python
@pytest.mark.vcr
def test_get_weather_real():
    # Hits the real API once. Replays forever.
    # If the schema changes, this test fails. Good.
    assert client.get_weather("London") == 20
```

---

# The Next Challenge: "Flaky" Networks

<div class="ponder">

### 🛑 Pause and Ponder.

"Okay, I recorded the API. But my CI still fails randomly because of network blips."

**Question:** How do you test that your code *retries* correctly without waiting 30 seconds in your test suite?

</div>

---

# The Solution: Deterministic Resilience

We need code that can "take a punch".

```python
@retry_with_backoff(retries=3)
def get_weather(self, city):
    # Handles 502s, timeouts automatically
    ...
```

And we test it by **controlling time**:

```python
def test_retry_logic(client, mock_sleep):
    # Simulate: Fail -> Fail -> Success
    mock_api.side_effect = [500, 502, 200]
    
    client.get_weather("London")
    
    # Assert we waited, but didn't actually sleep!
    assert mock_sleep.call_count == 2
```

---

# New Frontier: Testing the Untestable (AI)

**Scenario:** You're building an AI agent using Pydantic AI.
**Problem:** LLMs are non-deterministic. You can't assert `result == "Hello"`.

<div class="ponder">

### 🛑 Pause and Ponder.

How do you write a regression test for a function that returns a different poem every time?

</div>

---

# The Solution: Contract Testing for AI

We don't test the *content* (the poem). We test the **Structure**.
Use **Pydantic** to enforce the contract.

```python
class AgentResponse(BaseModel):
    reasoning: str
    action: Literal["search", "reply"]
    confidence: float = Field(ge=0.0, le=1.0)

def test_ai_agent_structure(ai_client):
    response = ai_client.ask("What is the weather?")
    
    # We validate the SHAPE of the thought process
    validated = AgentResponse.model_validate(response)
    
    assert validated.action == "search"
    assert validated.confidence > 0.5
```

---

# Summary: The Journey to Rigor

1.  **Don't Mock blindly**: Use VCR to capture reality.
2.  **Ponder the Edge Cases**: Network failures, schema drift.
3.  **Control Time**: Test retries instantly.
4.  **Validate AI Structure**: Use Pydantic schemas as your test contract.

### Next Steps
- Clone the repo: `gitea.alexhomelab.app/agent/pytest-workshop-demo`
- Run `uv sync`
- Run `pytest`

**Questions?**

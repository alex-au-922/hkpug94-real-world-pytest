# Workshop: Real World Testing Patterns
<!-- classes: title-slide -->

## Moving Beyond "It Works on My Machine"

<br>

### High-Confidence Integration Testing in Python

<br>
<br>

**Presenter Name**
*Senior Software Engineer*

---

# The Pain: "Who Trusts Their Suite?"

<!-- classes: center-slide -->

<div style="font-size: 24px;">

### The Scenario
You deploy to production. CI passed. 🟩
Ten minutes later, Sentry is screaming. 🟥

### The Problem
*   **Mock Fatigue:** You mocked the database, the API, and the filesystem.
*   **False Confidence:** Your tests passed because your mocks were perfect, but your understanding of reality was wrong.
*   **The Result:** Passing mocks, failing production.

> "We are testing our implementation of the mock, not the software."

</div>

---

# The Goal: Real World Usage @ Unit Speed

<!-- classes: center-slide -->

<div style="font-size: 24px;">

### What We Want
1.  **Fidelity:** Tests that actually hit network boundaries (or look like they do).
2.  **Speed:** Feedback in seconds, not minutes.
3.  **Determinism:** No flaky tests allowed.

### The Sweet Spot
We are targeting the gap between *Unit Tests* (fast, isolated, fake) and *E2E Tests* (slow, brittle, real).

**We want the confidence of E2E with the DX of Unit.**

</div>

---

# Design for Testability: The "Chill Tip"

<!-- classes: big-quote -->

<div style="font-size: 24px;">

## "If it's hard to test, your design is wrong."

<br>

When you find yourself fighting your test suite—writing 50 lines of setup for 2 lines of assertion—stop.

The code is screaming at you. Listen to it.
Hard-to-test code usually means **tight coupling** and **hidden dependencies**.

</div>

---

# ❌ Hard to Test Code

<!-- classes: code-slide -->

<div style="font-size: 24px;">

*   Hidden dependencies (`boto3.client` inside the function).
*   Global state or side effects.
*   Requires a live AWS credential to even import.

```python
import boto3

def process_upload(file_name):
    # ❌ HIDDEN DEPENDENCY
    s3 = boto3.client('s3') 
    
    # ❌ HARD CODED LOGIC
    s3.upload_file(file_name, 'my-bucket', file_name)
    
    return True
```

*To test this, you have to monkeypatch `boto3`. Gross.*

</div>

---

# ✅ Easy to Test Code

<!-- classes: code-slide -->

<div style="font-size: 24px;">

*   **Dependency Injection:** Pass the client in.
*   **Clear Inputs/Outputs:** The function doesn't know *how* the client is made.

```python
# ✅ INJECTED DEPENDENCY
def process_upload(s3_client, bucket_name, file_name):
    
    s3_client.upload_file(file_name, bucket_name, file_name)
    
    return True
```

*Now you can pass a real client, a fake client, or a magic mock. The function doesn't care.*

</div>

---

# The Kent Beck Moment

<!-- classes: center-slide -->

<div style="font-size: 24px;">

<br>

> ## "I get paid for code that works, not for tests, so my philosophy is to test as little as possible to reach a given level of confidence."
> 
> — **Kent Beck** (Creator of Extreme Programming)

<br>

**Takeaway:**
Don't write tests for 100% coverage. Write tests for 100% confidence. 
If a test doesn't help you sleep at night, delete it.

</div>

---

# Section 3: Integration is Truth

<!-- classes: center-slide -->

<div style="font-size: 24px;">

### The Philosophy
**Integration > Unit**

*   **Unit Tests** prove that a bolt fits a nut.
*   **Integration Tests** prove the bike doesn't fall apart when you ride it.

In modern microservices, the complexity isn't in the *logic*—it's in the *connections*.
Testing the connection points is where the value lies.

</div>

---

# The Scenario: Stripe & OpenAI

<!-- classes: center-slide -->

<div style="font-size: 24px;">

### Real World Challenge
You are building a billing system that uses **Stripe** and an AI feature using **OpenAI**.

### The Dilemma
1.  **Live API?** Slow, costs money, requires network, flaky.
2.  **Manual Mock?** Fast, free, but you have to write huge JSON blobs manually.

*How do we get the best of both?*

</div>

---

# The Bad Way: Manual Mocks

<!-- classes: code-slide -->

<div style="font-size: 24px;">

### Why Manual Mocks are Fragile
1.  **Drift:** API changes, but your mock stays the same.
2.  **Labor:** Writing 500 lines of fake JSON is boring.
3.  **Lies:** You aren't testing reality; you're testing your imagination of reality.

```python
# ❌ THE LIE
class MockStripe:
    def charge(self, amount):
        # What if Stripe changes the response format?
        # Your test still passes!
        return {"status": "succeeded", "id": "ch_fake"} 
```

</div>

---

# The Good Way: VCR & Proxy Pattern

<!-- classes: code-slide -->

<div style="font-size: 24px;">

### Enter `pytest-vcr` (The Cassette Player)
1.  **First Run:** The test hits the REAL Stripe API. It records the interaction to a YAML file.
2.  **Second Run:** The test intercepts the request and replays the YAML.

```python
@pytest.mark.vcr
def test_create_customer():
    # 1. Hits real API (once)
    # 2. Replays from disk (forever after)
    resp = stripe.Customer.create(email="test@example.com")
    assert resp["id"].startswith("cus_")
```

**Zero mocking code required.**

</div>

---

# The "Aha!" Moment

<!-- classes: big-quote -->

<div style="font-size: 24px;">

<br>

## "I didn't write this mock data. The internet wrote it for me."

<br>

*   **Autogenerated Mocks:** Your test data is a snapshot of reality.
*   **Deterministic:** Same input, same output, every time.
*   **Fast:** Replaying a YAML file takes milliseconds.

</div>

---

# Section 4: Chaos & Environment

<!-- classes: center-slide -->

<div style="font-size: 24px;">

### Controlling the Universe
To test effectively, you must be a god of your environment. You need to control:
1.  **Time**
2.  **Network**

### Tool 1: `time-machine`
Don't use `sleep()`. Freeze time.

```python
import time_machine
import datetime

@time_machine.travel("2025-01-01 12:00")
def test_new_years_bug():
    assert datetime.now().year == 2025
```

</div>

---

# Hacking DNS

<!-- classes: code-slide -->

<div style="font-size: 24px;">

### Tool 2: `hookdns` / Hosts
Sometimes you need to trick your code into thinking `google.com` is actually `localhost`.

**Use Case:**
Redirecting traffic from a 3rd party API to a local container or mock server during tests, without changing application code configuration.

```python
# Concept:
# Redirect api.stripe.com -> 127.0.0.1:8000
with dns_override("api.stripe.com", "127.0.0.1"):
    client.charge(100) # Hits local mock server
```

</div>

---

# Section 5: Resilience (Taking a Punch)

<!-- classes: center-slide -->

<div style="font-size: 24px;">

### The "What If"
Network blips happen. APIs go down. Rate limits get hit.
If your code crashes on the first 503 error, your code is brittle.

### Testing Resilience
We need to simulate failure to prove we can recover.
*   What if the first request fails?
*   What if the second one times out?
*   Does the retry logic work?

</div>

---

# The Solution: Retry + Mocking Sleep

<!-- classes: code-slide -->

<div style="font-size: 24px;">

Testing backoff strategies can be slow (waiting for `sleep`).
**Mock the sleep, keep the logic.**

```python
from unittest.mock import patch

def test_retry_logic():
    # Fail twice, succeed third time
    side_effects = [ConnectionError, ConnectionError, 200]
    
    with patch("time.sleep") as mock_sleep: # Don't actually wait!
        with patch.object(api, "get", side_effect=side_effects):
            result = my_resilient_function()
            
    assert mock_sleep.call_count == 2
    assert result == 200
```

</div>

---

# Section 6: AI Spec Development

<!-- classes: center-slide -->

<div style="font-size: 24px;">

### Testing the Untestable (LLMs)
LLMs are **non-deterministic**. You ask for a poem twice, you get two different poems.
How do you `assert result == "expected"`?

**You don't.**

### The Shift
Shift from asserting **Equality** to asserting **Properties**.
*   Does it look like JSON?
*   Does it have the right keys?
*   Is the sentiment positive?

</div>

---

# Pydantic Contracts

<!-- classes: code-slide -->

<div style="font-size: 24px;">

### Validating Structure > Content
Use **Pydantic** to enforce the contract. If the LLM output parses into the model, the test passes.

```python
class SentimentResponse(BaseModel):
    score: float
    reasoning: str

def test_llm_structure():
    raw_response = ask_llm("Analyze this text")
    
    # Validates types, presence, and structure
    # If LLM hallucinates a bad format, this raises ValidationError
    validated = SentimentResponse.model_validate_json(raw_response)
    
    assert 0.0 <= validated.score <= 1.0
```

</div>

---

# Summary Checklist

<!-- classes: center-slide -->

<div style="font-size: 24px;">

### The Roadmap to Confidence

1.  ✅ **Design:** Inject dependencies. Avoid global state.
2.  ✅ **Record:** Use VCR for 3rd party APIs.
3.  ✅ **Control:** Freeze time with `time-machine`.
4.  ✅ **Resilience:** Test retries by mocking faults & sleep.
5.  ✅ **Contracts:** Use Pydantic to tame non-deterministic AI outputs.

**Result:** Fast, reliable tests that catch real bugs.

</div>

---

# Q&A / Links

<!-- classes: center-slide -->

<div style="font-size: 24px;">

### Resources
*   **Pytest:** docs.pytest.org
*   **VCR:** github.com/kevin1024/vcrpy
*   **Time Machine:** github.com/adamchainz/time-machine
*   **Pydantic:** docs.pydantic.dev

<br>
<br>

## Thank You!
*Now go delete those manual mocks.*

</div>

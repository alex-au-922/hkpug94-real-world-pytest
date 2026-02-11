# Taming Regression: Real World Pytest
<!-- classes: title-slide -->

## Moving Beyond "It Works on My Machine"

<br>

### High-Confidence Integration Testing in Python

<br>
<br>

**Alex Au**
*HKPUG #94*

---

# 0-3 mins: The "I Hate Testing" Intro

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

# The Trap

<!-- classes: center-slide -->

# What happens when you mock everything?

---

# 3-8 mins: Design for Testability

<!-- classes: big-quote -->

<div style="font-size: 24px;">

## "If it's hard to test, your design is wrong."
— *The Chill Tip*

<br>

When you find yourself writing 50 lines of setup for 2 lines of assertion—stop.
The code is screaming at you. Listen to it.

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

# The Dilemma

<!-- classes: center-slide -->

# Real APIs are slow.
# Mocks are lies.
# What now?

---

# 8-14 mins: Integration is Truth

<!-- classes: center-slide -->

<div style="font-size: 24px;">

### The Philosophy
**Integration > Unit**

*   **Unit Tests** verify logic in isolation.
*   **Integration Tests** verify connections.
*   **Level 4:** "Real" Network Tests (HookDNS / Socket Hijacking - *Advanced*)

In 2026, we build Agents. Agents are dynamic.
You cannot mock the internals of an Agent that decides *how* to call an API at runtime.

</div>

---

# The Scenario: Pydantic AI Agent

<!-- classes: center-slide -->

<div style="font-size: 24px;">

### The Challenge
You have an Agent with a `check_stock_price` tool.
The Agent decides when to call it.

### The Bad Way (Manual Mocks)
`mock.return_value = {...}`
*   Fragile: If the Agent changes the tool schema, test passes but prod fails.
*   Lying: You are testing your imagination of the API.

### The Good Way (The Proxy)
**VCR (pytest-recording)**
1.  Hit the REAL LLM & REAL Tool once.
2.  Capture the truth.
3.  Freeze it.

</div>

---

# VCR: The "Aha!" Moment

<!-- classes: code-slide -->

<div style="font-size: 24px;">

```python
@pytest.mark.vcr
async def test_agent_stock_check():
    agent = Agent(model, tools=[stock_tool])
    
    # 1. First run: Hits OpenAI + Real Stock API
    # 2. Replays from 'cassettes/test_agent_stock_check.yaml'
    result = await agent.run("What is Apple's price?")
    
    assert "AAPL" in result.data
```

> "I didn't write this mock data. The internet wrote it for me."

</div>

---

# The Hardcoded Problem

<!-- classes: center-slide -->

# Your code hits port 443.
# You want localhost.
# Do you change the code?

---

# 14-18 mins: Controlling Chaos

<!-- classes: center-slide -->

<div style="font-size: 24px;">

### You Must Be God of Your Environment
To test resilience, you need to control:
1.  **Time** (`time-machine`)
2.  **Network** (`hookdns` / Socket Hijacking - *Note: L3/L4 only*)

</div>

---

# Time Machine

<!-- classes: code-slide -->

<div style="font-size: 24px;">

Don't wait for `sleep()`. Freeze the universe.

```python
import time_machine
import datetime

@time_machine.travel("2026-01-01 12:00")
def test_expired_token_logic():
    token = create_token(expires_in_hours=1)
    
    # ... one second later ...
    with time_machine.travel(datetime.timedelta(hours=1, seconds=1)):
        assert is_expired(token)
```

</div>

---

# Black Box HTTP Mocks (Advanced)

<!-- classes: code-slide -->

<div style="font-size: 24px;">

### The Problem
You want to test your Agent against a local mock server, but the Agent is hardcoded to hit `api.stripe.com`.
Changing env vars (`STRIPE_ENDPOINT=localhost`) changes the code path.

### The Solution: DNS Hijacking
Trick the socket.

```python
# Redirect api.stripe.com -> 127.0.0.1
# The Agent code DOES NOT CHANGE.
with dns_override("api.stripe.com", "127.0.0.1"):
    agent.run("Check subscription") 
```

</div>

---

# Testing Fallbacks (Retry Config)

<!-- classes: code-slide -->

<div style="font-size: 24px;">

### Dependency Injection allows Retry Config
Don't mock the retry loop. Inject the strategy.

```python
# Production
client = httpx.Client(transport=RetryTransport(retries=3))

# Testing (Fail Fast)
client = httpx.Client(transport=RetryTransport(retries=0))
```

</div>

---

# The Bottleneck

<!-- classes: center-slide -->

# We have fast tests.
# Who writes them?

---

# 18-24 mins: The AI Twist (SDD)

<!-- classes: center-slide -->

<div style="font-size: 24px;">

### "How do we do this fast?"

### Spec-Driven Development (SDD)
1.  **Standards:** `specs/standards/` defines the skills.
2.  **Spec:** AI generates a Markdown Spec.
3.  **Code:** AI writes Pytest skeleton from Spec.

### Value
The Spec is the **Long Term Memory**.
When tests fail, you blame the Spec, not the code.

</div>

---

# Summary

<!-- classes: center-slide -->

<div style="font-size: 24px;">

### The Roadmap

1.  **Design:** Inject dependencies.
2.  **Truth:** Use VCR (Blackbox) over Manual Mocks.
3.  **Control:** Hijack Time & DNS.
4.  **Workflow:** SDD (Spec -> Test).

<br>

**Write specs. Record tapes. Freeze time.**

</div>

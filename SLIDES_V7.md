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
  .aha { border-left: 8px solid #27ae60; padding: 20px; background: #eafaf1; font-weight: bold; font-size: 1.1em; }
---

# Taming Regression
## Real-World PyTest & The "Integration is Truth" Philosophy

**AgentCon HK 2026**
*Workshop Demo*

---

# The Pain

## "Who here trusts their test suite?"

- **The Problem**: We write mocks that pass, but the app fails in production because the API changed.
- **The Reality**: The "Green Suite" is often an illusion.
- **The Result**: Fear of deployment.

---

# The Goal

## Real World Usage @ Unit Test Speed

We want tests that:
1.  Verify the **Real System** (not a fantasy version).
2.  Run fast enough to run on every save.
3.  Catch regression *before* the pager goes off.

---

# Design for Testability (03:00)

<div class="ponder">

### 🧊 The Chill Tip

"If it's hard to test, your design is probably wrong."

</div>

Don't fight the test framework. Fix the code.

---

# The Bad Way: Hard to Test

**Hidden Dependencies + Global State**

```python
def process_payment(user_id, amount):
    # Hidden dependency! Hard to swap out.
    user = db.get_user(user_id)
    
    # Network call buried inside.
    # To test this, you have to monkeypatch 'stripe.Charge.create'
    stripe.Charge.create(amount=amount)
    
    email_client.send_receipt(user.email)
```

---

# The Good Way: Easy to Test

**Dependency Injection (DI)**

```python
def process_payment(user_id, amount, db=None, stripe=None):
    # Dependencies are explicit input arguments.
    # Easy to pass a FakeDB or FakeStripe in tests.
    
    db = db or RealDB()
    stripe = stripe or RealStripe()
    
    user = db.get_user(user_id)
    stripe.charge(amount)
```

---

# The Philosophy

> "I get paid for code that works, not for tests, so my philosophy is to test as little as possible to reach a given level of confidence." — Kent Beck

We don't want *more* tests. We want **better** tests.

---

# Integration is Truth (08:00)

**Unit tests verify logic.**
**Integration tests verify value.**

If your unit tests pass but your integration fails... you have a failing system.

---

# The Scenario

You are integrating with **Stripe** or **OpenAI**.

- These are complex, evolving 3rd-party systems.
- You cannot control them.
- You cannot (accurately) mock them manually.

---

# The Trap: Manual Mocks

```python
# The "Bad Way"
def test_stripe_charge():
    with mock.patch("stripe.Charge.create") as m:
        # You are guessing what Stripe returns!
        m.return_value = {"id": "ch_123", "paid": True}
        
        assert process_payment(...) == "Success"
```

**Why this fails:** Stripe adds a field, or changes "paid" to "status": "succeeded". Your test stays green. **Your app crashes.**

---

# The Solution: The Proxy Pattern

Don't guess. **Record.**

1.  **Hit the Real Endpoint** (Once).
2.  **Capture the Truth** (VCR Cassette).
3.  **Freeze it** (Replay forever).

---

# Demo: VCR.py

```python
@pytest.mark.vcr
def test_stripe_charge_real(client):
    # This hits the REAL Stripe API the first time.
    # It generates 'cassettes/test_stripe_charge.yaml'.
    
    resp = client.charge(100)
    assert resp["status"] == "succeeded"
```

---

# The "Aha!" Moment

<div class="aha">

"I didn't write this mock data. The internet wrote it for me."

</div>

Your test data is now a **fact**, not a **fiction**.

---

# Controlling Chaos (14:00)

Real software exists in time and space.
Tests should exist in a vacuum.

**How do we reconcile this?**

---

# Freezing Time

Tests relying on `datetime.now()` are flaky.
**Stop waiting. Start traveling.**

```python
import time_machine

def test_daily_digest_email():
    # Force the system to believe it is Monday morning
    with time_machine.travel("2026-02-09 09:00:00"):
        send_digest()
        assert email.sent is True
```

---

# Testing Fallbacks (Resilience)

Mocks *do* have a place: **Simulating Disaster.**

You can't easily force Stripe to time out. But you can mock it.

```python
def test_retry_on_timeout(client, mock_sleep):
    # Simulate a network disaster
    mock_stripe.side_effect = [TimeoutError, TimeoutError, "Success"]
    
    client.charge(100)
    
    # Assert that we retried 3 times
    assert mock_stripe.call_count == 3
```

---

# The AI Twist (18:00)

**Spec-Driven Development (SDD)**

"How do we do this fast in 2026?"

1.  **Record a Video**: Ramble about the feature on Loom.
2.  **Transcribe to Spec**: AI generates the Markdown Spec (OpenAPI).
3.  **Generate Tests**: AI writes the `pytest` skeleton from the Spec.

---

# The Spec as Memory

The **Spec** becomes the Long Term Memory.

- If tests fail, you check the Spec.
- The Spec is the contract. The Code is just the implementation.

---

# Summary

1.  **Don't write mocks manually**: Let the internet write them (VCR).
2.  **Design for Testability**: DI is your friend.
3.  **Control the Environment**: Freeze time, mock disasters.
4.  **Spec-Driven**: Use AI to bridge the gap between intent (Video) and rigor (Test).

---

# Outro

**"Write specs, record tapes, freeze time."**

Thanks.

*Code & Slides: gitea.alexhomelab.app/agent/pytest-workshop-demo*

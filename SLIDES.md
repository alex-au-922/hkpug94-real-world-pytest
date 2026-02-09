---
marp: true
theme: default
paginate: true
header: 'Taming Regression: High-Rigor Testing for Modern Dev'
footer: '© 2026 | pytest-workshop-demo'
style: |
  section {
    background-color: #f5f5f5;
    font-family: 'Helvetica', sans-serif;
  }
  h1 { color: #2c3e50; }
  h2 { color: #34495e; }
  code { background-color: #e8e8e8; }
---

# Taming Regression
## Building Resilient Test Suites for Complex Systems

**Workshop**
February 2026

---

# 0-3m: The Pain of Brittle Tests
## The Mocking Trap

- **The Symptom**: Tests pass, production fails.
- **The Cause**: Over-reliance on "perfect" mocks that drift from reality.
- **The Result**: Refactoring becomes a nightmare because tests are coupled to implementation details rather than behavior.

> "A mock is a promise that you'll eventually forget to keep."

---

# 3-8m: Design for Testability
## Dependency Injection (DI)

**Hard to Test (Static/Global state):**
```python
def get_user_data(user_id):
    # Hardcoded global client
    return requests.get(f"https://api.acme.com/users/{user_id}").json()
```

**Easy to Test (DI):**
```python
def get_user_data(user_id, client=None):
    client = client or requests.Session()
    return client.get(f"https://api.acme.com/users/{user_id}").json()
```

---

# 8-14m: Integration is Truth
## The VCR / Proxy Pattern

Stop mocking external APIs manually. Use **VCR.py** to capture real interactions.

- **Record once**: Run against the real staging API.
- **Replay forever**: Deterministic, fast, and 100% accurate to the protocol.

```python
import vcr

@vcr.use_cassette('cassettes/user_api.yaml')
def test_get_user_data():
    data = get_user_data(123)
    assert data['username'] == 'jdoe'
```

---

# 14-18m: Controlling Chaos
## Deterministic Testing of Non-Determinism

### Time Travel with `time-machine`
```python
import time_machine

@time_machine.travel("2026-01-01 00:00:00")
def test_subscription_expiry():
    assert is_expired(user) is False
```

### Network Failure with `hookdns`
Simulate DNS failures or redirect traffic to local proxies without changing application code.

---

# 18-24m: The AI Twist
## Spec-Driven Development

**The Flow**:
1. **Video/Demo**: Record a walkthrough of the feature.
2. **AI Specification**: Use LLMs to extract a formal OpenAPI/JSON schema from the video.
3. **Contract Test**: Generate `pytest` suites that validate the implementation against the AI-generated spec.

*This bridges the gap between "what we saw" and "what we ship".*

---

# 24-25m: Q&A / Outro

- **Key Takeaway**: Move from implementation-testing to behavior-contracting.
- **Next Steps**: Check the `/tests/integration` folder for examples.

**Thank you!**
Questions?

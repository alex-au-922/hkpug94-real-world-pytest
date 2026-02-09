---
marp: true
theme: default
paginate: true
header: 'High-Rigor Testing Workshop'
footer: '© 2026 | pytest-workshop-demo'
style: |
  section {
    background-color: #fdfdfd;
    font-family: 'Inter', 'Segoe UI', sans-serif;
  }
  h1 { color: #1a2a6c; }
  h2 { color: #b21f1f; }
  code { background-color: #f4f4f4; color: #d63384; }
  .grid-2 {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 20px;
  }
  blockquote {
    border-left: 10px solid #ccc;
    padding: 10px 20px;
    background: #f9f9f9;
    font-style: italic;
  }
---

# Taming Regression
## Engineering Resilient Test Suites for Complex Systems

**Deep-Dive Workshop**
February 2026

![meme - integration is truth](https://imgflip.com/s/meme/Two-Buttons.jpg)
*(Me choosing between: Mock everything / Test reality)*

---

# 0-3m: The "Green Suite" Illusion
## Why Your CI is Lying to You

![meme - trusting your tests](https://i.redd.it/0m6r628d67k41.jpg)
*Expectation: 100% Coverage | Reality: Production Crash*

- **The Mocking Debt**: Manual mocks are maintenance-heavy lies.
- **Drift**: External APIs change; your `unittest.mock` doesn't.
- **Implementation Coupling**: Tests break on refactor, even if behavior is identical.

> "A mock is a technical debt instrument with an variable interest rate."

---

# 3-8m: Design for Testability
## Side-by-Side: The DI Evolution

<div class="grid-2">
<div>

### ❌ Hard to Test
*Static/Global Coupling*

```python
# main.py
def get_user(id):
    # Hardcoded global client
    # Cannot swap for tests
    return requests.get(
        f"https://api.acme.com/u/{id}"
    ).json()
```
</div>
<div>

### ✅ Easy to Test
*Dependency Injection*

```python
# main.py
def get_user(id, session=None):
    # Defaults to real, 
    # allows injection
    session = session or requests.Session()
    return session.get(
        f"https://api.acme.com/u/{id}"
    ).json()
```
</div>
</div>

---

# 8-14m: VCR.py - The Golden Standard
## Recording Reality for Determinism

![meme - the internet wrote my mocks](https://imgflip.com/s/meme/Expanding-Brain.jpg)
*(Brain: Manual Mocks -> Factories -> VCR.py -> Real-time Proxy)*

### Advanced VCR Logic
```python
import vcr

my_vcr = vcr.VCR(
    serializer='yaml',
    cassette_library_dir='tests/cassettes',
    record_mode='once',
    match_on=['method', 'scheme', 'host', 'port', 'path', 'query'],
    filter_headers=['authorization', 'X-Api-Key'], # Scrub secrets!
    filter_query_parameters=['token'],
)

@my_vcr.use_cassette('auth_flow.yaml')
def test_login():
    ...
```

---

# VCR Strategy: Git & Security

### 1. Scrubbing Logic
Use `before_record_response` to redact PII:
```python
def scrub_sensitive_data(response):
    if 'email' in response['body']['string']:
        response['body']['string'] = response['body']['string'].replace(email, '[REDACTED]')
    return response
```

### 2. Git Strategy
- **Commit Cassettes**: Treat them as "Snapshot Contracts". 
- **CI Replay**: Always run CI in `record_mode='none'` to ensure no stealth network calls occur.
- **Manual Refresh**: Delete cassettes when the upstream API version bumps.

---

# 14-18m: Global Control
## Mocking the Environment, Not the Code

### `conftest.py`: The Powerhouse
```python
# tests/conftest.py
import pytest
import time_machine
import hookdns

@pytest.fixture(autouse=True)
def freeze_time():
    # Force every test to start at a deterministic point
    with time_machine.travel("2026-02-09 15:00:00"):
        yield

@pytest.fixture(scope="session", autouse=True)
def block_external_dns():
    # Ensure no accidental leaks to production DNS
    with hookdns.block(allow=["localhost", "127.0.0.1"]):
        yield
```

---

# 18-24m: Spec-Driven Development (SDD)
## Bridging "Observed Behavior" and "Code"

### The Markdown Spec Example
Before coding, define the contract in a structured markdown format that AI can validate:

```markdown
# API Contract: User Service
## Endpoint: GET /v1/users/{id}

### Success Response (200 OK)
- **Body**: JSON
- **Fields**:
  - `id`: UUID (Required)
  - `status`: Enum[active, suspended]
  - `metadata`: Object (Optional)

### Error (404 Not Found)
- **Condition**: User ID does not exist in DB.
```

---

# The SDD Workflow

1. **Record**: Capture a session with the legacy/external system.
2. **Abstract**: Use an LLM to turn VCR cassettes + logs into the **Markdown Spec**.
3. **Validate**: Generate a `pytest` suite from the Spec using `hypothesis` or `schemathesis`.

![meme - mocking vs integration](https://imgflip.com/s/meme/Batman-Slapping-Robin.jpg)
*(Robin: "But I mocked the response object!" | Batman: "THE PROTOCOL IS THE TRUTH!")*

---

# 24-25m: High-Rigor Checklist

1. **DI over Globals**: Is your client injectable?
2. **VCR over Manual Mocks**: Is your "mock" actually a recorded wire-trace?
3. **Time/Network Control**: Is `time.now()` a constant in your tests?
4. **Spec-First**: Do you have a Markdown Spec or OpenAPI schema as the source of truth?

**Questions?**
Check out `/tests/integration` in the demo repo.

# Technical Stack & Constraints

## Core Tools
- **Framework:** `pytest`
- **Recording:** `pytest-recording` (VCR.py wrapper)
- **Time Control:** `time-machine` (faster/cleaner than `freezegun`)
- **AI Framework:** `pydantic-ai` (demonstrating modern Agent testing)
- **Mocking:**
    - **Network:** `vcr` (primary), `hookdns`/socket hijacking (advanced/chaos).
    - **Internal:** `unittest.mock` (ONLY for call verification/spying, NOT for data mocking if avoidable).

## Patterns

### 1. Black Box Network Interception
**Goal:** Redirect traffic destined for real domains to local mocks without changing application config (env vars).
**Mechanism:** `hookdns` (lib) or low-level socket patching.
**Code Snippet Idea:**
```python
# Instead of changing env var AWS_ENDPOINT=localhost:1234
with dns_override("api.stripe.com", "127.0.0.1"):
    agent.run("Check my bill") # Agent thinks it's hitting Stripe
```

### 2. Pydantic AI Testing
**Goal:** Test an Agent that dynamically calls tools.
**Constraint:** Do NOT mock the LLM client internals manually.
**Strategy:**
- Use VCR to record the LLM interaction (deterministic input).
- Use VCR or Network Interception to handle the Tool execution (deterministic side effects).

### 3. SDD (Spec-Driven Development)
**Artifacts:**
- `specs/*.md`: The source of truth.
- `tests/test_generated_*.py`: Tests derived from specs.
- **Workflow:** Video -> Markdown Spec -> Pytest.

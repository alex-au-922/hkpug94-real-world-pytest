# HKPUG #94 Talk: Taming Regression - Real World Pytest

## Narrative Arc (25 Minutes)

### 0-3 mins: The "I Hate Testing" Intro
- **Start with the pain:** "Who here trusts their test suite?"
- **The Problem:** We write mocks that pass, but the app fails in production because the API changed.
- **The Goal:** Tests that feel like "Real World" usage but run at "Unit Test" speed.

### 3-8 mins: Design for Testability (The Kent Beck moment)
- **Philosophy:** Don't just test functionality; test interfaces.
- **Chill Tip:** "If it's hard to test, your design is probably wrong."
- **Comparison:**
    - **Hard to Test:** Huge function, hidden dependencies (e.g., `boto3.client` inside), global state.
    - **Easy to Test:** Dependency Injection, clear boundaries.

### 8-14 mins: The "Integration is Truth" Strategy (The Meat)
- **Philosophy:** Integration tests verify the *connection* logic. Unit tests only verify isolated logic. Isolated correctness != Integrated correctness.
- **Scenario:** Pydantic AI Agent accessing a 3rd party API (e.g., Stripe/OpenAI).
    - *Why Pydantic AI?* Dynamic tool calling makes static mocking nightmares. The agent decides *how* to call; you can't easily patch internals.
- **Bad Way:** `mock.return_value = {...}`. Fragile, coupling to implementation details.
- **Good Way (The Proxy):** VCR (pytest-recording).
    - Hit real endpoint once -> Capture Truth -> Freeze it.
    - **Demo:** `@pytest.mark.vcr`. Show generated YAML cassette.
- **Aha! Moment:** "I didn't write this mock data. The internet wrote it for me."

### 14-18 mins: Controlling Chaos (Time, Black box HTTP mocks, Fallbacks)
- **Time Machine:** `time_machine.travel`. Test "expired token" or "daily digest".
- **Black Box HTTP Mocks (Advanced):**
    - **Technique:** `hookdns` / Socket Hijacking.
    - **Why:** Redirect traffic from a valid domain (e.g., `aws.amazon.com`) to a local proxy/mock *without* changing env vars or application code.
    - **Capability:** Intercept specific paths, or forward with valid SigV4 signatures.
- **Testing Fallbacks:**
    - Use `unittest.mock` ONLY for internal function call validation (e.g., `mock.assert_has_calls()`).
    - Verify retry logic/fallback endpoints after 5xx errors.

### 18-24 mins: The AI Twist (Spec-Driven Development)
- **The Shift:** "How do we do this fast in 2026?"
- **Workflow (SDD):**
    1.  **Record:** Loom video rambling about feature.
    2.  **Transcribe -> Spec:** AI (VertexAI/Claude) generates Markdown Spec.
    3.  **Generate Tests:** AI reads Spec -> writes pytest skeleton.
- **Value:** The Spec is the "Long Term Memory". If tests fail, check the Spec.

### 24-25 mins: Q&A / Outro
- "Write specs, record tapes, freeze time. Thanks."

## Key Themes
- **Integration is Truth:** Blackbox the network boundaries.
- **Design:** Dependency Injection is non-negotiable.
- **Modernity:** Test Agents, not just functions. Use SDD.

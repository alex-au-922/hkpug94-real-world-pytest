---
name: black-box-python-testing
description: "Enabling developers to perform real-world e2e and integration tests without explicit, low-value mocks. Use this skill when writing e2e tests, integration tests, or pure black-box tests in Python. Triggers on: (1) writing tests that hit real network boundaries (APIs, databases, external services), (2) testing resilience/fallback logic, (3) testing time-dependent behavior, (4) testing rate limits or error scenarios that cannot be reproduced on demand, (5) replacing fragile internal mocks (unittest.mock.patch) with boundary-level test doubles, (6) any test that needs determinism + fidelity without sacrificing speed. Keywords: e2e-testing, integration-testing, pure-black-box-testing, vcr, cassette, dns-hijack, time-freeze."
---

# Black-Box Python Testing

Test real behavior at unit speed. Record reality once, replay forever, and only mock the physics.

## Core Philosophy

### Map vs. Territory

Two fundamentally different kinds of test doubles:

1. **Internal mocks (`unittest.mock.patch`)** — mock your *implementation*. "Did `get_data()` run?" Fragile: breaks on rename. Auth, serialization, and network layers never execute. You *hope* configs are right.

2. **Boundary mocks (VCR cassettes, DNS hijack)** — mock *reality at the edge*. "Did HTTP `GET /api` happen with correct headers?" Robust: survives refactoring. The entire application stack runs; only the network socket is intercepted.

**Rule: always prefer boundary mocks over internal mocks.** Reserve `unittest.mock.patch` exclusively for the *spy pattern* (observing call order without altering behavior).

### The Three Lies of Internal Mocks

1. **Refactor penalty** — rename a class, `patch('old.Name')` breaks. Developers stop refactoring.
2. **Silent auth failure** — forgot the API key? Mock returns data anyway. Green tests, `401` in prod.
3. **Data drift** — upstream changes `id` to `uuid`. Hand-written mock still returns `id`.

### What We Want From Tests

| Property | Meaning |
|---|---|
| **Fidelity** | Exercise real network boundaries, auth, serialization |
| **Speed** | Feedback in seconds, not minutes |
| **Determinism** | 100% reproducible across machines and time |

## Design for Testability

Dependency injection is the prerequisite. Never hide I/O inside functions.

```python
# BAD — hidden dependency, requires monkeypatching
def scan_sky(date: str):
    with httpx.Client() as c:
        return c.get("https://api.example.com/...")

# GOOD — injectable client, testable with real, mock, or VCR
class DataClient:
    def __init__(self, client: httpx.Client):
        self._client = client

    def fetch(self, date: str):
        return self._client.get(...)
```

## Recommended Toolchain

| Purpose | Library | PyPI |
|---|---|---|
| Cassette record/replay | `pytest-recording` (wraps `vcrpy`) | `pytest-recording` |
| Auto-delete failed cassettes | `pytest-vcr-delete-on-fail` | `pytest-vcr-delete-on-fail` |
| DNS hijacking | `hookdns` | `hookdns` |
| Local HTTPS server | `pytest-httpserver` | `pytest-httpserver` |
| Fake TLS certificates | `trustme` | `trustme` |
| Time freezing | `time-machine` | `time-machine` |
| CLI invocation | `click.testing.CliRunner` | (bundled with `click`) |

Install all dev dependencies:

```
pip install pytest pytest-recording pytest-vcr-delete-on-fail hookdns pytest-httpserver trustme time-machine
```

## Technique Decision Tree

Choose the right technique for each scenario:

```
Is the test about a HAPPY PATH with a real external API?
  YES --> Use VCR cassette replay (see references/vcr-cassette-replay.md)

Does the test depend on the current time / date?
  YES --> Combine VCR with time-machine (see references/time-control.md)

Need to simulate an ERROR the real API won't produce on demand?
  (rate limit, 500, timeout, malformed response)
  YES --> Use DNS hijack + pytest-httpserver (see references/dns-hijack-socket-redirect.md)

Need to verify the ORDER or COUNT of internal calls without changing behavior?
  YES --> Use the spy pattern (see references/spy-pattern.md)

Need to intercept HTTPS traffic to localhost?
  YES --> Set up hybrid SSL context (see references/conftest-ssl-fixtures.md)
```

## Workflow

1. **Design** — inject dependencies (`Client(httpx_client)`)
2. **Record truth** — use `@pytest.mark.vcr` for happy-path tests; hit real APIs once
3. **Control time** — wrap time-dependent tests with `time_machine.travel()`
4. **Simulate failures** — use DNS hijack + `pytest-httpserver` for error paths
5. **Spy on internals** — use pass-through `side_effect` spy for call-order verification
6. **Secure fixtures** — filter secrets in `vcr_config`, use hybrid SSL for HTTPS interception

## References

Detailed patterns, code examples, and configuration for each technique:

- **[VCR Cassette Replay](references/vcr-cassette-replay.md)** — record/replay HTTP interactions, secret filtering, cassette management
- **[DNS Hijack & Socket Redirect](references/dns-hijack-socket-redirect.md)** — intercept traffic to real hostnames, simulate errors
- **[Time Control](references/time-control.md)** — freeze/travel time for deterministic time-dependent tests
- **[Spy Pattern](references/spy-pattern.md)** — observe call order and count without altering behavior
- **[Conftest & SSL Fixtures](references/conftest-ssl-fixtures.md)** — hybrid TLS context, socket redirect, reusable fixtures

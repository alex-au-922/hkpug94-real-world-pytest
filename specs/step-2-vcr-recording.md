# Step 2: VCR Recording

## Problem
Testing real APIs often requires making actual network calls, which can be:
1. Slow.
2. Flaky.
3. Expensive (if API is metered).
4. Dependent on external state.

## Solution
Use `pytest-recording` (which uses `vcrpy`) to record real API responses into YAML files ("cassettes"). Subsequent test runs will play back the recorded response instead of hitting the real API.

## Benefits
- Fast tests.
- Offline testing capability.
- Deterministic results.
- Easy to inspect the API interaction in YAML.

## Usage
1. Annotate test with `@pytest.mark.vcr`.
2. Run `pytest --record-mode=once` to capture the first response.
3. Subsequent runs just use `pytest`.

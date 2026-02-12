---
marp: true
paginate: true
theme: default
---

# Taming Regression: Real World Pytest
<!-- classes: title-slide -->

## Moving Beyond "It Works on My Machine"

<br>
<br>

**Alex Au**
*HKPUG #94 - Controlling Reality: Tests & AI Memory*

---

# The "I Hate Testing" Intro

<!-- classes: center-slide -->
<style scoped>
div { font-size: 28px; line-height: 1.4; }
</style>

<div>

### The Scenario
You test locally. It works. ✅
You push to CI. It fails. ❌

### The Problem
* **Mock Fatigue:** You mocked the DB, the API, and the Filesystem.
* **False Confidence:** Your tests passed because your mocks were perfect, but your understanding of reality was wrong.

> "We are testing our implementation of the mock, not the software."

</div>

---

# The Goal: Real World Usage @ Unit Speed

<!-- classes: center-slide -->
<style scoped>
div { font-size: 28px; line-height: 1.4; }
</style>

<div>

### The Sweet Spot
We are targeting the gap between *Unit Tests* (fast, isolated, fake) and *E2E Tests* (slow, brittle, real).

### What We Want
1. **Fidelity:** Actually hit network boundaries.
2. **Speed:** Feedback in **seconds**, not minutes.
3. **Determinism:** 100% reproducible.

**We want the confidence of E2E with the DX of Unit.**

</div>

---

# The Scenario: Planetary Defense ☄️

<!-- classes: center-slide -->
<style scoped>
div { font-size: 28px; line-height: 1.4; }
</style>

<div>

### The Mission
We are building an AI Guardian.
1. **Input:** Check **NASA** (`api.nasa.gov`) for asteroids.
2. **Logic:** If size `> 1km` AND impact `< 48 hours`...
3. **Action:** Send alert via **Ntfy** (`ntfy.sh`).

### The Challenge
* NASA API is slow and rate-limited.
* We can't wait for a real asteroid to test it.
* We can't spam real phones.

</div>

---

# Design for Testability

<!-- classes: code-slide -->
<style scoped>
div { font-size: 24px; }
.col-container { display: flex; gap: 20px; }
.col { flex: 1; }
</style>

<div>

**"I get paid for code that works, not for tests." — Kent Beck**

<div class="col-container">

<div class="col">

### ❌ Hard to Test
Hidden dependencies. Hardcoded URLs.

```python
def scan_sky(date: str):
    # ❌ HIDDEN DEPENDENCY
    with httpx.Client() as c:
        return c.get("https://api.nasa...")
```
*Requires monkeypatching.*

</div>

<div class="col">

### ✅ Easy to Test
Dependency Injection.

```python
class NEODataClient:
    # ✅ INJECTED
    def __init__(self, client: httpx.Client):
        self._client = client

    def fetch(self, date: str):
        return await self._client.get(...)
```
*Inject Real, Mock, or VCR client.*

</div>
</div>
</div>

---

# The Philosophy: Map vs. Territory

<!-- classes: center-slide -->
<style scoped>
div { font-size: 28px; line-height: 1.4; }
</style>

<div>

### The Question
"If we mock the network with `httpserver` or `vcr`, aren't we still mocking?"

### The Difference

#### **Internal Mocks (`patch`)**: Mock your *Implementation*.
  - "Did the function `get_data()` run?"
  - **Fragile:** Breaks if you rename the function.

#### **Boundary Mocks (`vcr`/`hookdns`)**: Mock the *Reality*.
  - "Did the HTTP request `GET /api` happen?"
  - **Robust:** Survives refactoring.

</div>

---

# Visualizing the Stack: What are you actually testing?

<!-- classes: center-slide -->

<div class="stack-wrapper">

<style>
/* SCOPED CSS */
.stack-wrapper {
    display: flex;
    gap: 20px; /* Reduced gap between columns */
    justify-content: space-between;
    font-family: 'Courier New', monospace;
    width: 100%;
    margin-top: 0px; /* Removed top margin to pull it up */
}

.stack-wrapper .col {
    width: 48%; /* Slightly wider columns */
    display: flex;
    flex-direction: column;
    align-items: center;
}

.stack-wrapper h3 {
    text-align: center;
    margin-bottom: 10px;
    font-size: 24px; /* Smaller Header */
    color: #333;
    border-bottom: 2px solid #ddd;
    width: 100%;
}

.stack-wrapper .layer {
    width: 100%;
    padding: 6px; /* MUCH smaller padding inside boxes */
    margin: 2px 0;
    border-radius: 4px;
    font-weight: bold;
    font-size: 16px; /* Smaller text inside boxes */
    text-align: center;
    color: white;
    box-shadow: 2px 2px 4px rgba(0,0,0,0.1);
}

.stack-wrapper .real { background: #2E7D32; border: 1px solid #1B5E20; }
.stack-wrapper .mock { background: #C62828; border: 1px solid #B71C1C; }
.stack-wrapper .intercept { background: #F9A825; color: black; border: 1px solid #F57F17; }

.stack-wrapper .skip {
    background: #f0f0f0;
    color: #999;
    border: 1px dashed #bbb;
    box-shadow: none;
}

.stack-wrapper .arrow {
    font-size: 14px; /* Tiny arrows */
    color: #777;
    margin: -3px 0; /* Negative margin pulls boxes closer together */
}

.stack-wrapper .result-box {
    margin-top: 10px;
    padding: 8px;
    background: #f4f4f4;
    border-left: 4px solid #555;
    font-size: 16px; /* Smaller result text */
    line-height: 1.3;
    color: #333;
    width: 100%;
}
</style>

<!-- LEFT COLUMN -->
<div class="col">
    <h3>Internal Mock (patch)</h3>
    <div class="layer real">1. Your Code</div>
    <div class="arrow">⬇</div>
    <div class="layer mock">2. httpx.get() (MOCKED)</div>
    <div class="arrow">⬇</div>
    <div class="layer skip">3. Auth Headers</div>
    <div class="layer skip">4. JSON Serializer</div>
    <div class="layer skip">5. Network Socket</div>
    <div class="result-box">
        <strong>Result:</strong> Layers 3-5 never run.<br>
        You <em>hope</em> configs are right.
    </div>
</div>

<!-- RIGHT COLUMN -->
<div class="col">
    <h3>Network Mock (hookdns)</h3>
    <div class="layer real">1. Your Code</div>
    <div class="arrow">⬇</div>
    <div class="layer real">2. httpx.get()</div>
    <div class="arrow">⬇</div>
    <div class="layer real">3. Auth Headers</div>
    <div class="layer real">4. JSON Serializer</div>
    <div class="arrow">⬇</div>
    <div class="layer intercept">5. Socket (HIJACKED)</div>
    <div class="result-box" style="border-left-color: #2E7D32;">
        <strong>Result:</strong> The <b>Whole Stack</b> runs.<br>
        You only mock the physics.
    </div>
</div>

</div>

---

# The Three Lies of Internal Mocks

<!-- classes: center-slide -->
<style scoped>
div { font-size: 28px; line-height: 1.5; }
</style>

<div>

1. **The Refactor Penalty:**
   You rename `NEOClient` to `SpaceService`. `patch('NEOClient')` crashes.
   *Result: You stop refactoring because tests are brittle.*

2. **The Silent Failure (Auth):**
   You forgot the API Key. The Mock returns data anyway.
   *Result: Green tests, `401 Unauthorized` in Prod.*

3. **The Data Drift:**
   NASA changes `id` to `uuid`. Your mock still returns `id`.
   *Result: Testing a fantasy. "Mocks rot. Reality doesn't."*

</div>

---

# Integration is Truth (VCR)

<!-- classes: code-slide -->
<style scoped>
div { font-size: 26px; }
</style>

<div>

**"I didn't write this mock data. The internet wrote it for me."**

1. Hit REAL NASA once. 2. Capture response. 3. Replay forever.

```python
@pytest.mark.vcr  # <-- The Magic
def test_ancient_big_asteroids(model_id: str):
    # 2015-09-06 was a scary day
    date = "2015-09-06" 
    
    result = CliRunner().invoke(main, ["--date", date])
    
    assert result.exit_code == 0
    assert "✅ Status: Safe" in result.output
```
*Zero manual mocks. 100% Deterministic.*

</div>

---

# The Time Trap & The Solution

<!-- classes: code-slide -->
<style scoped>
div { font-size: 26px; }
</style>

<div>

**Problem:** Logic depends on `Now`. If I record a tape today, next year the test fails because the asteroid is "old".

**Solution:** Be the God of Time (`time-machine`).

```python
@pytest.mark.vcr
def test_imminent_threat_alert(model_id: str, big_asteroid_date: str):
    with time_machine.travel(f"{big_asteroid_date} 00:00:00"):
        
        # Logic sees: (Impact - Now) < 48 hours. PANIC!
        result = CliRunner().invoke(main, ["--date", big_asteroid_date])
    
    assert "⚠️ Status: Dangerous ⚠️" in result.output

    # Verify the alert has been sent
    resp = httpx.get(f"https://ntfy.sh/{topic_name}/json?poll=1")
    assert "IMMINENT THREAT:" in resp.text
```

</div>

---

# Testing the Impossible: Rate Limits

<!-- classes: code-slide -->
<style scoped>
div { font-size: 24px; }
</style>

<div>

We cannot force NASA to send a 429 (Rate Limit). **We must spoof it.**
*Technique: DNS Hijack (`api.nasa.gov` -> `localhost`)*

```python
@pytest.mark.usefixtures("socket_redirect") 
def test_neo_rate_limit(httpserver, fake_host):
    # 1. Mock Server acts as NASA
    httpserver.expect_request("/neo/rest/v1/feed").respond_with_data(
        "Too Many Requests", status=429
    )
    
    # 2. DNS Spoofing
    with hosts({"api.nasa.gov": fake_host}):
        result = CliRunner().invoke(main, ...)
    
    # 3. Verify Agent handles it gracefully
    assert "System Error: Rate Limit" in result.output
```

</div>

---

# Testing Resilience: The "Spy" Pattern

<!-- classes: center-slide -->
<style scoped>
div { font-size: 28px; line-height: 1.5; }
</style>

<div>

### The Scenario
1. Try Local Cache (Fast).
2. If Cache Fails (500) -> Call NASA (Slow).

### The Problem
If we rely on `httpserver` response, we know it *worked*.
But did it **try** the cache first? Or did it skip it?

### The Solution
Use `unittest.mock` as a **Pass-Through Spy**.
Don't mock the *result*. Mock the *observation*.

</div>

---

# The "Side Effect" Trick

<!-- classes: code-slide -->
<style scoped>
div { font-size: 26px; }
</style>

<div>

We patch `httpx.Client.get`, but `side_effect=real` ensures the network call (to our hijacked server) still happens.

```python
# 1. Setup Network Failure
httpserver.expect_request("/neo/feed").respond_with_data("Error", status=500)

# 2. Spy on the Client (Pass-Through)
with patch.object(
    httpx.Client, "get", side_effect=httpx.Client.get, autospec=True
) as mock_spy:
  
    result = CliRunner().invoke(main, ...)
```

</div>

---

# Verifying the Timeline

<!-- classes: code-slide -->
<style scoped>
div { font-size: 24px; }
</style>

<div>

Now we verify the **sequence** of events.

```python
# Filter the traffic log
cache_calls = [c for c in mock_spy.call_args_list if "asteroid-cache" in str(c)]
nasa_calls  = [c for c in mock_spy.call_args_list if "api.nasa.gov" in str(c)]

# 1. Verify Resilience Logic
assert len(cache_calls) == 1, "Must try cache"
assert len(nasa_calls) == 1,  "Must fallback to NASA"

# 2. Verify Order
cache_time = mock_spy.call_args_list.index(cache_calls[0])
nasa_time  = mock_spy.call_args_list.index(nasa_calls[0])
assert cache_time < nasa_time, "Cache must be checked BEFORE NASA"
```

</div>

---

# Summary

<!-- classes: center-slide -->
<style scoped>
div { font-size: 30px; line-height: 1.6; }
</style>

<div>

### The Roadmap

1. **Design:** Inject dependencies. `NEOClient(httpx_client)`.
2. **Truth:** Use **VCR** for the "Happy Path" (NASA).
3. **Control:** Use **Time Machine** for Logic.
4. **Safety:** Use **HookDNS** + **Spies** for Resilience.

<br>

**Write specs. Record tapes. Freeze time.**

</div>

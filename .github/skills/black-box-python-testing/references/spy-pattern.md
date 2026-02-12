# Spy Pattern

Observe the order and count of internal calls without altering behavior. This is the **only** acceptable use of `unittest.mock.patch` in black-box testing.

## Table of Contents

- [Philosophy](#philosophy)
- [The Pass-Through Spy](#the-pass-through-spy)
- [Verifying Call Order](#verifying-call-order)
- [Verifying Call Count](#verifying-call-count)
- [Combining with DNS Hijack](#combining-with-dns-hijack)
- [Anti-Patterns](#anti-patterns)

## Philosophy

In black-box testing, we never mock return values. Real network calls still happen (via VCR replay or DNS-hijacked local server). But sometimes we need to verify *internal behavior*:

- Did the app try the cache **before** the API?
- Did it retry exactly 3 times?
- Did it call the alert service **after** detecting a threat?

The spy pattern patches a method but sets `side_effect` to the **original implementation**. The call goes through as normal — we just observe it.

## The Pass-Through Spy

```python
from unittest.mock import patch
import httpx

with patch.object(
    httpx.Client, "get",
    side_effect=httpx.Client.get,   # <-- pass-through: calls the real method
    autospec=True,                  # <-- enforces correct call signature
) as spy:
    result = run_my_app()

# spy.call_args_list contains every call that went through httpx.Client.get
```

### Key points

- `side_effect=httpx.Client.get` ensures the real method executes. No behavior change.
- `autospec=True` ensures the spy enforces the real method's signature, catching incorrect calls.
- The spy records all calls in `spy.call_args_list`.

## Verifying Call Order

Test that a cache is checked before falling back to an external API:

```python
@pytest.mark.usefixtures("socket_redirect")
def test_cache_then_api_fallback(httpserver, fake_target_host):
    # Cache returns 500 -> app should fall back to API
    httpserver.expect_request("/cache/data").respond_with_data(
        "Error", status=500
    )

    with (
        hosts({"cache-server.internal": fake_target_host}),
        patch.object(
            httpx.Client, "get",
            side_effect=httpx.Client.get,
            autospec=True,
        ) as spy,
    ):
        result = run_my_app()

    assert result.exit_code == 0

    # Filter calls by destination
    cache_calls = [c for c in spy.call_args_list if "cache-server" in str(c)]
    api_calls = [c for c in spy.call_args_list if "api.example.com" in str(c)]

    # Verify both were attempted
    assert len(cache_calls) == 1, "Must attempt cache"
    assert len(api_calls) == 1, "Must fall back to API"

    # Verify order: cache before API
    cache_idx = spy.call_args_list.index(cache_calls[0])
    api_idx = spy.call_args_list.index(api_calls[0])
    assert cache_idx < api_idx, "Cache must be checked before API"
```

## Verifying Call Count

Test that a retry mechanism makes the expected number of attempts:

```python
with patch.object(
    httpx.Client, "get",
    side_effect=httpx.Client.get,
    autospec=True,
) as spy:
    result = run_my_app()

api_calls = [c for c in spy.call_args_list if "api.example.com" in str(c)]
assert len(api_calls) == 3, "Should retry 3 times"
```

## Combining with DNS Hijack

The spy pattern is most powerful when combined with DNS hijack. The DNS-hijacked server controls *what* the app receives; the spy verifies *how* the app behaved internally.

```python
@pytest.mark.vcr                          # VCR for the successful fallback (real API)
@pytest.mark.vcr_delete_on_fail
@pytest.mark.usefixtures("socket_redirect")
def test_resilience_fallback(httpserver, fake_target_host):
    # Step 1: DNS-hijacked cache returns error
    httpserver.expect_request("/cache/data").respond_with_data(
        "Internal Server Error", status=500
    )

    # Step 2: Spy observes all httpx.Client.get calls
    with (
        hosts({"cache-server.internal": fake_target_host}),
        patch.object(
            httpx.Client, "get",
            side_effect=httpx.Client.get,
            autospec=True,
        ) as spy,
    ):
        result = run_my_app()

    # Step 3: Assert outcome (black-box)
    assert result.exit_code == 0

    # Step 4: Assert internal sequence (spy)
    cache_calls = [c for c in spy.call_args_list if "cache-server" in str(c)]
    api_calls = [c for c in spy.call_args_list if "api.example.com" in str(c)]
    assert len(cache_calls) >= 1
    assert len(api_calls) >= 1
    assert spy.call_args_list.index(cache_calls[0]) < spy.call_args_list.index(api_calls[0])
```

## Anti-Patterns

### DO NOT mock return values

```python
# BAD — this is an internal mock, not a spy
with patch.object(httpx.Client, "get", return_value=fake_response):
    ...

# GOOD — pass-through spy
with patch.object(httpx.Client, "get", side_effect=httpx.Client.get, autospec=True):
    ...
```

### DO NOT use the spy to change behavior

```python
# BAD — side_effect should be the original, not a custom function
def custom_get(self, url, **kwargs):
    if "cache" in url:
        raise ConnectionError("fake failure")
    return httpx.Client.get(self, url, **kwargs)

with patch.object(httpx.Client, "get", side_effect=custom_get):
    ...

# GOOD — use DNS hijack to control the server response instead
httpserver.expect_request("/cache").respond_with_data("Error", status=500)
```

The spy **observes**. The DNS-hijacked server **controls**. Keep these concerns separate.

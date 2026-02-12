# VCR Cassette Replay

Record real HTTP interactions once, replay them deterministically forever.

## Table of Contents

- [How It Works](#how-it-works)
- [Basic Usage](#basic-usage)
- [Secret Filtering (vcr_config)](#secret-filtering)
- [Cassette Management](#cassette-management)
- [Auto-Delete on Failure](#auto-delete-on-failure)
- [Ignoring Hosts](#ignoring-hosts)
- [When to Re-Record](#when-to-re-record)

## How It Works

1. **First run** (no cassette file exists): the test hits the real API. `pytest-recording` captures every HTTP request/response pair into a YAML file (the "cassette").
2. **Subsequent runs**: the cassette is replayed. No network traffic. Deterministic and fast.

The cassette is committed to version control — the entire team replays the same reality.

## Basic Usage

```python
import pytest
from click.testing import CliRunner
from myapp.main import main

@pytest.mark.vcr                  # enables cassette record/replay
@pytest.mark.vcr_delete_on_fail   # delete cassette if assertions fail (avoids stale tapes)
def test_fetch_data():
    result = CliRunner().invoke(main, ["--date", "2024-01-15"])

    assert result.exit_code == 0
    assert "expected output" in result.output
```

Cassette files are stored under `tests/cassettes/<test_module>/<test_name>.yaml` by default.

## Secret Filtering

**Critical:** never commit real API keys or tokens to cassettes. Configure `vcr_config` in `conftest.py`:

```python
@pytest.fixture(scope="module")
def vcr_config():
    return {
        # Scrub auth headers (Bearer tokens, API keys in headers)
        "filter_headers": [
            ("authorization", "Bearer DUMMY_KEY"),
            ("api-key", "DUMMY_KEY"),
        ],
        # Scrub URL query parameters (API keys in URLs)
        "filter_query_parameters": [
            ("api_key", "DUMMY_KEY"),
            ("token", "DUMMY_TOKEN"),
        ],
        # Don't record traffic to local test servers
        "ignore_hosts": ["testserver", "127.0.0.1", "localhost"],
        # Record mode: "once" records if no cassette exists, replays otherwise
        "record_mode": "once",
    }
```

### Filter options

| Option | Purpose | Example |
|---|---|---|
| `filter_headers` | Replace header values in cassette | `("authorization", "Bearer DUMMY")` |
| `filter_query_parameters` | Replace URL query param values | `("api_key", "DUMMY")` |
| `filter_post_data_parameters` | Replace POST body params | `("password", "REDACTED")` |
| `before_record_request` | Custom callable to transform requests | Remove cookies |
| `before_record_response` | Custom callable to transform responses | Truncate large bodies |
| `ignore_hosts` | Skip recording for these hosts | `["localhost", "testserver"]` |

## Cassette Management

### Directory structure

```
tests/
  cassettes/
    test_basics/
      test_fetch_data.yaml
      test_error_handling.yaml
    test_resilience/
      test_fallback_scenario.yaml
```

### Naming convention

By default, cassette names match `<test_module>/<test_function>.yaml`. Customize with:

```python
@pytest.mark.vcr("custom_cassette_name.yaml")
def test_something():
    ...
```

### Reviewing cassettes

Cassettes are human-readable YAML. Review them in PRs to catch:
- Leaked secrets (despite filters)
- Unexpected API calls
- Response schema changes

## Auto-Delete on Failure

Use `@pytest.mark.vcr_delete_on_fail` to automatically delete cassettes when tests fail. This prevents stale/partial cassettes from masking bugs on subsequent runs.

```python
@pytest.mark.vcr
@pytest.mark.vcr_delete_on_fail
def test_api_interaction():
    # If this test fails, the cassette is deleted
    # Next run will re-record from scratch
    ...
```

Without this, a cassette recorded during a broken test run could replay incorrect data forever.

## Ignoring Hosts

When combining VCR with DNS hijack (`pytest-httpserver`), exclude local test servers from recording:

```python
@pytest.fixture(scope="module")
def vcr_config():
    return {
        "ignore_hosts": ["testserver", "127.0.0.1"],
    }
```

This ensures VCR only captures external API traffic while DNS-hijacked traffic flows freely to the local mock server.

## When to Re-Record

Re-record cassettes when:
- The upstream API has changed its response schema
- You've added new API calls to the code under test
- The cassette was recorded with incorrect parameters
- You're debugging a production issue and need fresh data

Delete the cassette file and run the test with network access:

```bash
# Delete specific cassette
rm tests/cassettes/test_module/test_name.yaml

# Run test to re-record
pytest tests/test_module.py::test_name -v
```

# Time Control

Freeze or travel through time to make time-dependent logic deterministic.

## Table of Contents

- [The Problem](#the-problem)
- [The Solution: time-machine](#the-solution-time-machine)
- [Basic Usage](#basic-usage)
- [Combining with VCR](#combining-with-vcr)
- [Common Patterns](#common-patterns)
- [Pitfalls](#pitfalls)

## The Problem

Many tests depend on "now":
- "Alert if impact is within 48 hours" — but the recorded data is from 2015
- "Expire token after 30 minutes" — race condition if the test is slow
- "Generate daily report for today" — output changes every day

If you record a VCR cassette today, next year the same test may fail because the relationship between "now" and the recorded timestamps has changed.

## The Solution: time-machine

`time-machine` freezes or shifts the system clock at the C level. It affects `datetime.now()`, `time.time()`, `date.today()`, and all standard library time functions. Unlike `freezegun`, it works correctly with async code and C extensions.

```
pip install time-machine
```

## Basic Usage

```python
import time_machine
from datetime import datetime, UTC

def test_token_expiry():
    with time_machine.travel("2024-06-15 12:00:00"):
        token = create_token(expires_in_minutes=30)

        # Still valid at 12:29
        with time_machine.travel("2024-06-15 12:29:00"):
            assert token.is_valid()

        # Expired at 12:31
        with time_machine.travel("2024-06-15 12:31:00"):
            assert not token.is_valid()
```

### As a decorator

```python
@time_machine.travel("2024-01-01 00:00:00")
def test_new_year_logic():
    assert datetime.now().year == 2024
```

### With timezone awareness

```python
with time_machine.travel("2024-06-15 12:00:00", tick=False):
    now = datetime.now(tz=UTC)
    assert now.hour == 12
```

Set `tick=False` to freeze time completely (no progression). Default `tick=True` lets time advance normally from the travel point.

## Combining with VCR

The most powerful pattern: VCR provides recorded API data; time-machine makes "now" consistent with that data.

```python
@pytest.mark.vcr
@pytest.mark.vcr_delete_on_fail
def test_imminent_threat(recorded_date: str):
    """
    The cassette contains asteroid data from 'recorded_date'.
    Without time-travel, the app sees the asteroid as years old (safe).
    With time-travel, the app sees it as hours away (dangerous).
    """
    with time_machine.travel(f"{recorded_date} 00:00:00"):
        result = CliRunner().invoke(main, ["--date", recorded_date])

    assert "DANGEROUS" in result.output
```

### Why this works

1. VCR replays the response containing `close_approach_date: 2015-09-06`
2. `time_machine.travel("2015-09-06 00:00:00")` makes `datetime.now()` return Sept 6, 2015
3. The app calculates `impact_time - now = hours` instead of `impact_time - now = years`
4. Deterministic regardless of when the test actually runs

## Common Patterns

### Testing scheduled tasks

```python
@time_machine.travel("2024-03-01 09:00:00", tick=False)
def test_morning_report_triggers():
    scheduler = TaskScheduler()
    assert scheduler.should_run("morning_report")

@time_machine.travel("2024-03-01 22:00:00", tick=False)
def test_morning_report_skipped_at_night():
    scheduler = TaskScheduler()
    assert not scheduler.should_run("morning_report")
```

### Testing cache expiration

```python
def test_cache_ttl():
    with time_machine.travel("2024-01-01 12:00:00") as traveller:
        cache.set("key", "value", ttl_seconds=300)
        assert cache.get("key") == "value"

        # Jump forward 5 minutes
        traveller.shift(timedelta(seconds=301))
        assert cache.get("key") is None
```

### Testing relative time windows

```python
def test_alert_window():
    event_time = "2024-06-15 18:00:00"

    # 49 hours before: outside 48h window
    with time_machine.travel("2024-06-13 17:00:00"):
        assert not should_alert(event_time)

    # 47 hours before: inside 48h window
    with time_machine.travel("2024-06-13 19:00:00"):
        assert should_alert(event_time)
```

## Pitfalls

1. **Don't mix `tick=True` with timing-sensitive assertions.** If the test takes variable time to run, `datetime.now()` will vary. Use `tick=False` for deterministic assertions.

2. **Combine with VCR carefully.** If VCR records timestamps in the cassette, ensure the frozen time is consistent with those timestamps.

3. **Thread safety.** `time-machine` affects the entire process. If running tests in parallel (e.g., `pytest-xdist`), time travel in one test can leak into another. Use `tick=False` or isolate time-sensitive tests.

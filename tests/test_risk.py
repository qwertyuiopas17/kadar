"""Tests for the deterministic crack-movement risk engine."""
import sys
import os
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from backend.risk import Reading, evaluate, movement, rate_mm_per_week, debounced_level, next_due_days

NOW = datetime(2026, 11, 30, 12)
BASE = Reading(NOW - timedelta(days=42), 0.0, 0.0)


def series(points):
    return [Reading(NOW - timedelta(days=d), x, y) for d, x, y in points]


def test_movement_zero():
    r = Reading(NOW, 0.0, 0.0)
    assert movement(r, BASE) == 0.0


def test_movement_within_dead_band():
    r = Reading(NOW, 0.3, 0.3)
    assert movement(r, BASE) == 0.0


def test_movement_at_dead_band():
    r = Reading(NOW, 0.5, 0.0)
    assert movement(r, BASE) == 0.5


def test_stable_when_within_dead_band():
    out = evaluate(series([(28, 0, 0), (14, 0.3, 0), (0, 0, 0)]), BASE, NOW)
    assert out["level"] == "stable"


def test_amber_on_one_mm():
    out = evaluate(series([(21, 0.5, 0), (7, 1.0, 0), (0, 1.0, 0.5)]), BASE, NOW)
    assert out["level"] in {"amber", "red"}


def test_red_on_fast_rate():
    out = evaluate(series([(21, 0.5, 0), (14, 1.0, 0), (7, 1.5, 0), (0, 2.5, 0)]), BASE, NOW)
    assert out["level"] == "red"


def test_rain_jump_escalates_watch_to_amber():
    rain = {(NOW - timedelta(days=10)).date(): 92.0}
    out = evaluate(series([(20, 0.5, 0), (12, 0.5, 0), (8, 1.0, 0)]), BASE, NOW, rain)
    assert out["level"] in {"amber", "red"}


def test_critical_observation_forces_red():
    out = evaluate(series([(0, 0, 0)]), BASE, NOW, critical_observation=True)
    assert out["level"] == "red"


def test_debounce_needs_two_readings():
    result = debounced_level("stable", ["amber"])
    assert result == "stable"


def test_debounce_escalates_on_two():
    result = debounced_level("stable", ["amber", "amber"])
    assert result == "amber"


def test_debounce_critical_overrides():
    result = debounced_level("stable", ["stable"], critical_observation=True)
    assert result == "red"


def test_rate_needs_three_readings():
    result = rate_mm_per_week(series([(7, 1.0, 0), (0, 2.0, 0)]), BASE, NOW)
    assert result is None


def test_rate_with_enough_readings():
    result = rate_mm_per_week(series([(21, 0.5, 0), (14, 1.0, 0), (7, 1.5, 0), (0, 2.0, 0)]), BASE, NOW)
    assert result is not None and result > 0


def test_next_due_stable():
    assert next_due_days("stable") == 30


def test_next_due_red():
    assert next_due_days("red") == 1


def test_evaluate_returns_all_metrics():
    out = evaluate(series([(21, 0.5, 0), (14, 1.0, 0), (7, 1.5, 0), (0, 2.0, 0)]), BASE, NOW)
    for key in ["level", "rule", "movement", "rate", "acceleration", "rainJump"]:
        assert key in out


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])

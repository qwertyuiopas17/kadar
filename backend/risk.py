"""Deterministic crack-movement risk engine.

Thresholds are illustrative prototype defaults. A structural engineer must
calibrate them before real-world use.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta
from math import hypot

DEAD_BAND_MM = 0.5
HEAVY_RAIN_MM = 64.5  # IMD "heavy rain" lower bound, 24 h

THRESHOLDS = {
    "watch": {"movement": 0.5, "rate": 0.10},
    "amber": {"movement": 1.0, "rate": 0.25, "rain_jump": 0.5},
    "red":   {"movement": 2.0, "rate": 0.50, "accel": 2.0, "accel_min_rate": 0.25},
}
LEVELS = ["stable", "watch", "amber", "red"]


@dataclass
class Reading:
    t: datetime
    x: float
    y: float


def movement(r: Reading, base: Reading) -> float:
    m = hypot(r.x - base.x, r.y - base.y)
    return 0.0 if m < DEAD_BAND_MM else m


def rate_mm_per_week(readings, base, now, days=28):
    pts = [(r.t, movement(r, base)) for r in readings if r.t >= now - timedelta(days=days)]
    if len(pts) < 3:
        return None
    t0 = pts[0][0]
    xs = [(t - t0).total_seconds() / 604800 for t, _ in pts]  # weeks
    ys = [m for _, m in pts]
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    den = sum((x - mx) ** 2 for x in xs)
    if den == 0:
        return None
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den


def acceleration(readings, base, now):
    recent = rate_mm_per_week(readings, base, now, days=14)
    older_set = [r for r in readings if now - timedelta(days=42) <= r.t < now - timedelta(days=14)]
    older = rate_mm_per_week(older_set, base, now - timedelta(days=14), days=28) if older_set else None
    if recent is None or older is None or older <= 0:
        return None
    return recent / older


def rain_jump(readings, base, rain_by_day):
    """Largest movement change across any heavy-rain day."""
    best = 0.0
    heavy_days = [d for d, mm in rain_by_day.items() if mm >= HEAVY_RAIN_MM]
    for d in heavy_days:
        before = [r for r in readings if r.t.date() < d]
        after = [r for r in readings if r.t.date() > d]
        if before and after:
            best = max(best, movement(after[0], base) - movement(before[-1], base))
    return best


def evaluate(readings, base, now, rain_by_day=None, critical_observation=False):
    readings = sorted(readings, key=lambda r: r.t)
    latest = readings[-1] if readings else base
    m = movement(latest, base)
    r = rate_mm_per_week(readings, base, now)
    a = acceleration(readings, base, now)
    rj = rain_jump(readings, base, rain_by_day or {})

    level, rule = "stable", "Movement below 0.5 mm"
    T = THRESHOLDS
    if m >= T["watch"]["movement"] or (r or 0) >= T["watch"]["rate"]:
        level, rule = "watch", f"Movement {m:.1f} mm or rate {r or 0:.2f} mm/week"
    if m >= T["amber"]["movement"] or (r or 0) >= T["amber"]["rate"] or (level == "watch" and rj >= T["amber"]["rain_jump"]):
        level, rule = "amber", f"Movement {m:.1f} mm, rate {r or 0:.2f} mm/week, rain jump {rj:.1f} mm"
    if (m >= T["red"]["movement"] or (r or 0) >= T["red"]["rate"]
            or ((a or 0) >= T["red"]["accel"] and (r or 0) >= T["red"]["accel_min_rate"])):
        level, rule = "red", f"Movement {m:.1f} mm, rate {r or 0:.2f} mm/week, acceleration {a or 0:.1f}x"
    if critical_observation:
        level, rule = "red", "Critical observation confirmed"

    return {"level": level, "rule": rule, "movement": m, "rate": r, "acceleration": a, "rainJump": rj}


def debounced_level(previous_level, last_two_levels, critical_observation=False):
    """Escalate only if the last two evaluations agree, unless critical observation."""
    if critical_observation:
        return "red"
    if len(last_two_levels) < 2:
        return previous_level
    lo = min(last_two_levels, key=LEVELS.index)
    return lo if LEVELS.index(lo) > LEVELS.index(previous_level) else previous_level


def next_due_days(level: str) -> int:
    return {"stable": 30, "watch": 7, "amber": 3, "red": 1}.get(level, 7)

import json
import urllib.request


def daily_rain(lat: float, lon: float, past_days: int = 7) -> dict:
    """Fetch daily rainfall from Open-Meteo (no API key needed)."""
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={lat}&longitude={lon}&daily=precipitation_sum"
        f"&past_days={past_days}&forecast_days=1&timezone=Asia%2FKolkata"
    )
    with urllib.request.urlopen(url, timeout=10) as r:
        d = json.load(r)["daily"]
    return {day: (mm or 0.0) for day, mm in zip(d["time"], d["precipitation_sum"])}


def imd_category(mm: float) -> str:
    """IMD 24-hour rainfall intensity category."""
    if mm >= 204.5:
        return "extremely_heavy"
    if mm >= 115.6:
        return "very_heavy"
    if mm >= 64.5:
        return "heavy"
    return "normal"

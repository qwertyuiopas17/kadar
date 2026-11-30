"""Daily scheduled job: check rainfall, send reminders, trigger re-readings."""
import json
import os
from datetime import datetime, timedelta

import boto3

TABLE = os.environ.get("TABLE", "darar")
TOPIC_ARN = os.environ.get("TOPIC_ARN", "")

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(TABLE)
sns = boto3.client("sns")


def handler(event, context):
    """Daily rain check and reminder job."""
    from backend.store import scan_all_gauges, get_building, save_rain
    from backend.rain import daily_rain, imd_category

    now = datetime.utcnow()
    gauges = scan_all_gauges()

    buildings = {}
    for g in gauges:
        bid = g.get("buildingId")
        if bid not in buildings:
            buildings[bid] = {"building": get_building(bid), "gauges": []}
        buildings[bid]["gauges"].append(g)

    summary = {"buildings_checked": 0, "rain_fetched": 0, "heavy_rain_alerts": 0, "overdue_reminders": 0}

    for bid, bdata in buildings.items():
        building = bdata["building"]
        if not building:
            continue

        summary["buildings_checked"] += 1
        lat = float(building.get("lat", 0))
        lon = float(building.get("lon", 0))

        if lat == 0 and lon == 0:
            continue

        try:
            rain = daily_rain(lat, lon, past_days=3)
            summary["rain_fetched"] += 1

            for date_str, mm in rain.items():
                cat = imd_category(mm)
                save_rain(bid, date_str, mm, cat)

                if cat in ("heavy", "very_heavy", "extremely_heavy"):
                    summary["heavy_rain_alerts"] += 1
                    _notify(
                        f"Heavy Rain Alert - {building.get('name', bid)}",
                        f"Heavy rainfall ({mm:.0f} mm) recorded on {date_str} near {building.get('name', bid)}.\n"
                        f"Category: {cat.replace('_', ' ').title()}\n\n"
                        f"Please take new gauge readings as soon as possible.\n"
                        f"Building: {building.get('address', '')}"
                    )
        except Exception as e:
            print(f"Rain fetch failed for {bid}: {e}")

        for gauge in bdata["gauges"]:
            next_due = gauge.get("nextDueAt", "")
            if next_due:
                try:
                    due_dt = datetime.fromisoformat(next_due.replace("Z", ""))
                    if due_dt < now:
                        days_overdue = (now - due_dt).days
                        summary["overdue_reminders"] += 1
                        if days_overdue >= 1:
                            _notify(
                                f"Overdue Reading - {building.get('name', bid)}",
                                f"Gauge {gauge.get('gaugeId', '?')} at {gauge.get('location', 'unknown')} "
                                f"is {days_overdue} day(s) overdue for a reading.\n"
                                f"Current level: {gauge.get('level', 'unknown').upper()}\n"
                                f"Building: {building.get('name', bid)}, {building.get('address', '')}"
                            )
                except (ValueError, TypeError):
                    pass

    print(f"Rain check complete: {json.dumps(summary)}")
    return summary


def _notify(subject, message):
    if not TOPIC_ARN:
        print(f"No TOPIC_ARN set. Would send: {subject}")
        return
    try:
        sns.publish(TopicArn=TOPIC_ARN, Subject=subject[:100], Message=message)
    except Exception as e:
        print(f"SNS publish failed: {e}")

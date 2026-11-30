import os
import uuid
import hashlib
from datetime import datetime, timedelta
from decimal import Decimal

import boto3
from boto3.dynamodb.conditions import Key

TABLE_NAME = os.environ.get("TABLE", "darar")
dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(TABLE_NAME)


def _now_iso():
    return datetime.utcnow().isoformat(timespec="seconds") + "Z"


def _decimal(val):
    if isinstance(val, float):
        return Decimal(str(val))
    if isinstance(val, dict):
        return {k: _decimal(v) for k, v in val.items()}
    if isinstance(val, list):
        return [_decimal(v) for v in val]
    return val


def _undecimal(item):
    if item is None:
        return None
    if isinstance(item, Decimal):
        f = float(item)
        return int(f) if f == int(f) else f
    if isinstance(item, dict):
        return {k: _undecimal(v) for k, v in item.items()}
    if isinstance(item, list):
        return [_undecimal(v) for v in item]
    return item


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


# ---- Buildings ----

def create_building(data: dict) -> dict:
    building_id = str(uuid.uuid4())[:8]
    admin_token = str(uuid.uuid4())
    now = _now_iso()
    item = {
        "pk": f"BLDG#{building_id}",
        "sk": "META",
        "buildingId": building_id,
        "name": data["name"],
        "address": data.get("address", ""),
        "lat": _decimal(data.get("lat", 0)),
        "lon": _decimal(data.get("lon", 0)),
        "ward": data.get("ward", ""),
        "yearBuilt": data.get("yearBuilt", 0),
        "floors": data.get("floors", 0),
        "secretaryEmail": data.get("secretaryEmail", ""),
        "lang": data.get("lang", "en"),
        "createdAt": now,
        "adminTokenHash": _hash_token(admin_token),
    }
    table.put_item(Item=item)
    result = _undecimal(item)
    result.pop("adminTokenHash", None)
    result["adminToken"] = admin_token
    return result


def get_building(building_id: str) -> dict:
    resp = table.get_item(Key={"pk": f"BLDG#{building_id}", "sk": "META"})
    item = resp.get("Item")
    if not item:
        return None
    result = _undecimal(item)
    result.pop("adminTokenHash", None)
    return result


def get_building_full(building_id: str) -> dict:
    resp = table.query(KeyConditionExpression=Key("pk").eq(f"BLDG#{building_id}"))
    items = [_undecimal(i) for i in resp.get("Items", [])]
    building = None
    gauges = []
    rain = []
    alerts = []
    for item in items:
        sk = item.get("sk", "")
        if sk == "META":
            building = item
            building.pop("adminTokenHash", None)
        elif sk.startswith("GAUGE#"):
            gauges.append(item)
        elif sk.startswith("RAIN#"):
            rain.append(item)
        elif sk.startswith("ALERT#"):
            alerts.append(item)
    if not building:
        return None
    cutoff = (datetime.utcnow() - timedelta(days=30)).strftime("%Y-%m-%d")
    rain = [r for r in rain if r.get("sk", "").replace("RAIN#", "") >= cutoff]
    rain.sort(key=lambda r: r.get("sk", ""))
    alerts.sort(key=lambda a: a.get("sk", ""), reverse=True)
    return {"building": building, "gauges": gauges, "rain": rain, "alerts": alerts[:20]}


# ---- Gauges ----

def create_gauge(building_id: str, data: dict) -> dict:
    gauge_id = "DRR-" + str(uuid.uuid4())[:4].upper()
    now = _now_iso()
    gauge_item = {
        "pk": f"BLDG#{building_id}",
        "sk": f"GAUGE#{gauge_id}",
        "gaugeId": gauge_id,
        "buildingId": building_id,
        "location": data.get("location", ""),
        "element": data.get("element", "wall"),
        "installedAt": now,
        "baselineX": _decimal(0.0),
        "baselineY": _decimal(0.0),
        "baselinePhotoKey": data.get("baselinePhotoKey", ""),
        "status": "active",
        "level": "stable",
        "lastReadingAt": now,
        "nextDueAt": (datetime.utcnow() + timedelta(days=30)).isoformat(timespec="seconds") + "Z",
    }
    lookup_item = {
        "pk": f"GAUGE#{gauge_id}",
        "sk": "META",
        "buildingId": building_id,
        "gaugeId": gauge_id,
    }
    with table.batch_writer() as batch:
        batch.put_item(Item=gauge_item)
        batch.put_item(Item=lookup_item)
    return _undecimal(gauge_item)


def get_gauge(gauge_id: str) -> dict:
    lookup = table.get_item(Key={"pk": f"GAUGE#{gauge_id}", "sk": "META"})
    lookup_item = lookup.get("Item")
    if not lookup_item:
        return None
    building_id = lookup_item["buildingId"]
    resp = table.get_item(Key={"pk": f"BLDG#{building_id}", "sk": f"GAUGE#{gauge_id}"})
    item = resp.get("Item")
    return _undecimal(item) if item else None


def get_gauge_with_readings(gauge_id: str) -> dict:
    gauge = get_gauge(gauge_id)
    if not gauge:
        return None
    resp = table.query(
        KeyConditionExpression=Key("pk").eq(f"GAUGE#{gauge_id}") & Key("sk").begins_with("READ#")
    )
    readings = sorted([_undecimal(i) for i in resp.get("Items", [])], key=lambda r: r.get("sk", ""))
    obs_resp = table.query(
        KeyConditionExpression=Key("pk").eq(f"GAUGE#{gauge_id}") & Key("sk").begins_with("OBS#")
    )
    observations = sorted([_undecimal(i) for i in obs_resp.get("Items", [])], key=lambda o: o.get("sk", ""))
    return {"gauge": gauge, "readings": readings, "observations": observations}


# ---- Readings ----

def save_reading(gauge_id: str, data: dict) -> dict:
    now = _now_iso()
    item = {
        "pk": f"GAUGE#{gauge_id}",
        "sk": f"READ#{now}",
        "gaugeId": gauge_id,
        "x": _decimal(data["x"]),
        "y": _decimal(data["y"]),
        "machineX": _decimal(data.get("machineX", data["x"])),
        "machineY": _decimal(data.get("machineY", data["y"])),
        "source": data.get("source", "bedrock"),
        "confidence": data.get("confidence", "high"),
        "photoKey": data.get("photoKey", ""),
        "confirmedBy": data.get("confirmedBy", "anonymous"),
        "flags": data.get("flags", []),
        "timestamp": now,
    }
    table.put_item(Item=item)
    return _undecimal(item)


def save_observation(gauge_id: str, data: dict) -> dict:
    now = _now_iso()
    item = {
        "pk": f"GAUGE#{gauge_id}",
        "sk": f"OBS#{now}",
        "gaugeId": gauge_id,
        "type": data["type"],
        "confirmedBy": data.get("confirmedBy", []),
        "photoKey": data.get("photoKey", ""),
        "timestamp": now,
    }
    table.put_item(Item=item)
    return _undecimal(item)


def update_gauge_level(gauge_id, building_id, level, rule, next_due):
    table.update_item(
        Key={"pk": f"BLDG#{building_id}", "sk": f"GAUGE#{gauge_id}"},
        UpdateExpression="SET #level = :l, #rule = :r, lastReadingAt = :now, nextDueAt = :nd",
        ExpressionAttributeNames={"#level": "level", "#rule": "currentRule"},
        ExpressionAttributeValues={
            ":l": level,
            ":r": rule,
            ":now": _now_iso(),
            ":nd": next_due,
        },
    )


# ---- Rain ----

def save_rain(building_id, date_str, mm, category):
    table.put_item(Item={
        "pk": f"BLDG#{building_id}",
        "sk": f"RAIN#{date_str}",
        "mm": _decimal(mm),
        "category": category,
    })


# ---- Alerts ----

def save_alert(building_id, alert_data):
    now = _now_iso()
    item = {
        "pk": f"BLDG#{building_id}",
        "sk": f"ALERT#{now}",
        "buildingId": building_id,
        "gaugeId": alert_data["gaugeId"],
        "fromLevel": alert_data.get("fromLevel", "stable"),
        "toLevel": alert_data["toLevel"],
        "rule": alert_data["rule"],
        "notifiedAt": now,
        "reportKey": alert_data.get("reportKey", ""),
    }
    table.put_item(Item=item)
    return _undecimal(item)


# ---- Admin ----

def verify_admin_token(building_id, token):
    resp = table.get_item(Key={"pk": f"BLDG#{building_id}", "sk": "META"})
    item = resp.get("Item")
    if not item:
        return False
    return item.get("adminTokenHash") == _hash_token(token)


def scan_all_gauges():
    results = []
    resp = table.scan(
        FilterExpression="begins_with(sk, :prefix) AND #status = :active",
        ExpressionAttributeNames={"#status": "status"},
        ExpressionAttributeValues={":prefix": "GAUGE#", ":active": "active"},
    )
    results.extend([_undecimal(i) for i in resp.get("Items", [])])
    while "LastEvaluatedKey" in resp:
        resp = table.scan(
            FilterExpression="begins_with(sk, :prefix) AND #status = :active",
            ExpressionAttributeNames={"#status": "status"},
            ExpressionAttributeValues={":prefix": "GAUGE#", ":active": "active"},
            ExclusiveStartKey=resp["LastEvaluatedKey"],
        )
        results.extend([_undecimal(i) for i in resp.get("Items", [])])
    return results


# ---- Demo seed ----

def seed_demo_data():
    """Create a synthetic demo building with 6 weeks of readings showing progression."""
    building = create_building({
        "name": "Sunrise Co-op Housing Society (Demo)",
        "address": "42 Laxmi Nagar, Dadar West, Mumbai 400028",
        "lat": 19.0178,
        "lon": 72.8478,
        "ward": "G-North",
        "yearBuilt": 1972,
        "floors": 4,
        "secretaryEmail": "demo@darar.example",
        "lang": "en",
    })
    building_id = building["buildingId"]

    gauge = create_gauge(building_id, {
        "location": "Wing B, 2nd floor stairwell, column-beam joint",
        "element": "beam-column",
    })
    gauge_id = gauge["gaugeId"]

    now = datetime.utcnow()
    readings_data = [
        (42, 0.0, 0.0),
        (35, 0.0, 0.0),
        (28, 0.5, 0.0),
        (21, 0.5, 0.0),
        (14, 1.0, 0.5),
        (7,  1.5, 0.5),
        (0,  2.0, 1.0),
    ]
    for days_ago, x, y in readings_data:
        ts = (now - timedelta(days=days_ago)).isoformat(timespec="seconds") + "Z"
        item = {
            "pk": f"GAUGE#{gauge_id}",
            "sk": f"READ#{ts}",
            "gaugeId": gauge_id,
            "x": _decimal(x),
            "y": _decimal(y),
            "machineX": _decimal(x),
            "machineY": _decimal(y),
            "source": "bedrock",
            "confidence": "high",
            "photoKey": f"demo/gauge_{days_ago}d.jpg",
            "confirmedBy": "demo-device",
            "flags": [],
            "timestamp": ts,
        }
        table.put_item(Item=item)

    rain_days = {
        (now - timedelta(days=20)).strftime("%Y-%m-%d"): 12.0,
        (now - timedelta(days=18)).strftime("%Y-%m-%d"): 5.0,
        (now - timedelta(days=15)).strftime("%Y-%m-%d"): 92.0,
        (now - timedelta(days=14)).strftime("%Y-%m-%d"): 45.0,
        (now - timedelta(days=10)).strftime("%Y-%m-%d"): 8.0,
        (now - timedelta(days=5)).strftime("%Y-%m-%d"): 3.0,
        (now - timedelta(days=2)).strftime("%Y-%m-%d"): 15.0,
    }
    from backend.rain import imd_category
    for date_str, mm in rain_days.items():
        save_rain(building_id, date_str, mm, imd_category(mm))

    next_due = (now + timedelta(days=1)).isoformat(timespec="seconds") + "Z"
    update_gauge_level(gauge_id, building_id, "red",
                       "Movement 2.2 mm, rate 0.52 mm/week, acceleration 2.1x", next_due)

    save_alert(building_id, {
        "gaugeId": gauge_id,
        "fromLevel": "amber",
        "toLevel": "red",
        "rule": "Movement 2.2 mm, rate 0.52 mm/week, acceleration 2.1x",
    })

    return {
        "buildingId": building_id,
        "gaugeId": gauge_id,
        "adminToken": building["adminToken"],
        "message": "Demo building seeded with 6 weeks of synthetic data. This is SYNTHETIC DEMO DATA.",
    }

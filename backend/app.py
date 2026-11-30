import json
import os
import uuid
import traceback
from datetime import datetime, timedelta


def handler(event, context):
    """Main Lambda handler - routes HTTP API requests."""
    path = event.get("rawPath", event.get("path", "/"))
    method = event.get("requestContext", {}).get("http", {}).get("method", "GET")
    headers = event.get("headers", {})
    body = {}
    if event.get("body"):
        try:
            body = json.loads(event["body"])
        except (json.JSONDecodeError, TypeError):
            body = {}

    # Remove stage prefix if present
    if path.startswith("/prod") or path.startswith("/stage"):
        path = "/" + "/".join(path.split("/")[2:])

    try:
        parts = [p for p in path.strip("/").split("/") if p]

        # GET /health
        if path == "/health" and method == "GET":
            return _ok({"status": "healthy", "service": "darar", "region": os.environ.get("AWS_REGION", "ap-south-1")})

        # GET /demo/seed
        if path == "/demo/seed" and method == "GET":
            from backend.store import seed_demo_data
            result = seed_demo_data()
            return _ok(result)

        # POST /buildings
        if path == "/buildings" and method == "POST":
            from backend.store import create_building
            result = create_building(body)
            return _ok(result, 201)

        # GET /buildings/{id}
        if len(parts) == 2 and parts[0] == "buildings" and method == "GET":
            building_id = parts[1]
            from backend.store import get_building_full
            result = get_building_full(building_id)
            if not result:
                return _err(404, "Building not found")
            return _ok(result)

        # POST /buildings/{id}/gauges
        if len(parts) == 3 and parts[0] == "buildings" and parts[2] == "gauges" and method == "POST":
            building_id = parts[1]
            admin_token = headers.get("x-admin-token", "")
            from backend.store import verify_admin_token, create_gauge
            if not verify_admin_token(building_id, admin_token):
                return _err(403, "Invalid admin token")
            result = create_gauge(building_id, body)
            return _ok(result, 201)

        # GET /gauges/{id}
        if len(parts) == 2 and parts[0] == "gauges" and method == "GET":
            gauge_id = parts[1]
            return _get_gauge_detail(gauge_id)

        # POST /uploads
        if path == "/uploads" and method == "POST":
            return _create_upload(body)

        # POST /gauges/{id}/read
        if len(parts) == 3 and parts[0] == "gauges" and parts[2] == "read" and method == "POST":
            gauge_id = parts[1]
            return _read_gauge(gauge_id, body)

        # POST /gauges/{id}/readings
        if len(parts) == 3 and parts[0] == "gauges" and parts[2] == "readings" and method == "POST":
            gauge_id = parts[1]
            return _save_reading(gauge_id, body)

        # POST /gauges/{id}/baseline
        if len(parts) == 3 and parts[0] == "gauges" and parts[2] == "baseline" and method == "POST":
            gauge_id = parts[1]
            return _set_baseline(gauge_id, body)

        # POST /gauges/{id}/observations
        if len(parts) == 3 and parts[0] == "gauges" and parts[2] == "observations" and method == "POST":
            gauge_id = parts[1]
            return _save_observation(gauge_id, body)

        # POST /buildings/{id}/report
        if len(parts) == 3 and parts[0] == "buildings" and parts[2] == "report" and method == "POST":
            building_id = parts[1]
            return _generate_report(building_id, body)

        return _err(404, f"Route not found: {method} {path}")

    except Exception as e:
        traceback.print_exc()
        return _err(500, str(e))


def _parse_readings_for_risk(gauge, readings_raw):
    """Convert raw DynamoDB readings to risk.Reading objects."""
    from backend.risk import Reading

    base = Reading(
        t=datetime.fromisoformat(gauge.get("installedAt", datetime.utcnow().isoformat()).replace("Z", "")),
        x=float(gauge.get("baselineX", 0)),
        y=float(gauge.get("baselineY", 0)),
    )
    readings = []
    for r in readings_raw:
        try:
            ts = r.get("timestamp", r["sk"].replace("READ#", ""))
            readings.append(Reading(
                t=datetime.fromisoformat(ts.replace("Z", "")),
                x=float(r.get("x", 0)),
                y=float(r.get("y", 0)),
            ))
        except (ValueError, KeyError):
            continue
    return base, readings


def _get_rain_by_day(building_id):
    """Load rain data for a building, keyed by date."""
    from datetime import date as date_type
    from backend.store import get_building_full

    rain_by_day = {}
    bdata = get_building_full(building_id)
    if bdata:
        for rain_item in bdata.get("rain", []):
            date_str = rain_item.get("sk", "").replace("RAIN#", "")
            mm = float(rain_item.get("mm", 0))
            if date_str:
                try:
                    rain_by_day[date_type.fromisoformat(date_str)] = mm
                except ValueError:
                    pass
    return rain_by_day


def _get_gauge_detail(gauge_id):
    from backend.store import get_gauge_with_readings
    from backend.risk import evaluate

    data = get_gauge_with_readings(gauge_id)
    if not data:
        return _err(404, "Gauge not found")

    gauge = data["gauge"]
    readings_raw = data["readings"]
    observations = data["observations"]

    base, readings = _parse_readings_for_risk(gauge, readings_raw)
    rain_by_day = _get_rain_by_day(gauge.get("buildingId", ""))

    has_critical = any(
        o.get("type") in ["sagging", "exposed_steel", "diagonal_crack", "jamming_with_cracks", "spalling"]
        for o in observations
    )

    now = datetime.utcnow()
    metrics = evaluate(readings, base, now, rain_by_day, has_critical) if readings else {
        "level": "stable", "rule": "No readings yet", "movement": 0, "rate": None, "acceleration": None, "rainJump": 0
    }

    return _ok({
        "gauge": gauge,
        "readings": readings_raw,
        "observations": observations,
        "metrics": metrics,
    })


def _create_upload(body):
    import boto3
    s3 = boto3.client("s3")
    gauge_id = body.get("gaugeId", "unknown")
    content_type = body.get("contentType", "image/jpeg")
    key = f"gauges/{gauge_id}/{uuid.uuid4()}.jpg"
    url = s3.generate_presigned_url(
        "put_object",
        Params={"Bucket": os.environ["BUCKET"], "Key": key, "ContentType": content_type},
        ExpiresIn=300,
    )
    return _ok({"key": key, "url": url})


def _read_gauge(gauge_id, body):
    from backend.reader_bedrock import read_gauge
    photo_key = body.get("photoKey")
    if not photo_key:
        return _err(400, "photoKey is required")
    result = read_gauge(photo_key)
    result["readingDraftId"] = str(uuid.uuid4())[:8]
    return _ok(result)


def _save_reading(gauge_id, body):
    from backend.store import get_gauge, get_gauge_with_readings, save_reading, update_gauge_level, save_alert
    from backend.risk import evaluate, next_due_days, LEVELS

    gauge = get_gauge(gauge_id)
    if not gauge:
        return _err(404, "Gauge not found")

    x = body.get("x")
    y = body.get("y")
    if x is None or y is None:
        return _err(400, "x and y are required")

    reading = save_reading(gauge_id, {
        "x": float(x),
        "y": float(y),
        "machineX": float(body.get("machineX", x)),
        "machineY": float(body.get("machineY", y)),
        "source": body.get("source", "bedrock"),
        "confidence": body.get("confidence", "high"),
        "photoKey": body.get("photoKey", ""),
        "confirmedBy": body.get("deviceId", "anonymous"),
        "flags": body.get("flags", []),
    })

    # Re-evaluate risk
    data = get_gauge_with_readings(gauge_id)
    base, readings = _parse_readings_for_risk(gauge, data["readings"])
    building_id = gauge.get("buildingId")
    rain_by_day = _get_rain_by_day(building_id) if building_id else {}

    now = datetime.utcnow()
    metrics = evaluate(readings, base, now, rain_by_day) if readings else {
        "level": "stable", "rule": "No readings yet", "movement": 0, "rate": None, "acceleration": None, "rainJump": 0
    }

    new_level = metrics["level"]
    old_level = gauge.get("level", "stable")
    due = (now + timedelta(days=next_due_days(new_level))).isoformat(timespec="seconds") + "Z"
    update_gauge_level(gauge_id, building_id, new_level, metrics["rule"], due)

    alert = None
    if LEVELS.index(new_level) > LEVELS.index(old_level):
        alert = save_alert(building_id, {
            "gaugeId": gauge_id,
            "fromLevel": old_level,
            "toLevel": new_level,
            "rule": metrics["rule"],
        })
        _send_alert_notification(building_id, gauge_id, old_level, new_level, metrics["rule"])

    return _ok({
        "reading": reading,
        "metrics": metrics,
        "alert": alert,
        "nextDue": due,
    })


def _set_baseline(gauge_id, body):
    from decimal import Decimal
    import boto3
    dynamodb = boto3.resource("dynamodb")
    tbl = dynamodb.Table(os.environ["TABLE"])
    from backend.store import get_gauge

    gauge = get_gauge(gauge_id)
    if not gauge:
        return _err(404, "Gauge not found")

    building_id = gauge["buildingId"]
    x = float(body.get("x", 0))
    y = float(body.get("y", 0))
    photo_key = body.get("photoKey", "")

    tbl.update_item(
        Key={"pk": f"BLDG#{building_id}", "sk": f"GAUGE#{gauge_id}"},
        UpdateExpression="SET baselineX = :x, baselineY = :y, baselinePhotoKey = :pk",
        ExpressionAttributeValues={":x": Decimal(str(x)), ":y": Decimal(str(y)), ":pk": photo_key},
    )

    gauge["baselineX"] = x
    gauge["baselineY"] = y
    gauge["baselinePhotoKey"] = photo_key
    return _ok(gauge)


def _save_observation(gauge_id, body):
    from backend.store import save_observation
    obs_type = body.get("type")
    if not obs_type:
        return _err(400, "type is required")
    result = save_observation(gauge_id, body)
    return _ok(result, 201)


def _generate_report(building_id, body):
    from backend.store import get_building_full, get_gauge_with_readings
    from backend.report import generate_report
    from backend.risk import evaluate

    bdata = get_building_full(building_id)
    if not bdata:
        return _err(404, "Building not found")

    building = bdata["building"]
    lang = body.get("lang", building.get("lang", "en"))
    audience = body.get("audience", "committee")

    gauges = bdata.get("gauges", [])
    if not gauges:
        return _err(400, "No gauges installed")

    level_order = {"stable": 0, "watch": 1, "amber": 2, "red": 3}
    worst_gauge = max(gauges, key=lambda g: level_order.get(g.get("level", "stable"), 0))
    gauge_id = worst_gauge.get("gaugeId")

    gdata = get_gauge_with_readings(gauge_id)
    if not gdata:
        return _err(500, "Could not load gauge data")

    gauge = gdata["gauge"]
    readings_raw = gdata["readings"]
    base, readings = _parse_readings_for_risk(gauge, readings_raw)

    now = datetime.utcnow()
    metrics = evaluate(readings, base, now) if readings else {
        "level": "stable", "rule": "", "movement": 0, "rate": None, "acceleration": None, "rainJump": 0
    }

    heavy_rain_items = [r for r in bdata.get("rain", []) if r.get("category") in ("heavy", "very_heavy", "extremely_heavy")]

    facts = {
        "buildingId": building_id,
        "buildingName": building.get("name", ""),
        "address": building.get("address", ""),
        "buildingAge": datetime.utcnow().year - int(building.get("yearBuilt", datetime.utcnow().year)),
        "floors": building.get("floors", 0),
        "gaugeId": gauge_id,
        "gaugeLocation": gauge.get("location", ""),
        "level": metrics["level"],
        "rule": metrics["rule"],
        "movement": metrics["movement"],
        "rate": metrics["rate"],
        "baselineDate": gauge.get("installedAt", ""),
        "latestDate": readings_raw[-1].get("timestamp", "") if readings_raw else "",
        "heavyRainDays": ", ".join(r.get("sk", "").replace("RAIN#", "") for r in heavy_rain_items) if heavy_rain_items else "",
        "heavyRainMm": max((float(r.get("mm", 0)) for r in heavy_rain_items), default=0) if heavy_rain_items else 0,
    }

    result = generate_report(facts, lang, audience)
    return _ok(result)


def _send_alert_notification(building_id, gauge_id, from_level, to_level, rule):
    """Send SNS notification on level escalation."""
    try:
        import boto3
        sns = boto3.client("sns")
        topic_arn = os.environ.get("TOPIC_ARN")
        if not topic_arn:
            return

        from backend.store import get_building
        building = get_building(building_id)
        building_name = building.get("name", building_id) if building else building_id

        subject = f"Darar Alert: {to_level.upper()} - {building_name}"
        message = (
            f"Crack movement alert for {building_name}\n\n"
            f"Gauge: {gauge_id}\n"
            f"Level changed: {from_level.upper()} -> {to_level.upper()}\n"
            f"Rule: {rule}\n\n"
            f"View details: Check the Darar dashboard for this building.\n\n"
            f"This is a monitoring alert, not a structural assessment. "
            f"Consult a qualified structural engineer."
        )

        sns.publish(TopicArn=topic_arn, Subject=subject[:100], Message=message)
    except Exception:
        pass


def _ok(data, status=200):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
        "body": json.dumps(data, default=str),
    }


def _err(status, message):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
        "body": json.dumps({"error": message}),
    }

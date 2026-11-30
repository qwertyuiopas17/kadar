import json
import os
import re

import boto3

s3 = boto3.client("s3")
brt = boto3.client("bedrock-runtime")
MODEL_ID = os.environ.get("MODEL_ID", "apac.amazon.nova-lite-v1:0")
BUCKET = os.environ["BUCKET"]

PROMPT = open(os.path.join(os.path.dirname(__file__), "prompt_read.txt")).read()
ALLOWED_ISSUES = {"glare", "blur", "partial", "angle", "dark", "plates_damaged", "not_a_gauge"}


def _round_half(v):
    return round(float(v) * 2) / 2


def _extract_json(text: str) -> dict:
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        raise ValueError("no JSON in model output")
    return json.loads(match.group(0))


def read_gauge(photo_key: str) -> dict:
    img = s3.get_object(Bucket=BUCKET, Key=photo_key)["Body"].read()
    fmt = "jpeg"
    if photo_key.lower().endswith(".png"):
        fmt = "png"
    resp = brt.converse(
        modelId=MODEL_ID,
        messages=[{
            "role": "user",
            "content": [
                {"image": {"format": fmt, "source": {"bytes": img}}},
                {"text": PROMPT},
            ],
        }],
        inferenceConfig={"maxTokens": 300, "temperature": 0},
    )
    raw = resp["output"]["message"]["content"][0]["text"]
    data = _extract_json(raw)

    visible = bool(data.get("gauge_visible"))
    x, y = data.get("x_mm"), data.get("y_mm")
    issues = [i for i in data.get("image_issues", []) if i in ALLOWED_ISSUES]
    confidence = data.get("confidence") if data.get("confidence") in {"high", "medium", "low"} else "low"

    if not visible or x is None or y is None:
        return {"ok": False, "issues": issues or ["partial"], "confidence": "low"}

    x, y = _round_half(x), _round_half(y)
    if not (-20 <= x <= 20 and -10 <= y <= 10):
        return {"ok": False, "issues": ["out_of_range"], "confidence": "low"}

    return {
        "ok": confidence != "low",
        "x": x, "y": y,
        "confidence": confidence,
        "issues": issues,
        "gaugeIdText": data.get("gauge_id_text"),
        "modelLatencyMs": resp.get("metrics", {}).get("latencyMs"),
    }

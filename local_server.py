"""Local development server that mocks AWS services with in-memory storage."""
import json
import os
import sys
import uuid
import hashlib
import traceback
from datetime import datetime, timedelta
from decimal import Decimal
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse

# ---------------------------------------------------------------------------
# In-memory store (replaces DynamoDB)
# ---------------------------------------------------------------------------
DB = {}  # {(pk, sk): item}


class FakeTable:
    def put_item(self, Item):
        pk, sk = Item["pk"], Item["sk"]
        # Convert Decimals to float for JSON serialization
        DB[(pk, sk)] = Item

    def get_item(self, Key):
        item = DB.get((Key["pk"], Key["sk"]))
        return {"Item": item} if item else {}

    def query(self, KeyConditionExpression=None, **kwargs):
        # Simple prefix matching
        pk_val = KeyConditionExpression._values[0] if hasattr(KeyConditionExpression, '_values') else None
        items = []
        for (pk, sk), item in DB.items():
            if pk == pk_val:
                # Check sk condition if present
                if getattr(KeyConditionExpression, '_sk_prefix', None) is not None:
                    if not sk.startswith(KeyConditionExpression._sk_prefix):
                        continue
                items.append(item)
        return {"Items": items}

    def update_item(self, Key, UpdateExpression, ExpressionAttributeValues=None,
                    ExpressionAttributeNames=None, **kwargs):
        item = DB.get((Key["pk"], Key["sk"]))
        if not item:
            return
        names = ExpressionAttributeNames or {}
        vals = ExpressionAttributeValues or {}
        # Parse "SET a = :v, b = :w, ..." assignments
        expr = UpdateExpression
        if expr.upper().startswith("SET "):
            expr = expr[4:]
        for assignment in expr.split(","):
            assignment = assignment.strip()
            if "=" not in assignment:
                continue
            lhs, rhs = assignment.split("=", 1)
            lhs = lhs.strip()
            rhs = rhs.strip()
            # Resolve attribute name aliases (#x -> real name)
            attr_name = names.get(lhs, lhs)
            # Resolve value placeholder
            val = vals.get(rhs, rhs)
            item[attr_name] = val
        DB[(Key["pk"], Key["sk"])] = item

    def scan(self, FilterExpression=None, ExpressionAttributeValues=None,
             ExpressionAttributeNames=None, **kwargs):
        items = []
        for (pk, sk), item in DB.items():
            if ExpressionAttributeValues:
                prefix = ExpressionAttributeValues.get(":prefix", "")
                active = ExpressionAttributeValues.get(":active", "")
                if prefix and sk.startswith(prefix) and item.get("status") == active:
                    items.append(item)
            else:
                items.append(item)
        return {"Items": items}

    def batch_writer(self):
        return FakeBatchWriter()


class FakeBatchWriter:
    def __enter__(self):
        return self
    def __exit__(self, *args):
        pass
    def put_item(self, Item):
        pk, sk = Item["pk"], Item["sk"]
        DB[(pk, sk)] = Item


# Fake Key condition builder
class FakeKey:
    def __init__(self, name):
        self.name = name

    def eq(self, value):
        cond = FakeCondition(value)
        return cond

    def begins_with(self, prefix):
        cond = FakeCondition(None)
        cond._sk_prefix = prefix
        return cond


class FakeCondition:
    def __init__(self, value):
        self._values = [value]
        self._sk_prefix = None

    def __and__(self, other):
        combined = FakeCondition(self._values[0])
        if hasattr(other, '_sk_prefix'):
            combined._sk_prefix = other._sk_prefix
        return combined


# ---------------------------------------------------------------------------
# Monkey-patch boto3 and backend modules
# ---------------------------------------------------------------------------
import types

# Create a fake boto3 module
fake_table = FakeTable()


class FakeDynamoDBResource:
    def Table(self, name):
        return fake_table


class FakeS3Client:
    def generate_presigned_url(self, method, Params=None, ExpiresIn=300):
        key = Params.get("Key", "test.jpg") if Params else "test.jpg"
        return f"http://localhost:8000/fake-s3/{key}"

    def get_object(self, Bucket=None, Key=None):
        class FakeBody:
            def read(self):
                return b'\xff\xd8\xff\xe0' + b'\x00' * 100  # Fake JPEG
        return {"Body": FakeBody()}

    def put_object(self, **kwargs):
        return {}


class FakeSNSClient:
    def publish(self, TopicArn=None, Subject=None, Message=None):
        print(f"[SNS] {Subject}: {Message[:100]}...")
        return {}


class FakeBedrockClient:
    def converse(self, modelId=None, messages=None, inferenceConfig=None):
        # Return a mock gauge reading
        return {
            "output": {
                "message": {
                    "content": [{
                        "text": json.dumps({
                            "gauge_visible": True,
                            "x_mm": 1.5,
                            "y_mm": 0.5,
                            "confidence": "high",
                            "image_issues": [],
                            "gauge_id_text": "DRR-DEMO"
                        })
                    }]
                }
            },
            "metrics": {"latencyMs": 150}
        }


class FakeTranslateClient:
    def translate_text(self, Text=None, SourceLanguageCode=None, TargetLanguageCode=None):
        return {"TranslatedText": f"[{TargetLanguageCode}] {Text}"}


class FakePollyClient:
    def synthesize_speech(self, Text=None, OutputFormat=None, **kwargs):
        class FakeStream:
            def read(self):
                return b'\x00' * 100  # Fake MP3
        return {"AudioStream": FakeStream()}


class FakeBoto3:
    @staticmethod
    def client(service, **kwargs):
        if service == "s3":
            return FakeS3Client()
        if service == "sns":
            return FakeSNSClient()
        if service == "bedrock-runtime":
            return FakeBedrockClient()
        if service == "translate":
            return FakeTranslateClient()
        if service == "polly":
            return FakePollyClient()
        return None

    @staticmethod
    def resource(service, **kwargs):
        if service == "dynamodb":
            return FakeDynamoDBResource()
        return None


# Patch sys.modules before importing backend
sys.modules['boto3'] = FakeBoto3()
# Need to fake boto3.dynamodb.conditions.Key
fake_conditions = types.ModuleType('boto3.dynamodb.conditions')
fake_conditions.Key = FakeKey
fake_dynamodb = types.ModuleType('boto3.dynamodb')
fake_dynamodb.conditions = fake_conditions
fake_dynamodb_types = types.ModuleType('boto3.dynamodb.types')
class FakeTypeDeserializer:
    def deserialize(self, val):
        return float(val.get("N", 0))
fake_dynamodb_types.TypeDeserializer = FakeTypeDeserializer
fake_dynamodb.types = fake_dynamodb_types
sys.modules['boto3.dynamodb'] = fake_dynamodb
sys.modules['boto3.dynamodb.conditions'] = fake_conditions
sys.modules['boto3.dynamodb.types'] = fake_dynamodb_types

# Set environment variables
os.environ.setdefault("TABLE", "darar-local")
os.environ.setdefault("BUCKET", "darar-photos-local")
os.environ.setdefault("MODEL_ID", "local-mock")
os.environ.setdefault("TOPIC_ARN", "local-mock-topic")

# Now import the app handler
sys.path.insert(0, os.path.dirname(__file__))
from backend.app import handler


# ---------------------------------------------------------------------------
# HTTP Server
# ---------------------------------------------------------------------------
class LocalHandler(BaseHTTPRequestHandler):
    def _handle(self, method):
        parsed = urlparse(self.path)
        path = parsed.path

        # Read body for POST
        body = None
        content_length = int(self.headers.get('Content-Length', 0))
        if content_length > 0:
            body = self.rfile.read(content_length).decode('utf-8')

        # Build a Lambda-like event
        event = {
            "rawPath": path,
            "requestContext": {"http": {"method": method}},
            "headers": dict(self.headers),
            "body": body,
        }

        try:
            result = handler(event, None)
            status = result.get("statusCode", 200)
            response_body = result.get("body", "{}")

            self.send_response(status)
            # CORS headers
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "content-type, x-admin-token")
            self.end_headers()
            self.wfile.write(response_body.encode('utf-8'))
        except Exception as e:
            traceback.print_exc()
            self.send_response(500)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(json.dumps({"error": str(e)}).encode('utf-8'))

    def do_GET(self):
        self._handle("GET")

    def do_POST(self):
        self._handle("POST")

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "content-type, x-admin-token")
        self.end_headers()

    def log_message(self, format, *args):
        method_path = args[0] if args else ""
        status = args[1] if len(args) > 1 else ""
        print(f"  {method_path} -> {status}")


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    server = HTTPServer(("0.0.0.0", port), LocalHandler)
    print(f"""
╔══════════════════════════════════════════════════════╗
║  Darar Local Dev Server                              ║
║  http://localhost:{port}                               ║
║                                                      ║
║  AWS services are mocked (in-memory storage).        ║
║  Data resets on restart.                             ║
║                                                      ║
║  Try: http://localhost:{port}/demo/seed                 ║
║       http://localhost:{port}/health                    ║
╚══════════════════════════════════════════════════════╝
""")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
        server.server_close()

import json
import base64
import csv
import io
import os
from typing import List, Dict

import boto3
from botocore.exceptions import ClientError

dynamodb = boto3.resource("dynamodb")
TABLE_NAME = os.environ.get("DRUG_TABLE", "DrugDiscoveryData")
table = dynamodb.Table(TABLE_NAME)

REQUIRED_FIELDS = {"drug_name", "target", "efficacy"}
def validate_headers(headers: List[str]) -> None:
    header_set = {h.strip().lower() for h in headers}
    missing = REQUIRED_FIELDS - header_set
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    
def validate_row(row: Dict[str, str]) -> Dict[str, str]:
    clean = {k.strip().lower(): v.strip() for k, v in row.items()}

    if not clean.get("drug_name"):
        raise ValueError("drug_name cannot be empty")

    if not clean.get("target"):
        raise ValueError("target cannot be empty")

    try:
        eff = float(clean.get("efficacy", ""))
        if eff < 0 or eff > 100:
            raise ValueError
    except ValueError:
        raise ValueError("efficacy must be a number between 0 and 100")

    clean["efficacy"] = eff
    return clean

def parse_csv(content: str) -> List[Dict[str, str]]:
    reader = csv.DictReader(io.StringIO(content))

    if not reader.fieldnames:
        raise ValueError("CSV has no headers")

    validate_headers(reader.fieldnames)

    records = []
    for i, row in enumerate(reader, start=2):
        try:
            records.append(validate_row(row))
        except ValueError as e:
            raise ValueError(f"Row {i}: {str(e)}")

    if not records:
        raise ValueError("CSV has no data rows")

    return records



def store_records(records: List[Dict[str, str]]) -> None:
    with table.batch_writer() as batch:
        for r in records:
            batch.put_item(
                Item={
                    "drug_name": r["drug_name"],
                    "target": r["target"],
                    "efficacy": r["efficacy"],
                }
            )

def fetch_all_records() -> List[Dict]:
    resp = table.scan()
    return resp.get("Items", [])


# -----------------------------
# HTTP Helpers
# -----------------------------

def response(status: int, body: Dict):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body),
    }


# -----------------------------
# Route Handlers
# -----------------------------

def handle_upload(event):
    body = event.get("body")

    if event.get("isBase64Encoded"):
        body = base64.b64decode(body).decode("utf-8")

    records = parse_csv(body)
    store_records(records)

    return response(200, {"message": "Upload successful", "count": len(records)})


def handle_get():
    items = fetch_all_records()
    return response(200, {"data": items, "count": len(items)})


# -----------------------------
# Lambda Entry
# -----------------------------

def lambda_handler(event, context):
    method = event.get("httpMethod")
    path = event.get("path", "")

    try:
        if method == "POST" and path.endswith("/upload"):
            return handle_upload(event)

        if method == "GET" and path.endswith("/drugs"):
            return handle_get()

        return response(404, {"error": "Not found"})

    except ValueError as e:
        return response(400, {"error": str(e)})
    except ClientError as e:
        return response(500, {"error": str(e)})
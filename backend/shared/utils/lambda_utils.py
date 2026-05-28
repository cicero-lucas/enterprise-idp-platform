import json
import os
import logging
from typing import Any, Dict
from aws_xray_sdk.core import xray_recorder, patch_all

patch_all()

logger = logging.getLogger()
logger.setLevel(os.environ.get("LOG_LEVEL", "INFO"))


def response(status_code: int, body: Any, headers: Dict = None) -> Dict:
    default_headers = {
        "Content-Type": "application/json",
        "Access-Control-Allow-Origin": os.environ.get("CORS_ORIGIN", "*"),
        "Access-Control-Allow-Headers": "Content-Type,Authorization,X-Tenant-Id",
        "Access-Control-Allow-Methods": "GET,POST,PUT,DELETE,OPTIONS",
    }
    if headers:
        default_headers.update(headers)
    return {
        "statusCode": status_code,
        "headers": default_headers,
        "body": json.dumps(body, default=str),
    }


def success(body: Any) -> Dict:
    return response(200, body)


def created(body: Any) -> Dict:
    return response(201, body)


def bad_request(message: str) -> Dict:
    return response(400, {"error": message})


def unauthorized(message: str = "Unauthorized") -> Dict:
    return response(401, {"error": message})


def forbidden(message: str = "Forbidden") -> Dict:
    return response(403, {"error": message})


def not_found(message: str = "Not found") -> Dict:
    return response(404, {"error": message})


def server_error(message: str = "Internal server error") -> Dict:
    return response(500, {"error": message})


def extract_tenant_and_user(event: Dict) -> tuple[str, str]:
    claims = event.get("requestContext", {}).get("authorizer", {}).get("claims", {})
    tenant_id = claims.get("custom:tenant_id") or event.get("headers", {}).get("X-Tenant-Id", "default")
    user_id = claims.get("sub", "anonymous")
    return tenant_id, user_id


def parse_body(event: Dict) -> Dict:
    body = event.get("body", "{}")
    if isinstance(body, str):
        return json.loads(body)
    return body or {}

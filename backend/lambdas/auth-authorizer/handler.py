import json
import os
import sys
import urllib.request

sys.path.insert(0, "/opt/python")

import jwt
from jwt import PyJWKClient
from shared.utils.lambda_utils import logger

_USER_POOL_ID = os.environ["COGNITO_USER_POOL_ID"]
_CLIENT_ID = os.environ["COGNITO_CLIENT_ID"]
_REGION = os.environ.get("AWS_REGION", "us-east-1")
_JWKS_URL = f"https://cognito-idp.{_REGION}.amazonaws.com/{_USER_POOL_ID}/.well-known/jwks.json"

_jwks_client = PyJWKClient(_JWKS_URL)

ROLE_PERMISSIONS = {
    "admin": ["*"],
    "manager": ["documents:read", "documents:write", "documents:delete", "users:read"],
    "analyst": ["documents:read", "documents:write"],
    "viewer": ["documents:read"],
}


def handler(event: dict, context) -> dict:
    token = _extract_token(event)
    if not token:
        return _deny("anonymous", event["methodArn"])

    try:
        signing_key = _jwks_client.get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            audience=_CLIENT_ID,
        )

        user_id = claims["sub"]
        tenant_id = claims.get("custom:tenant_id", "default")
        role = claims.get("custom:role", "viewer")

        policy = _generate_policy(user_id, "Allow", event["methodArn"])
        policy["context"] = {
            "sub": user_id,
            "custom:tenant_id": tenant_id,
            "custom:role": role,
            "email": claims.get("email", ""),
        }
        return policy

    except jwt.ExpiredSignatureError:
        logger.warning("Token expired")
        return _deny("expired", event["methodArn"])
    except Exception as e:
        logger.error(f"Auth error: {e}")
        return _deny("invalid", event["methodArn"])


def _extract_token(event: dict) -> str:
    auth_header = event.get("authorizationToken", "")
    if auth_header.startswith("Bearer "):
        return auth_header[7:]
    return auth_header


def _generate_policy(principal_id: str, effect: str, resource: str) -> dict:
    return {
        "principalId": principal_id,
        "policyDocument": {
            "Version": "2012-10-17",
            "Statement": [{
                "Action": "execute-api:Invoke",
                "Effect": effect,
                "Resource": resource,
            }],
        },
    }


def _deny(principal_id: str, resource: str) -> dict:
    return _generate_policy(principal_id, "Deny", resource)

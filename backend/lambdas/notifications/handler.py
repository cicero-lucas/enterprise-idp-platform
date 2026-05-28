import json
import os
import sys

sys.path.insert(0, "/opt/python")

import boto3
from shared.utils.lambda_utils import logger

_apigw = boto3.client("apigatewaymanagementapi", endpoint_url=os.environ.get("WEBSOCKET_ENDPOINT"))
_connections_table = boto3.resource("dynamodb").Table(os.environ["CONNECTIONS_TABLE"])


def handler(event: dict, context) -> dict:
    for record in event.get("Records", []):
        try:
            message = json.loads(record["Sns"]["Message"])
            _broadcast_to_tenant(message)
        except Exception as e:
            logger.error(f"Notification error: {e}", exc_info=True)
    return {"processed": len(event.get("Records", []))}


def _broadcast_to_tenant(message: dict) -> None:
    tenant_id = message.get("tenant_id")
    if not tenant_id:
        return

    response = _connections_table.query(
        IndexName="tenant-index",
        KeyConditionExpression=boto3.dynamodb.conditions.Key("tenant_id").eq(tenant_id),
    )

    stale_connections = []
    for conn in response.get("Items", []):
        connection_id = conn["connection_id"]
        try:
            _apigw.post_to_connection(
                ConnectionId=connection_id,
                Data=json.dumps(message),
            )
        except _apigw.exceptions.GoneException:
            stale_connections.append(connection_id)

    for conn_id in stale_connections:
        _connections_table.delete_item(Key={"connection_id": conn_id})

    logger.info(f"Notified {len(response.get('Items', [])) - len(stale_connections)} connections for tenant {tenant_id}")

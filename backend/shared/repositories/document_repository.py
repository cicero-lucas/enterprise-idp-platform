import os
from datetime import datetime
from typing import Optional, List, Dict, Any
import boto3
from boto3.dynamodb.conditions import Key, Attr
from ..models.document import Document, DocumentStatus


class DocumentRepository:
    def __init__(self):
        self._table = boto3.resource("dynamodb").Table(os.environ["DOCUMENTS_TABLE"])

    def save(self, document: Document) -> Document:
        document.updated_at = datetime.utcnow().isoformat()
        item = document.to_dict()
        # DynamoDB partition key: tenant_id, sort key: id
        self._table.put_item(Item=item)
        return document

    def get_by_id(self, tenant_id: str, document_id: str) -> Optional[Document]:
        response = self._table.get_item(Key={"tenant_id": tenant_id, "id": document_id})
        item = response.get("Item")
        return Document.from_dict(item) if item else None

    def update_status(self, tenant_id: str, document_id: str, status: DocumentStatus, error: str = None) -> None:
        update_expr = "SET #s = :s, updated_at = :u"
        expr_names = {"#s": "status"}
        expr_values = {":s": status.value, ":u": datetime.utcnow().isoformat()}
        if error:
            update_expr += ", error_message = :e"
            expr_values[":e"] = error
        self._table.update_item(
            Key={"tenant_id": tenant_id, "id": document_id},
            UpdateExpression=update_expr,
            ExpressionAttributeNames=expr_names,
            ExpressionAttributeValues=expr_values,
        )

    def update_fields(self, tenant_id: str, document_id: str, fields: Dict[str, Any]) -> None:
        fields["updated_at"] = datetime.utcnow().isoformat()
        set_parts = []
        expr_names = {}
        expr_values = {}
        for i, (k, v) in enumerate(fields.items()):
            alias = f"#f{i}"
            val_alias = f":v{i}"
            expr_names[alias] = k
            expr_values[val_alias] = v
            set_parts.append(f"{alias} = {val_alias}")
        self._table.update_item(
            Key={"tenant_id": tenant_id, "id": document_id},
            UpdateExpression="SET " + ", ".join(set_parts),
            ExpressionAttributeNames=expr_names,
            ExpressionAttributeValues=expr_values,
        )

    def list_by_tenant(
        self,
        tenant_id: str,
        status: Optional[str] = None,
        limit: int = 50,
        last_key: Optional[Dict] = None,
    ) -> Dict[str, Any]:
        kwargs = {
            "KeyConditionExpression": Key("tenant_id").eq(tenant_id),
            "Limit": limit,
            "ScanIndexForward": False,
        }
        if status:
            kwargs["FilterExpression"] = Attr("status").eq(status)
        if last_key:
            kwargs["ExclusiveStartKey"] = last_key

        response = self._table.query(**kwargs)
        return {
            "items": [Document.from_dict(i) for i in response.get("Items", [])],
            "last_key": response.get("LastEvaluatedKey"),
        }

    def list_by_user(self, tenant_id: str, user_id: str, limit: int = 50) -> List[Document]:
        response = self._table.query(
            IndexName="user-index",
            KeyConditionExpression=Key("tenant_id").eq(tenant_id) & Key("user_id").eq(user_id),
            Limit=limit,
            ScanIndexForward=False,
        )
        return [Document.from_dict(i) for i in response.get("Items", [])]

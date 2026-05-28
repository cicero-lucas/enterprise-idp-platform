import json
import os
import sys
from datetime import datetime

sys.path.insert(0, "/opt/python")

import boto3
from shared.models.document import DocumentStatus
from shared.repositories.document_repository import DocumentRepository
from shared.utils.lambda_utils import logger

_repo = DocumentRepository()
_sns = boto3.client("sns")
_TOPIC_ARN = os.environ["NOTIFICATIONS_TOPIC_ARN"]


def handler(event: dict, context) -> dict:
    tenant_id = event["tenant_id"]
    document_id = event["document_id"]
    user_id = event["user_id"]

    try:
        document = _repo.get_by_id(tenant_id, document_id)
        if not document:
            raise ValueError(f"Document {document_id} not found")

        created_at = datetime.fromisoformat(document.created_at)
        duration_ms = int((datetime.utcnow() - created_at).total_seconds() * 1000)

        _repo.update_fields(tenant_id, document_id, {
            "status": DocumentStatus.COMPLETED.value,
            "processing_duration_ms": duration_ms,
        })

        _sns.publish(
            TopicArn=_TOPIC_ARN,
            Message=json.dumps({
                "event_type": "DOCUMENT_PROCESSED",
                "document_id": document_id,
                "tenant_id": tenant_id,
                "user_id": user_id,
                "category": event.get("category", "OTHER"),
                "duration_ms": duration_ms,
                "timestamp": datetime.utcnow().isoformat(),
            }),
            Subject="Document Processing Completed",
            MessageAttributes={
                "tenant_id": {"DataType": "String", "StringValue": tenant_id},
                "event_type": {"DataType": "String", "StringValue": "DOCUMENT_PROCESSED"},
            },
        )

        logger.info(f"Document {document_id} completed in {duration_ms}ms")

        return {
            **event,
            "status": "COMPLETED",
            "processing_duration_ms": duration_ms,
        }

    except Exception as e:
        logger.error(f"Enrichment failed for {document_id}: {e}", exc_info=True)
        _repo.update_status(tenant_id, document_id, DocumentStatus.FAILED, str(e))
        raise

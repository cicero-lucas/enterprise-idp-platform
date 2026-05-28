import json
import os
import sys

sys.path.insert(0, "/opt/python")

import boto3
from shared.models.document import DocumentStatus
from shared.repositories.document_repository import DocumentRepository
from shared.utils.lambda_utils import logger

_repo = DocumentRepository()
_sfn = boto3.client("stepfunctions")
_STATE_MACHINE_ARN = os.environ["STATE_MACHINE_ARN"]


def handler(event: dict, context) -> dict:
    """Triggered by EventBridge when a document is uploaded to S3."""
    for record in event.get("Records", []):
        try:
            _process_record(record)
        except Exception as e:
            logger.error(f"Failed to process record: {e}", exc_info=True)
    return {"processed": len(event.get("Records", []))}


def _process_record(record: dict) -> None:
    s3_info = record.get("s3", {})
    bucket = s3_info.get("bucket", {}).get("name")
    s3_key = s3_info.get("object", {}).get("key", "").replace("+", " ")

    # Extract tenant_id and doc_id from key: documents/{tenant_id}/{doc_id}/{filename}
    parts = s3_key.split("/")
    if len(parts) < 4 or parts[0] != "documents":
        logger.warning(f"Unexpected S3 key format: {s3_key}")
        return

    tenant_id = parts[1]
    document_id = parts[2]

    document = _repo.get_by_id(tenant_id, document_id)
    if not document:
        logger.error(f"Document not found: {document_id}")
        return

    _repo.update_status(tenant_id, document_id, DocumentStatus.PROCESSING)

    execution_input = json.dumps({
        "document_id": document_id,
        "tenant_id": tenant_id,
        "user_id": document.user_id,
        "s3_key": s3_key,
        "file_type": document.file_type.value,
    })

    _sfn.start_execution(
        stateMachineArn=_STATE_MACHINE_ARN,
        name=f"doc-{document_id}",
        input=execution_input,
    )

    logger.info(f"Started Step Functions execution for document: {document_id}")

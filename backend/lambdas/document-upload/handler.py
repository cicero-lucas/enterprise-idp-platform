import json
import os
import sys
import uuid

sys.path.insert(0, "/opt/python")

import boto3
from shared.models.document import Document, DocumentType
from shared.repositories.document_repository import DocumentRepository
from shared.services.s3_service import S3Service
from shared.utils.lambda_utils import (
    success, created, bad_request, server_error,
    extract_tenant_and_user, parse_body, logger
)

_repo = DocumentRepository()
_s3 = S3Service()

ALLOWED_TYPES = {
    "application/pdf": DocumentType.PDF,
    "image/jpeg": DocumentType.IMAGE,
    "image/png": DocumentType.IMAGE,
    "image/tiff": DocumentType.IMAGE,
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": DocumentType.SPREADSHEET,
    "text/csv": DocumentType.SPREADSHEET,
}

MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB


def handler(event: dict, context) -> dict:
    try:
        tenant_id, user_id = extract_tenant_and_user(event)
        body = parse_body(event)

        file_name = body.get("file_name", "").strip()
        content_type = body.get("content_type", "").strip()
        file_size = body.get("file_size", 0)

        if not file_name or not content_type:
            return bad_request("file_name and content_type are required")

        if content_type not in ALLOWED_TYPES:
            return bad_request(f"Unsupported file type: {content_type}")

        if file_size > MAX_FILE_SIZE:
            return bad_request(f"File size exceeds maximum of 50MB")

        doc_id = str(uuid.uuid4())
        s3_key = f"documents/{tenant_id}/{doc_id}/{file_name}"

        document = Document(
            id=doc_id,
            tenant_id=tenant_id,
            user_id=user_id,
            file_name=file_name,
            file_type=ALLOWED_TYPES[content_type],
            s3_key=s3_key,
        )
        document.metadata.file_size_bytes = file_size

        _repo.save(document)

        upload_url = _s3.generate_presigned_upload_url(s3_key, content_type)

        logger.info(f"Document registered: {doc_id} for tenant: {tenant_id}")

        return created({
            "document_id": doc_id,
            "upload_url": upload_url,
            "s3_key": s3_key,
            "expires_in": 300,
        })

    except Exception as e:
        logger.error(f"Upload handler error: {e}", exc_info=True)
        return server_error(str(e))

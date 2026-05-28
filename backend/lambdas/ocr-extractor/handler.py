import sys

sys.path.insert(0, "/opt/python")

from shared.models.document import DocumentStatus, DocumentMetadata
from shared.repositories.document_repository import DocumentRepository
from shared.services.textract_service import TextractService
from shared.utils.lambda_utils import logger

_repo = DocumentRepository()
_textract = TextractService()


def handler(event: dict, context) -> dict:
    tenant_id = event["tenant_id"]
    document_id = event["document_id"]
    s3_key = event["s3_key"]

    try:
        logger.info(f"Starting OCR for document: {document_id}")

        result = _textract.analyze_document_sync(s3_key)

        _repo.update_fields(tenant_id, document_id, {
            "extracted_text": result["text"],
            "status": DocumentStatus.OCR_COMPLETED.value,
            "metadata": {
                "page_count": result["page_count"],
                "has_tables": result["has_tables"],
                "has_forms": result["has_forms"],
                "file_size_bytes": event.get("file_size_bytes", 0),
                "language": "pt",
            },
            "confidence_score": result["confidence"],
        })

        return {
            **event,
            "extracted_text": result["text"],
            "page_count": result["page_count"],
            "has_tables": result["has_tables"],
            "has_forms": result["has_forms"],
            "ocr_confidence": result["confidence"],
        }

    except Exception as e:
        logger.error(f"OCR failed for {document_id}: {e}", exc_info=True)
        _repo.update_status(tenant_id, document_id, DocumentStatus.FAILED, str(e))
        raise

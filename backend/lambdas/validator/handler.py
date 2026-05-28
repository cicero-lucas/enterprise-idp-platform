import sys
from datetime import datetime

sys.path.insert(0, "/opt/python")

from shared.models.document import DocumentStatus
from shared.repositories.document_repository import DocumentRepository
from shared.utils.lambda_utils import logger

_repo = DocumentRepository()

MIN_TEXT_LENGTH = 50
MIN_CONFIDENCE = 0.3


def handler(event: dict, context) -> dict:
    tenant_id = event["tenant_id"]
    document_id = event["document_id"]
    text = event.get("extracted_text", "")
    confidence = event.get("ocr_confidence", 0.0)

    try:
        issues = []

        if len(text.strip()) < MIN_TEXT_LENGTH:
            issues.append(f"Extracted text too short ({len(text)} chars)")

        if confidence < MIN_CONFIDENCE:
            issues.append(f"Low OCR confidence ({confidence:.2f})")

        if not event.get("category"):
            issues.append("Document category not determined")

        validation_result = {
            "is_valid": len(issues) == 0,
            "issues": issues,
            "validated_at": datetime.utcnow().isoformat(),
        }

        _repo.update_fields(tenant_id, document_id, {
            "status": DocumentStatus.VALIDATED.value,
            "ai_insights": {
                **event.get("ai_insights", {}),
                "validation": validation_result,
            },
        })

        logger.info(f"Validation for {document_id}: valid={validation_result['is_valid']}")

        return {**event, "validation": validation_result}

    except Exception as e:
        logger.error(f"Validation failed for {document_id}: {e}", exc_info=True)
        _repo.update_status(tenant_id, document_id, DocumentStatus.FAILED, str(e))
        raise

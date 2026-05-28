import sys

sys.path.insert(0, "/opt/python")

from shared.models.document import DocumentStatus, DocumentCategory
from shared.repositories.document_repository import DocumentRepository
from shared.services.bedrock_service import BedrockService
from shared.services.comprehend_service import ComprehendService
from shared.utils.lambda_utils import logger

_repo = DocumentRepository()
_bedrock = BedrockService()
_comprehend = ComprehendService()


def handler(event: dict, context) -> dict:
    tenant_id = event["tenant_id"]
    document_id = event["document_id"]
    text = event.get("extracted_text", "")

    try:
        logger.info(f"Classifying document: {document_id}")

        language = _comprehend.detect_language(text)
        classification = _bedrock.classify_document(text)

        category_str = classification.get("category", "OTHER").upper()
        try:
            category = DocumentCategory(category_str)
        except ValueError:
            category = DocumentCategory.OTHER

        confidence = classification.get("confidence", 0.5)

        _repo.update_fields(tenant_id, document_id, {
            "category": category.value,
            "confidence_score": confidence,
            "status": DocumentStatus.CLASSIFIED.value,
            "metadata": {
                **event.get("metadata", {}),
                "language": language,
                "page_count": event.get("page_count", 0),
                "has_tables": event.get("has_tables", False),
                "has_forms": event.get("has_forms", False),
                "file_size_bytes": event.get("file_size_bytes", 0),
            },
        })

        return {
            **event,
            "category": category.value,
            "language": language,
            "classification_confidence": confidence,
        }

    except Exception as e:
        logger.error(f"Classification failed for {document_id}: {e}", exc_info=True)
        _repo.update_status(tenant_id, document_id, DocumentStatus.FAILED, str(e))
        raise

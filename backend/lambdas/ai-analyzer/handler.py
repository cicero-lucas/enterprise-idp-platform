import sys

sys.path.insert(0, "/opt/python")

from shared.models.document import DocumentStatus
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
    category = event.get("category", "OTHER")
    language = event.get("language", "pt")

    try:
        logger.info(f"AI analysis for document: {document_id}")

        summary = _bedrock.summarize_document(text, category)
        insights = _bedrock.extract_insights(text, category)
        entities = _comprehend.extract_entities(text)
        key_phrases = _comprehend.detect_key_phrases(text, language)
        sentiment = _comprehend.detect_sentiment(text, language)

        insights["key_phrases"] = key_phrases
        insights["sentiment_analysis"] = sentiment

        _repo.update_fields(tenant_id, document_id, {
            "ai_summary": summary,
            "ai_insights": insights,
            "extracted_entities": [
                {"type": e.type, "value": e.value, "confidence": e.confidence, "page": e.page}
                for e in entities
            ],
            "status": DocumentStatus.EXTRACTED.value,
        })

        return {
            **event,
            "ai_summary": summary,
            "entities_count": len(entities),
        }

    except Exception as e:
        logger.error(f"AI analysis failed for {document_id}: {e}", exc_info=True)
        _repo.update_status(tenant_id, document_id, DocumentStatus.FAILED, str(e))
        raise

import sys

sys.path.insert(0, "/opt/python")

from shared.repositories.document_repository import DocumentRepository
from shared.services.bedrock_service import BedrockService
from shared.utils.lambda_utils import (
    success, bad_request, not_found, server_error,
    extract_tenant_and_user, parse_body, logger
)

_repo = DocumentRepository()
_bedrock = BedrockService()


def handler(event: dict, context) -> dict:
    try:
        tenant_id, user_id = extract_tenant_and_user(event)
        document_id = event.get("pathParameters", {}).get("id")
        body = parse_body(event)

        question = body.get("question", "").strip()
        history = body.get("history", [])

        if not question:
            return bad_request("question is required")

        document = _repo.get_by_id(tenant_id, document_id)
        if not document:
            return not_found(f"Document {document_id} not found")

        if not document.extracted_text:
            return bad_request("Document has no extracted text available")

        answer = _bedrock.chat_with_document(document.extracted_text, question, history)

        return success({
            "document_id": document_id,
            "question": question,
            "answer": answer,
            "document_category": document.category.value,
        })

    except Exception as e:
        logger.error(f"Chat handler error: {e}", exc_info=True)
        return server_error(str(e))

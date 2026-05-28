import json
import os
import pytest
from unittest.mock import MagicMock, patch
from freezegun import freeze_time

os.environ.update({
    "DOCUMENTS_TABLE": "test-documents",
    "DOCUMENTS_BUCKET": "test-bucket",
    "NOTIFICATIONS_TOPIC_ARN": "arn:aws:sns:us-east-1:123456789:test",
    "STATE_MACHINE_ARN": "arn:aws:states:us-east-1:123456789:stateMachine:test",
    "COGNITO_USER_POOL_ID": "us-east-1_test",
    "COGNITO_CLIENT_ID": "testclientid",
    "WEBSOCKET_ENDPOINT": "https://test.execute-api.us-east-1.amazonaws.com/test",
    "CONNECTIONS_TABLE": "test-connections",
    "AWS_DEFAULT_REGION": "us-east-1",
    "AWS_ACCESS_KEY_ID": "testing",
    "AWS_SECRET_ACCESS_KEY": "testing",
})

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from shared.models.document import Document, DocumentStatus, DocumentType, DocumentCategory, DocumentMetadata


class TestDocumentModel:
    def test_document_creation_defaults(self):
        doc = Document(
            tenant_id="tenant-1",
            user_id="user-1",
            file_name="test.pdf",
            file_type=DocumentType.PDF,
            s3_key="documents/tenant-1/doc-1/test.pdf",
        )
        assert doc.status == DocumentStatus.UPLOADED
        assert doc.category == DocumentCategory.OTHER
        assert doc.confidence_score == 0.0
        assert doc.extracted_entities == []
        assert doc.id is not None

    def test_document_to_dict_roundtrip(self):
        doc = Document(
            tenant_id="tenant-1",
            user_id="user-1",
            file_name="invoice.pdf",
            file_type=DocumentType.PDF,
            s3_key="documents/tenant-1/abc/invoice.pdf",
        )
        doc.status = DocumentStatus.COMPLETED
        doc.category = DocumentCategory.INVOICE
        doc.confidence_score = 0.95

        data = doc.to_dict()
        restored = Document.from_dict(data)

        assert restored.id == doc.id
        assert restored.status == DocumentStatus.COMPLETED
        assert restored.category == DocumentCategory.INVOICE
        assert restored.confidence_score == 0.95

    def test_document_from_dict_with_entities(self):
        data = {
            "id": "test-id",
            "tenant_id": "t1",
            "user_id": "u1",
            "file_name": "contract.pdf",
            "file_type": "PDF",
            "s3_key": "documents/t1/test-id/contract.pdf",
            "status": "COMPLETED",
            "category": "CONTRACT",
            "metadata": {"page_count": 5, "file_size_bytes": 1024, "language": "pt", "has_tables": False, "has_forms": True},
            "extracted_entities": [{"type": "PERSON", "value": "João Silva", "confidence": 0.98, "page": 1}],
            "confidence_score": 0.92,
        }
        doc = Document.from_dict(data)
        assert len(doc.extracted_entities) == 1
        assert doc.extracted_entities[0].value == "João Silva"
        assert doc.metadata.has_forms is True


class TestUploadHandler:
    @patch("shared.repositories.document_repository.DocumentRepository.save")
    @patch("shared.services.s3_service.S3Service.generate_presigned_upload_url")
    def test_upload_success(self, mock_presigned, mock_save):
        mock_presigned.return_value = "https://s3.amazonaws.com/presigned-url"
        mock_save.return_value = None

        from lambdas.document_upload.handler import handler

        event = {
            "requestContext": {"authorizer": {"claims": {"sub": "user-1", "custom:tenant_id": "tenant-1"}}},
            "body": json.dumps({
                "file_name": "invoice.pdf",
                "content_type": "application/pdf",
                "file_size": 1024 * 100,
            }),
        }

        response = handler(event, None)
        assert response["statusCode"] == 201
        body = json.loads(response["body"])
        assert "document_id" in body
        assert "upload_url" in body

    def test_upload_invalid_content_type(self):
        from lambdas.document_upload.handler import handler

        event = {
            "requestContext": {"authorizer": {"claims": {"sub": "user-1", "custom:tenant_id": "tenant-1"}}},
            "body": json.dumps({
                "file_name": "malware.exe",
                "content_type": "application/x-msdownload",
                "file_size": 1024,
            }),
        }

        response = handler(event, None)
        assert response["statusCode"] == 400

    def test_upload_file_too_large(self):
        from lambdas.document_upload.handler import handler

        event = {
            "requestContext": {"authorizer": {"claims": {"sub": "user-1", "custom:tenant_id": "tenant-1"}}},
            "body": json.dumps({
                "file_name": "huge.pdf",
                "content_type": "application/pdf",
                "file_size": 100 * 1024 * 1024,  # 100MB
            }),
        }

        response = handler(event, None)
        assert response["statusCode"] == 400

    def test_upload_missing_fields(self):
        from lambdas.document_upload.handler import handler

        event = {
            "requestContext": {"authorizer": {"claims": {"sub": "user-1", "custom:tenant_id": "tenant-1"}}},
            "body": json.dumps({}),
        }

        response = handler(event, None)
        assert response["statusCode"] == 400


class TestValidatorHandler:
    def test_valid_document_passes(self):
        from lambdas.validator.handler import handler

        event = {
            "tenant_id": "tenant-1",
            "document_id": "doc-1",
            "extracted_text": "Este é um contrato de prestação de serviços entre as partes envolvidas.",
            "ocr_confidence": 0.95,
            "category": "CONTRACT",
        }

        with patch("shared.repositories.document_repository.DocumentRepository.update_fields"):
            result = handler(event, None)

        assert result["validation"]["is_valid"] is True
        assert result["validation"]["issues"] == []

    def test_short_text_fails_validation(self):
        from lambdas.validator.handler import handler

        event = {
            "tenant_id": "tenant-1",
            "document_id": "doc-1",
            "extracted_text": "Curto",
            "ocr_confidence": 0.95,
            "category": "OTHER",
        }

        with patch("shared.repositories.document_repository.DocumentRepository.update_fields"):
            result = handler(event, None)

        assert result["validation"]["is_valid"] is False
        assert len(result["validation"]["issues"]) > 0

    def test_low_confidence_fails_validation(self):
        from lambdas.validator.handler import handler

        event = {
            "tenant_id": "tenant-1",
            "document_id": "doc-1",
            "extracted_text": "Este é um texto suficientemente longo para passar na validação de tamanho mínimo.",
            "ocr_confidence": 0.1,
            "category": "OTHER",
        }

        with patch("shared.repositories.document_repository.DocumentRepository.update_fields"):
            result = handler(event, None)

        assert result["validation"]["is_valid"] is False

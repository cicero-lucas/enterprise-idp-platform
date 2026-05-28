import json
import os
import boto3
import pytest
from moto import mock_aws

os.environ.update({
    "DOCUMENTS_TABLE": "test-documents",
    "DOCUMENTS_BUCKET": "test-bucket",
    "NOTIFICATIONS_TOPIC_ARN": "arn:aws:sns:us-east-1:123456789012:test",
    "STATE_MACHINE_ARN": "arn:aws:states:us-east-1:123456789012:stateMachine:test",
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


@pytest.fixture
def aws_resources():
    with mock_aws():
        dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
        table = dynamodb.create_table(
            TableName="test-documents",
            KeySchema=[
                {"AttributeName": "tenant_id", "KeyType": "HASH"},
                {"AttributeName": "id", "KeyType": "RANGE"},
            ],
            AttributeDefinitions=[
                {"AttributeName": "tenant_id", "AttributeType": "S"},
                {"AttributeName": "id", "AttributeType": "S"},
                {"AttributeName": "user_id", "AttributeType": "S"},
            ],
            GlobalSecondaryIndexes=[{
                "IndexName": "user-index",
                "KeySchema": [
                    {"AttributeName": "tenant_id", "KeyType": "HASH"},
                    {"AttributeName": "user_id", "KeyType": "RANGE"},
                ],
                "Projection": {"ProjectionType": "ALL"},
            }],
            BillingMode="PAY_PER_REQUEST",
        )

        s3 = boto3.client("s3", region_name="us-east-1")
        s3.create_bucket(Bucket="test-bucket")

        yield {"table": table, "s3": s3}


class TestDocumentRepository:
    def test_save_and_retrieve(self, aws_resources):
        from shared.models.document import Document, DocumentType, DocumentStatus
        from shared.repositories.document_repository import DocumentRepository

        repo = DocumentRepository()
        doc = Document(
            id="test-doc-1",
            tenant_id="tenant-1",
            user_id="user-1",
            file_name="test.pdf",
            file_type=DocumentType.PDF,
            s3_key="documents/tenant-1/test-doc-1/test.pdf",
        )

        repo.save(doc)
        retrieved = repo.get_by_id("tenant-1", "test-doc-1")

        assert retrieved is not None
        assert retrieved.id == "test-doc-1"
        assert retrieved.file_name == "test.pdf"

    def test_update_status(self, aws_resources):
        from shared.models.document import Document, DocumentType, DocumentStatus
        from shared.repositories.document_repository import DocumentRepository

        repo = DocumentRepository()
        doc = Document(
            id="test-doc-2",
            tenant_id="tenant-1",
            user_id="user-1",
            file_name="invoice.pdf",
            file_type=DocumentType.PDF,
            s3_key="documents/tenant-1/test-doc-2/invoice.pdf",
        )
        repo.save(doc)
        repo.update_status("tenant-1", "test-doc-2", DocumentStatus.COMPLETED)

        updated = repo.get_by_id("tenant-1", "test-doc-2")
        assert updated.status == DocumentStatus.COMPLETED

    def test_list_by_tenant(self, aws_resources):
        from shared.models.document import Document, DocumentType
        from shared.repositories.document_repository import DocumentRepository

        repo = DocumentRepository()
        for i in range(3):
            doc = Document(
                id=f"doc-{i}",
                tenant_id="tenant-list",
                user_id="user-1",
                file_name=f"file-{i}.pdf",
                file_type=DocumentType.PDF,
                s3_key=f"documents/tenant-list/doc-{i}/file-{i}.pdf",
            )
            repo.save(doc)

        result = repo.list_by_tenant("tenant-list")
        assert len(result["items"]) == 3

    def test_get_nonexistent_returns_none(self, aws_resources):
        from shared.repositories.document_repository import DocumentRepository

        repo = DocumentRepository()
        result = repo.get_by_id("tenant-1", "nonexistent-id")
        assert result is None


class TestS3Service:
    def test_generate_presigned_url(self, aws_resources):
        from shared.services.s3_service import S3Service

        s3_svc = S3Service()
        url = s3_svc.generate_presigned_upload_url("documents/t1/d1/file.pdf", "application/pdf")
        assert "test-bucket" in url
        assert "documents" in url

    def test_get_object_metadata(self, aws_resources):
        from shared.services.s3_service import S3Service

        aws_resources["s3"].put_object(
            Bucket="test-bucket",
            Key="documents/t1/d1/file.pdf",
            Body=b"PDF content",
            ContentType="application/pdf",
        )

        s3_svc = S3Service()
        meta = s3_svc.get_object_metadata("documents/t1/d1/file.pdf")
        assert meta["content_length"] == 11

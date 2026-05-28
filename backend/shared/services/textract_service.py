import os
import boto3
from typing import Dict, Any, List


class TextractService:
    def __init__(self):
        self._client = boto3.client("textract")
        self._bucket = os.environ["DOCUMENTS_BUCKET"]

    def extract_text_sync(self, s3_key: str) -> Dict[str, Any]:
        """Sync extraction for small documents (< 5MB, single page)."""
        response = self._client.detect_document_text(
            Document={"S3Object": {"Bucket": self._bucket, "Name": s3_key}}
        )
        return self._parse_blocks(response["Blocks"])

    def analyze_document_sync(self, s3_key: str) -> Dict[str, Any]:
        """Sync analysis with forms and tables detection."""
        response = self._client.analyze_document(
            Document={"S3Object": {"Bucket": self._bucket, "Name": s3_key}},
            FeatureTypes=["TABLES", "FORMS"],
        )
        return self._parse_blocks(response["Blocks"])

    def start_async_extraction(self, s3_key: str, sns_topic_arn: str, role_arn: str) -> str:
        """Start async job for large/multi-page documents."""
        response = self._client.start_document_text_detection(
            DocumentLocation={"S3Object": {"Bucket": self._bucket, "Name": s3_key}},
            NotificationChannel={"SNSTopicArn": sns_topic_arn, "RoleArn": role_arn},
        )
        return response["JobId"]

    def get_async_results(self, job_id: str) -> Dict[str, Any]:
        all_blocks = []
        next_token = None
        while True:
            kwargs = {"JobId": job_id}
            if next_token:
                kwargs["NextToken"] = next_token
            response = self._client.get_document_text_detection(**kwargs)
            if response["JobStatus"] == "FAILED":
                raise RuntimeError(f"Textract job failed: {response.get('StatusMessage')}")
            all_blocks.extend(response.get("Blocks", []))
            next_token = response.get("NextToken")
            if not next_token:
                break
        return self._parse_blocks(all_blocks)

    def _parse_blocks(self, blocks: List[Dict]) -> Dict[str, Any]:
        lines = []
        has_tables = False
        has_forms = False
        confidence_scores = []

        for block in blocks:
            block_type = block.get("BlockType")
            confidence = block.get("Confidence", 0)
            confidence_scores.append(confidence)

            if block_type == "LINE":
                lines.append(block.get("Text", ""))
            elif block_type == "TABLE":
                has_tables = True
            elif block_type == "KEY_VALUE_SET":
                has_forms = True

        avg_confidence = sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0

        return {
            "text": "\n".join(lines),
            "page_count": max((b.get("Page", 1) for b in blocks), default=1),
            "has_tables": has_tables,
            "has_forms": has_forms,
            "confidence": avg_confidence / 100,
        }

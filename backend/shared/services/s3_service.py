import os
import boto3
from typing import Dict, Optional


class S3Service:
    def __init__(self):
        self._client = boto3.client("s3")
        self._bucket = os.environ["DOCUMENTS_BUCKET"]

    def generate_presigned_upload_url(self, s3_key: str, content_type: str, expires: int = 300) -> str:
        return self._client.generate_presigned_url(
            "put_object",
            Params={"Bucket": self._bucket, "Key": s3_key, "ContentType": content_type},
            ExpiresIn=expires,
        )

    def generate_presigned_download_url(self, s3_key: str, expires: int = 300) -> str:
        return self._client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self._bucket, "Key": s3_key},
            ExpiresIn=expires,
        )

    def get_object(self, s3_key: str) -> bytes:
        response = self._client.get_object(Bucket=self._bucket, Key=s3_key)
        return response["Body"].read()

    def get_object_metadata(self, s3_key: str) -> Dict:
        response = self._client.head_object(Bucket=self._bucket, Key=s3_key)
        return {
            "content_type": response.get("ContentType", ""),
            "content_length": response.get("ContentLength", 0),
            "last_modified": str(response.get("LastModified", "")),
        }

    def delete_object(self, s3_key: str) -> None:
        self._client.delete_object(Bucket=self._bucket, Key=s3_key)

    def copy_object(self, source_key: str, dest_key: str) -> None:
        self._client.copy_object(
            Bucket=self._bucket,
            CopySource={"Bucket": self._bucket, "Key": source_key},
            Key=dest_key,
        )

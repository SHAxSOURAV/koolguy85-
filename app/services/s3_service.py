import logging
import boto3
from botocore.exceptions import BotoCoreError, ClientError
from app.core.config import settings

logger = logging.getLogger("s3_service")


class S3Service:
    def __init__(self):
        self._s3_client = None

    def get_client(self):
        if self._s3_client is None and settings.AWS_ACCESS_KEY_ID and settings.AWS_SECRET_ACCESS_KEY:
            self._s3_client = boto3.client(
                "s3",
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.AWS_REGION,
            )
        return self._s3_client

    def upload_file(self, file_bytes: bytes, object_name: str, content_type: str = "application/octet-stream") -> str:
        """Upload file bytes to S3 bucket and return public URL."""
        client = self.get_client()
        if not client:
            raise Exception("AWS S3 client credentials not configured.")

        try:
            client.put_object(
                Bucket=settings.AWS_S3_BUCKET_NAME,
                Key=object_name,
                Body=file_bytes,
                ContentType=content_type,
            )
            url = f"https://{settings.AWS_S3_BUCKET_NAME}.s3.{settings.AWS_REGION}.amazonaws.com/{object_name}"
            logger.info(f"File uploaded to S3: {url}")
            return url
        except (BotoCoreError, ClientError) as e:
            logger.error(f"S3 upload error: {e}")
            raise Exception(f"Failed to upload file to S3: {str(e)}")

    def delete_file(self, object_name: str) -> bool:
        """Delete an object from the configured S3 bucket."""
        client = self.get_client()
        if not client:
            return False
        try:
            client.delete_object(
                Bucket=settings.AWS_S3_BUCKET_NAME,
                Key=object_name,
            )
            logger.info(f"File deleted from S3: {object_name}")
            return True
        except (BotoCoreError, ClientError) as e:
            logger.error(f"S3 delete error for {object_name}: {e}")
            return False


s3_service = S3Service()


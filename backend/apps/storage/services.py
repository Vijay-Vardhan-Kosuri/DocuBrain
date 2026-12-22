"""Storage backend implementations for DocuBrain documents."""
import os
import uuid
from abc import ABC, abstractmethod
from pathlib import Path

from django.conf import settings


class BaseStorageBackend(ABC):
    @abstractmethod
    def save(self, key: str, content_bytes: bytes) -> str:
        """Persist bytes under key and return stored key."""

    @abstractmethod
    def read(self, key: str) -> bytes:
        """Read bytes for stored key."""

    @abstractmethod
    def delete(self, key: str) -> None:
        """Remove stored object."""

    @abstractmethod
    def exists(self, key: str) -> bool:
        """Check whether stored key exists."""


class LocalFilesystemStorage(BaseStorageBackend):
    """Stores document binaries safely under LOCAL_STORAGE_ROOT without path traversal."""

    def __init__(self, root: Path | None = None):
        self.root = Path(root or settings.LOCAL_STORAGE_ROOT).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _resolve(self, key: str) -> Path:
        target = (self.root / key).resolve()
        if not str(target).startswith(str(self.root)):
            raise ValueError("Invalid storage key path.")
        return target

    def save(self, key: str, content_bytes: bytes) -> str:
        target = self._resolve(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content_bytes)
        return key

    def read(self, key: str) -> bytes:
        target = self._resolve(key)
        return target.read_bytes()

    def delete(self, key: str) -> None:
        target = self._resolve(key)
        if target.exists():
            target.unlink()

    def exists(self, key: str) -> bool:
        return self._resolve(key).exists()


class S3StorageBackend(BaseStorageBackend):
    """S3-compatible object storage backend using boto3."""

    def __init__(self):
        import boto3

        self.bucket = os.getenv("AWS_STORAGE_BUCKET_NAME", "docubrain-documents")
        endpoint = os.getenv("AWS_S3_ENDPOINT_URL") or None
        self.client = boto3.client(
            "s3",
            region_name=os.getenv("AWS_S3_REGION_NAME", "us-east-1"),
            endpoint_url=endpoint,
        )

    def save(self, key: str, content_bytes: bytes) -> str:
        self.client.put_object(Bucket=self.bucket, Key=key, Body=content_bytes)
        return key

    def read(self, key: str) -> bytes:
        resp = self.client.get_object(Bucket=self.bucket, Key=key)
        return resp["Body"].read()

    def delete(self, key: str) -> None:
        self.client.delete_object(Bucket=self.bucket, Key=key)

    def exists(self, key: str) -> bool:
        try:
            self.client.head_object(Bucket=self.bucket, Key=key)
            return True
        except Exception:
            return False


def get_storage_backend() -> BaseStorageBackend:
    backend = getattr(settings, "STORAGE_BACKEND", "local").lower()
    if backend == "s3":
        return S3StorageBackend()
    return LocalFilesystemStorage()


def generate_storage_key(organization_id: str, workspace_id: str, filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower()
    return f"orgs/{organization_id}/workspaces/{workspace_id}/{uuid.uuid4().hex}{ext}"

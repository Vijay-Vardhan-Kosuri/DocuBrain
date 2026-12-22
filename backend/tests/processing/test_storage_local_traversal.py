"""Tests for local storage path traversal protection."""
import pytest

from apps.storage.services import LocalFilesystemStorage


def test_local_storage_blocks_path_traversal(tmp_path):
    storage = LocalFilesystemStorage(root=tmp_path)
    with pytest.raises(ValueError):
        storage.save("../../etc/passwd", b"blocked")

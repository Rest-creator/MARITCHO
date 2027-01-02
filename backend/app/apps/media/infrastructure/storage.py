import os
from pathlib import Path

from app.apps.media.domain.repositories import MediaStorage

MEDIA_ROOT = Path(os.getenv("MEDIA_STORAGE_PATH", "storage/media")).resolve()


class LocalMediaStorage(MediaStorage):
    """Files on the server's own disk, under MEDIA_STORAGE_PATH."""

    def write(self, name: str, content: bytes) -> None:
        MEDIA_ROOT.mkdir(parents=True, exist_ok=True)
        (MEDIA_ROOT / name).write_bytes(content)

    def delete(self, name: str) -> None:
        (MEDIA_ROOT / name).unlink(missing_ok=True)

    def find(self, name: str) -> Path | None:
        path = (MEDIA_ROOT / name).resolve()
        return path if MEDIA_ROOT in path.parents and path.is_file() else None

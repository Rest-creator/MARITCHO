import uuid

from fastapi import APIRouter, Depends, File, Header, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from opentelemetry import trace

from app.apps.accounts.domain.entities import Person
from app.apps.accounts.interface_adapters.dependencies import get_current_user
from app.apps.media.domain.services import OpenMediaUseCase, UploadMediaUseCase
from app.apps.media.interface_adapters.dependencies import (
    get_open_media_use_case,
    get_upload_media_use_case,
)

router = APIRouter(prefix="/media", tags=["media"])
tracer = trace.get_tracer(__name__)

MAX_PHOTO_BYTES = 2 * 1024 * 1024
MAX_AUDIO_BYTES = 1 * 1024 * 1024
MEDIA_TYPES = {
    "image/jpeg": (MAX_PHOTO_BYTES, ".jpg"),
    "image/webp": (MAX_PHOTO_BYTES, ".webp"),
    "audio/webm": (MAX_AUDIO_BYTES, ".webm"),
    "audio/ogg": (MAX_AUDIO_BYTES, ".ogg"),
    "audio/aac": (MAX_AUDIO_BYTES, ".aac"),
    "audio/mp4": (MAX_AUDIO_BYTES, ".m4a"),
    "audio/x-m4a": (MAX_AUDIO_BYTES, ".m4a"),
}


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_media(
    file: UploadFile = File(...),  # noqa: B008
    idempotency_key: str = Header(..., alias="Idempotency-Key"),
    current_user: Person = Depends(get_current_user),
    use_case: UploadMediaUseCase = Depends(get_upload_media_use_case),
) -> dict[str, object]:
    with tracer.start_as_current_span("media.upload") as span:
        content_type = (file.content_type or "").split(";")[0].strip().lower()
        if content_type not in MEDIA_TYPES:
            raise HTTPException(status_code=415, detail="Unsupported media type")
        max_bytes, suffix = MEDIA_TYPES[content_type]
        content = await file.read(max_bytes + 1)
        if len(content) > max_bytes:
            raise HTTPException(status_code=413, detail="Media file is too large")
        if not content:
            raise HTTPException(status_code=400, detail="The file is empty")
        span.set_attribute("media.content_type", content_type)
        span.set_attribute("media.size_bytes", len(content))

        media = await use_case.execute(
            owner_id=current_user.id,
            idempotency_key=idempotency_key[:128],
            content=content,
            content_type=content_type,
            suffix=suffix,
        )
        return {
            "id": str(media.id),
            "content_type": media.content_type,
            "size_bytes": media.size_bytes,
            "url": f"/media/{media.id}",
        }


@router.get("/{media_id}")
async def download_media(
    media_id: uuid.UUID,
    current_user: Person = Depends(get_current_user),
    use_case: OpenMediaUseCase = Depends(get_open_media_use_case),
) -> FileResponse:
    with tracer.start_as_current_span("media.download") as span:
        span.set_attribute("media.id", str(media_id))
        media = await use_case.execute(media_id, current_user)
        headers = {"Cache-Control": "no-store"} if media.is_confidential else {}
        return FileResponse(media.path, media_type=media.content_type, headers=headers)

import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass
class MediaFile:
    id: uuid.UUID
    owner_id: uuid.UUID
    storage_name: str
    content_type: str
    size_bytes: int
    created_at: datetime

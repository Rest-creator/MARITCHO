import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, model_validator

from app.shared_kernel.enums import TradeEnum


class BlockCreate(BaseModel):
    """The person, or the open job whose client to block."""

    person_id: uuid.UUID | None = None
    job_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def exactly_one(self) -> "BlockCreate":
        if (self.person_id is None) == (self.job_id is None):
            raise ValueError("Give either person_id or job_id")
        return self


class BlockedPersonOut(BaseModel):
    """No phone number, and no name when the post they were blocked from had none."""

    model_config = ConfigDict(from_attributes=True)

    person_id: uuid.UUID
    name: str | None
    job_trade: TradeEnum | None
    job_suburb: str | None
    created_at: datetime

"""One person keeping another away (ADR-019). Framework-free."""

import uuid
from dataclasses import dataclass
from datetime import datetime

from app.shared_kernel.enums import TradeEnum


@dataclass(frozen=True)
class BlockedPerson:
    person_id: uuid.UUID
    # None for a client, and for anyone blocked from an open job: neither shows a
    # name to strangers, so the list names the job instead.
    name: str | None
    job_trade: TradeEnum | None
    job_suburb: str | None
    created_at: datetime

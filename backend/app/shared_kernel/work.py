import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class WorkRef:
    """One piece of hired work: an ordinary job or a crew job. Exactly one is set."""

    job_id: uuid.UUID | None = None
    crew_order_id: uuid.UUID | None = None

    def __post_init__(self) -> None:
        if (self.job_id is None) == (self.crew_order_id is None):
            raise ValueError("Give either a job or a crew order")

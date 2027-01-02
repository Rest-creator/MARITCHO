import uuid
from collections.abc import Sequence
from decimal import Decimal

from app.apps.jobs.domain.entities import Job, JobStatusEnum
from app.apps.jobs.domain.repositories import JobOfferRepository, JobRepository
from app.apps.messaging.domain.entities import Message, MessageTypeEnum
from app.apps.messaging.domain.repositories import ChatBroadcaster, MessageRepository
from app.core.exceptions import ForbiddenError, NotFoundError, ValidationConflictError
from app.shared_kernel.enums import RoleEnum
from app.shared_kernel.ports import BlockPort
from app.shared_kernel.unit_of_work import UnitOfWork

# Offer-submitted-but-not-booked workers are only job parties while the job
# is still open for offers. Once it's BOOKED (or later), a losing bidder's
# offer row must stop granting access — only job.buyer_id/job.worker_id do.
_OFFER_GRANTS_PARTY_STATUSES = (JobStatusEnum.REQUESTED, JobStatusEnum.MATCHED)


def _validate_message_payload(
    message_type: MessageTypeEnum,
    body: str | None,
    media_url: str | None,
    latitude: Decimal | None,
    longitude: Decimal | None,
) -> None:
    if message_type == MessageTypeEnum.TEXT and not body:
        raise ValidationConflictError("A TEXT message requires a body")
    if message_type in (MessageTypeEnum.VOICE_NOTE, MessageTypeEnum.PHOTO) and not media_url:
        raise ValidationConflictError(f"A {message_type.value} message requires media_url")
    if message_type == MessageTypeEnum.LOCATION and (latitude is None or longitude is None):
        raise ValidationConflictError("A LOCATION message requires latitude and longitude")


async def _require_job_party(
    jobs: JobRepository,
    job_id: uuid.UUID,
    user_id: uuid.UUID,
    user_capabilities: frozenset[RoleEnum],
    blocks: BlockPort,
    offers: JobOfferRepository | None = None,
) -> Job:
    job = await jobs.get(job_id)
    if job is None:
        raise NotFoundError("Job not found")
    is_party = user_id in (job.buyer_id, job.worker_id)
    if (
        not is_party
        and offers is not None
        and RoleEnum.WORKER in user_capabilities
        and job.status in _OFFER_GRANTS_PARTY_STATUSES
    ):
        job_offers = await offers.get_for_job(job_id)
        # A bidder is only here to talk to the client, so a block ends that (ADR-019).
        is_party = user_id in job_offers and job.buyer_id not in await blocks.blocked_with(user_id)
    if not is_party and RoleEnum.OPS not in user_capabilities:
        raise ForbiddenError("Not permitted to view this job's messages")
    return job


async def _refuse_when_blocked(
    job: Job, sender_id: uuid.UUID, blocks: BlockPort, offers: JobOfferRepository | None
) -> None:
    """A message needs someone who may read it. Doesn't say who blocked whom."""
    if sender_id != job.buyer_id:
        readers = {job.buyer_id}
    elif job.status not in _OFFER_GRANTS_PARTY_STATUSES:
        readers = {job.worker_id} if job.worker_id is not None else set()
    else:
        readers = set(await offers.get_for_job(job.id)) if offers is not None else set()
    if readers and readers <= await blocks.blocked_with(sender_id):
        raise ForbiddenError("You can't message each other.")


class SendMessageUseCase:
    """jobs is a foundational direct dependency here (same precedent as
    workers -> accounts) — messaging doesn't own Job, but needs it for
    the party check every message send/read requires."""

    def __init__(
        self,
        messages: MessageRepository,
        jobs: JobRepository,
        broadcaster: ChatBroadcaster,
        blocks: BlockPort,
        uow: UnitOfWork,
        offers: JobOfferRepository | None = None,
    ) -> None:
        self._messages = messages
        self._jobs = jobs
        self._blocks = blocks
        self._broadcaster = broadcaster
        self._uow = uow
        self._offers = offers

    async def execute(
        self,
        *,
        job_id: uuid.UUID,
        sender_id: uuid.UUID,
        sender_capabilities: frozenset[RoleEnum],
        message_type: MessageTypeEnum,
        body: str | None,
        media_url: str | None,
        duration_seconds: int | None,
        latitude: Decimal | None,
        longitude: Decimal | None,
    ) -> Message:
        job = await _require_job_party(
            self._jobs, job_id, sender_id, sender_capabilities, self._blocks, self._offers
        )
        _validate_message_payload(message_type, body, media_url, latitude, longitude)
        if RoleEnum.OPS not in sender_capabilities:
            await _refuse_when_blocked(job, sender_id, self._blocks, self._offers)

        message = await self._messages.add(
            job_id=job_id,
            sender_id=sender_id,
            message_type=message_type,
            body=body,
            media_url=media_url,
            duration_seconds=duration_seconds,
            latitude=latitude,
            longitude=longitude,
        )
        await self._uow.commit()
        # Published after commit so subscribers only ever see durably-stored messages.
        await self._broadcaster.publish(job_id, message)
        return message


class ListMessagesUseCase:
    def __init__(
        self,
        messages: MessageRepository,
        jobs: JobRepository,
        blocks: BlockPort,
        offers: JobOfferRepository | None = None,
    ) -> None:
        self._messages = messages
        self._jobs = jobs
        self._blocks = blocks
        self._offers = offers

    async def execute(
        self,
        job_id: uuid.UUID,
        current_user_id: uuid.UUID,
        current_user_capabilities: frozenset[RoleEnum],
        *,
        limit: int,
        offset: int,
    ) -> Sequence[Message]:
        await _require_job_party(
            self._jobs,
            job_id,
            current_user_id,
            current_user_capabilities,
            self._blocks,
            self._offers,
        )
        return await self._messages.list_by_job(job_id, limit=limit, offset=offset)


class MarkMessagesReadUseCase:
    def __init__(
        self,
        messages: MessageRepository,
        jobs: JobRepository,
        blocks: BlockPort,
        uow: UnitOfWork,
        offers: JobOfferRepository | None = None,
    ) -> None:
        self._messages = messages
        self._jobs = jobs
        self._blocks = blocks
        self._uow = uow
        self._offers = offers

    async def execute(
        self, job_id: uuid.UUID, reader_id: uuid.UUID, reader_capabilities: frozenset[RoleEnum]
    ) -> None:
        await _require_job_party(
            self._jobs, job_id, reader_id, reader_capabilities, self._blocks, self._offers
        )
        await self._messages.mark_read(job_id, reader_id)
        await self._uow.commit()

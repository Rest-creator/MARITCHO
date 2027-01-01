import uuid
from collections.abc import Sequence

from app.apps.accounts.domain.repositories import PersonRepository
from app.apps.workers.domain.entities import (
    WorkerReference,
    WorkerVouch,
    WorkerWorkPhoto,
)
from app.apps.workers.domain.repositories import (
    MediaOwnershipRepository,
    StandingRepository,
    WorkerReferenceRepository,
    WorkerVettingRepository,
    WorkerVouchRepository,
    WorkerWorkPhotoRepository,
)
from app.apps.workers.domain.services.standing import VOUCHER_MINIMUM_GRADE, RecomputeGradeUseCase
from app.apps.workers.domain.services.vetting import require_owned_photo
from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    IntegrityConflictError,
    NotFoundError,
    ValidationConflictError,
)
from app.shared_kernel.clock import utcnow
from app.shared_kernel.enums import (
    GradeEnum,
    RoleEnum,
)
from app.shared_kernel.grading import meets_minimum_grade
from app.shared_kernel.unit_of_work import UnitOfWork

# Evidence of works completed: photos a worker shows clients.
MAX_WORK_PHOTOS = 10

MAX_WORK_PHOTO_BYTES = 1024 * 1024


class AddReferenceUseCase:
    """Gates IDENTIFIED -> APPRENTICE (ADR-005)."""

    def __init__(
        self,
        references: WorkerReferenceRepository,
        standings: StandingRepository,
        uow: UnitOfWork,
        recompute_grade: RecomputeGradeUseCase,
    ) -> None:
        self._references = references
        self._standings = standings
        self._uow = uow
        self._recompute_grade = recompute_grade

    async def execute(self, worker_id: uuid.UUID, name: str, phone: str) -> WorkerReference:
        reference = await self._references.add(worker_id=worker_id, name=name, phone=phone)
        await self._standings.ensure(worker_id)
        await self._recompute_grade.execute(worker_id)
        await self._uow.commit()
        return reference


class ListMyReferencesUseCase:
    def __init__(self, references: WorkerReferenceRepository) -> None:
        self._references = references

    async def execute(
        self, worker_id: uuid.UUID, *, limit: int, offset: int
    ) -> Sequence[WorkerReference]:
        return await self._references.list_by_worker(worker_id, limit=limit, offset=offset)


class AddWorkPhotoUseCase:
    """Adds one photo of finished work to the worker's profile. The apps shrink
    photos before uploading; this enforces the size and count limits."""

    def __init__(
        self,
        photos: WorkerWorkPhotoRepository,
        media: MediaOwnershipRepository,
        vetting: WorkerVettingRepository,
        uow: UnitOfWork,
    ) -> None:
        self._photos = photos
        self._media = media
        self._vetting = vetting
        self._uow = uow

    async def execute(self, worker_id: uuid.UUID, photo_url: str) -> WorkerWorkPhoto:
        url = await require_owned_photo(self._media, worker_id, photo_url)
        media_id = uuid.UUID(url.removeprefix("/media/"))
        vetting = await self._vetting.get(worker_id)
        if vetting is not None and url in (vetting.id_photo_url, vetting.police_clearance_url):
            # ADR-010: identity documents are never shown to clients.
            raise ValidationConflictError("An identity document can't be used as a work photo")
        size = await self._media.size_bytes(media_id)
        if size is None or size >= MAX_WORK_PHOTO_BYTES:
            raise ValidationConflictError("Work photos must be smaller than 1 MB")

        await self._photos.lock_worker(worker_id)
        existing = await self._photos.list_by_worker(worker_id)
        for photo in existing:
            if photo.media_id == media_id:
                return photo  # a retried request, not a second photo
        if len(existing) >= MAX_WORK_PHOTOS:
            raise ConflictError(
                f"You can show up to {MAX_WORK_PHOTOS} photos. Remove one to add another."
            )
        added = await self._photos.add(worker_id=worker_id, media_id=media_id, created_at=utcnow())
        await self._uow.commit()
        return added


class ListMyWorkPhotosUseCase:
    def __init__(self, photos: WorkerWorkPhotoRepository) -> None:
        self._photos = photos

    async def execute(self, worker_id: uuid.UUID) -> Sequence[WorkerWorkPhoto]:
        return await self._photos.list_by_worker(worker_id)


class RemoveWorkPhotoUseCase:
    """Takes a photo off the profile; the upload goes back to being private."""

    def __init__(self, photos: WorkerWorkPhotoRepository, uow: UnitOfWork) -> None:
        self._photos = photos
        self._uow = uow

    async def execute(self, worker_id: uuid.UUID, photo_id: uuid.UUID) -> None:
        if not await self._photos.delete(photo_id, worker_id):
            raise NotFoundError("Photo not found")
        await self._uow.commit()


class VouchForWorkerUseCase:
    """A JOURNEYMAN+ worker vouches for another. Gates APPRENTICE ->
    JOURNEYMAN/EXPERT (ADR-005). Recomputes the *vouched-for* worker's
    grade, not the voucher's."""

    def __init__(
        self,
        persons: PersonRepository,
        standings: StandingRepository,
        vouches: WorkerVouchRepository,
        uow: UnitOfWork,
        recompute_grade: RecomputeGradeUseCase,
    ) -> None:
        self._persons = persons
        self._standings = standings
        self._vouches = vouches
        self._uow = uow
        self._recompute_grade = recompute_grade

    async def execute(self, *, voucher_id: uuid.UUID, target_worker_id: uuid.UUID) -> WorkerVouch:
        if target_worker_id == voucher_id:
            raise ValidationConflictError("Cannot vouch for yourself")

        target = await self._persons.get_by_id(target_worker_id)
        if target is None or not target.acts_as(RoleEnum.WORKER):
            raise ValidationConflictError("worker_id does not refer to a registered worker")

        voucher_standing = await self._standings.get(voucher_id)
        voucher_grade = (
            voucher_standing.grade
            if voucher_standing and voucher_standing.grade
            else GradeEnum.REGISTERED
        )
        if not meets_minimum_grade(voucher_grade, VOUCHER_MINIMUM_GRADE):
            raise ForbiddenError(
                f"Only {VOUCHER_MINIMUM_GRADE.value}+ workers may vouch for others"
            )

        try:
            vouch = await self._vouches.add(worker_id=target_worker_id, voucher_id=voucher_id)
        except IntegrityConflictError as exc:
            raise ConflictError("You have already vouched for this worker") from exc

        await self._recompute_grade.execute(target_worker_id)
        await self._uow.commit()
        return vouch

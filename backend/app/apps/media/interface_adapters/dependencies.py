from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.media.domain.services import OpenMediaUseCase, UploadMediaUseCase
from app.apps.media.infrastructure.repositories import SqlAlchemyMediaFileRepository
from app.apps.media.infrastructure.storage import LocalMediaStorage
from app.apps.workers.infrastructure.media_audience_adapter import WorkerMediaAudienceAdapter
from app.core.database import get_db_session
from app.core.unit_of_work import SqlAlchemyUnitOfWork, get_unit_of_work


def get_upload_media_use_case(
    db: AsyncSession = Depends(get_db_session),
    uow: SqlAlchemyUnitOfWork = Depends(get_unit_of_work),
) -> UploadMediaUseCase:
    return UploadMediaUseCase(SqlAlchemyMediaFileRepository(db), LocalMediaStorage(), uow)


def get_open_media_use_case(db: AsyncSession = Depends(get_db_session)) -> OpenMediaUseCase:
    return OpenMediaUseCase(
        SqlAlchemyMediaFileRepository(db), LocalMediaStorage(), WorkerMediaAudienceAdapter(db)
    )

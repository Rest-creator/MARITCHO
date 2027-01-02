from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.accounts.infrastructure.repositories import SqlAlchemyPersonRepository
from app.apps.accounts.interface_adapters.dependencies import get_person_repository
from app.apps.blocks.domain.services import (
    BlockPersonUseCase,
    ListBlockedPeopleUseCase,
    UnblockPersonUseCase,
)
from app.apps.blocks.infrastructure.repositories import SqlAlchemyBlockRepository
from app.apps.jobs.infrastructure.repositories import SqlAlchemyJobRepository
from app.core.database import get_db_session
from app.core.unit_of_work import SqlAlchemyUnitOfWork, get_unit_of_work


def get_block_repository(
    db: AsyncSession = Depends(get_db_session),
) -> SqlAlchemyBlockRepository:
    return SqlAlchemyBlockRepository(db)


def get_block_person_use_case(
    blocks: SqlAlchemyBlockRepository = Depends(get_block_repository),
    persons: SqlAlchemyPersonRepository = Depends(get_person_repository),
    db: AsyncSession = Depends(get_db_session),
    uow: SqlAlchemyUnitOfWork = Depends(get_unit_of_work),
) -> BlockPersonUseCase:
    return BlockPersonUseCase(blocks, persons, SqlAlchemyJobRepository(db), uow)


def get_unblock_person_use_case(
    blocks: SqlAlchemyBlockRepository = Depends(get_block_repository),
    uow: SqlAlchemyUnitOfWork = Depends(get_unit_of_work),
) -> UnblockPersonUseCase:
    return UnblockPersonUseCase(blocks, uow)


def get_list_blocked_people_use_case(
    blocks: SqlAlchemyBlockRepository = Depends(get_block_repository),
) -> ListBlockedPeopleUseCase:
    return ListBlockedPeopleUseCase(blocks)

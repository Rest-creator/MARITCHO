from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.admin.domain.services import (
    GetAnalyticsUseCase,
    GetUserUseCase,
    ListUsersUseCase,
    SetAccountFrozenUseCase,
)
from app.apps.admin.infrastructure.repositories import (
    SqlAlchemyAccountControlRepository,
    SqlAlchemyAnalyticsRepository,
    SqlAlchemyUserDirectoryRepository,
)
from app.core.database import get_db_session
from app.core.unit_of_work import SqlAlchemyUnitOfWork, get_unit_of_work


def get_analytics_use_case(db: AsyncSession = Depends(get_db_session)) -> GetAnalyticsUseCase:
    return GetAnalyticsUseCase(SqlAlchemyAnalyticsRepository(db))


def get_list_users_use_case(db: AsyncSession = Depends(get_db_session)) -> ListUsersUseCase:
    return ListUsersUseCase(SqlAlchemyUserDirectoryRepository(db))


def get_user_use_case(db: AsyncSession = Depends(get_db_session)) -> GetUserUseCase:
    return GetUserUseCase(SqlAlchemyUserDirectoryRepository(db))


def get_set_account_frozen_use_case(
    db: AsyncSession = Depends(get_db_session),
    uow: SqlAlchemyUnitOfWork = Depends(get_unit_of_work),
) -> SetAccountFrozenUseCase:
    return SetAccountFrozenUseCase(
        SqlAlchemyAccountControlRepository(db), SqlAlchemyUserDirectoryRepository(db), uow
    )

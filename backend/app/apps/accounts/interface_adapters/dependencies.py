"""Identity resolution and role-gating — imported by every other app's
router (`Depends(get_current_user)`, `Depends(RequireRole([...]))`).

This is the one deliberate exception to "apps don't import each other's
interface_adapters": every app legitimately depends on accounts for
identity, exactly like they depend on shared_kernel — see ADR-007.
"""

import jwt
from fastapi import Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.accounts.domain.deletion import DeleteAccountUseCase
from app.apps.accounts.domain.entities import FROZEN_ACCOUNT_MESSAGE, Person
from app.apps.accounts.domain.services import SignInUseCase, SignUpUseCase
from app.apps.accounts.infrastructure.activity_repository import SqlAlchemyActivityRepository
from app.apps.accounts.infrastructure.eraser import SqlAlchemyAccountEraser
from app.apps.accounts.infrastructure.repositories import SqlAlchemyPersonRepository
from app.apps.media.infrastructure.storage import LocalMediaStorage
from app.core.database import get_db_session
from app.core.security import decode_access_token, oauth2_scheme
from app.core.unit_of_work import SqlAlchemyUnitOfWork, get_unit_of_work
from app.shared_kernel.clock import utcnow
from app.shared_kernel.enums import RoleEnum


def get_person_repository(
    db: AsyncSession = Depends(get_db_session),
) -> SqlAlchemyPersonRepository:
    return SqlAlchemyPersonRepository(db)


def get_activity_repository(
    db: AsyncSession = Depends(get_db_session),
) -> SqlAlchemyActivityRepository:
    return SqlAlchemyActivityRepository(db)


def get_sign_up_use_case(
    persons: SqlAlchemyPersonRepository = Depends(get_person_repository),
    uow: SqlAlchemyUnitOfWork = Depends(get_unit_of_work),
) -> SignUpUseCase:
    return SignUpUseCase(persons, uow)


def get_sign_in_use_case(
    persons: SqlAlchemyPersonRepository = Depends(get_person_repository),
    activity: SqlAlchemyActivityRepository = Depends(get_activity_repository),
) -> SignInUseCase:
    return SignInUseCase(persons, activity)


def get_delete_account_use_case(
    db: AsyncSession = Depends(get_db_session),
    uow: SqlAlchemyUnitOfWork = Depends(get_unit_of_work),
) -> DeleteAccountUseCase:
    return DeleteAccountUseCase(SqlAlchemyAccountEraser(db), LocalMediaStorage(), uow)


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    persons: SqlAlchemyPersonRepository = Depends(get_person_repository),
    activity: SqlAlchemyActivityRepository = Depends(get_activity_repository),
) -> Person:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_access_token(token)
    except jwt.PyJWTError as exc:
        raise credentials_exception from exc

    phone = payload.get("sub")
    if not isinstance(phone, str):
        raise credentials_exception

    person = await persons.get_by_phone(phone)
    if person is None or not person.accepts_token_from(payload.get("iat")):
        raise credentials_exception
    if person.is_frozen:
        # 401, not 403: the apps answer it by signing the person out, so a freeze
        # takes effect on their next request rather than when the token expires.
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=FROZEN_ACCOUNT_MESSAGE,
            headers={"WWW-Authenticate": "Bearer"},
        )
    await activity.record_visit(person.id, utcnow())
    return person


class RequireRole:
    def __init__(self, allowed_roles: list[RoleEnum]) -> None:
        self.allowed_roles = allowed_roles

    def __call__(self, current_user: Person = Depends(get_current_user)) -> Person:
        # Capability, not active mode: an account that both hires and finds
        # work may use either side's endpoints without switching first.
        if not current_user.acts_as(*self.allowed_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Operation not permitted for this role.",
            )
        return current_user

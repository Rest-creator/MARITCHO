import uuid
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.accounts.domain.entities import Person
from app.apps.accounts.infrastructure.models import (
    PersonModel,
)
from app.apps.accounts.infrastructure.repositories import person_from_model
from app.apps.admin.domain.entities import (
    AccountActionEnum,
)
from app.apps.admin.domain.repositories import (
    AccountControlRepository,
)
from app.apps.admin.infrastructure.models import AccountActionModel


class SqlAlchemyAccountControlRepository(AccountControlRepository):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def get_for_update(self, user_id: uuid.UUID) -> Person | None:
        model = await self._db.scalar(
            select(PersonModel)
            .where(PersonModel.id == user_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return person_from_model(model) if model else None

    async def set_frozen(self, user_id: uuid.UUID, frozen_at: datetime | None) -> None:
        await self._db.execute(
            update(PersonModel).where(PersonModel.id == user_id).values(frozen_at=frozen_at)
        )

    async def record_action(
        self,
        *,
        person_id: uuid.UUID,
        actor_id: uuid.UUID,
        action: AccountActionEnum,
        reason: str,
        created_at: datetime,
    ) -> None:
        self._db.add(
            AccountActionModel(
                person_id=person_id,
                actor_id=actor_id,
                action=action,
                reason=reason,
                created_at=created_at,
            )
        )
        await self._db.flush()

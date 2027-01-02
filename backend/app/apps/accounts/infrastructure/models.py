import uuid
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    ColumnElement,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    or_,
)
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.shared_kernel.enums import RoleEnum


class PersonModel(Base):
    __tablename__ = "persons"
    __table_args__ = (Index("ix_persons_roles", "roles", postgresql_using="gin"),)
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    phone: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    # Active mode: drives navigation and which side shared screens act as.
    role: Mapped[RoleEnum] = mapped_column(Enum(RoleEnum), nullable=False)
    # Capabilities this account has unlocked (role values). One account can
    # hire and find work; switching modes never removes the other side.
    roles: Mapped[list[str]] = mapped_column(
        ARRAY(String(16)), nullable=False, default=list, server_default="{}"
    )
    # See docs/architecture/database_schema_design.md §2.8: this asymmetry
    # (guarantor_id is a proper FK, next_of_kin_phone is a bare string) is
    # intentional — a guarantor is expected to be a registered person, a
    # next of kin is expected to often not be. Both columns are currently
    # dormant (no endpoint reads/writes either).
    next_of_kin_phone: Mapped[str | None] = mapped_column(String(20))
    guarantor_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("persons.id"), index=True
    )
    created_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow
    )
    display_name: Mapped[str | None] = mapped_column(String(100))
    is_available: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    travel_km: Mapped[int] = mapped_column(Integer, nullable=False, default=50)
    home_suburb: Mapped[str | None] = mapped_column(String(100), ForeignKey("suburbs.name"))
    password_hash: Mapped[str | None] = mapped_column(String(255))
    # Written only by the admin app (ADR-014); why and by whom is in account_actions.
    frozen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # The person deleted the account (ADR-018). The row stays for shared records.
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


def person_can_act_as(role: RoleEnum) -> ColumnElement[bool]:
    """SQL filter: the person has `role` as a capability (any active mode)."""
    return or_(
        PersonModel.role == role,
        PersonModel.roles.any(role.value),  # type: ignore[arg-type]  # ARRAY.any() takes a scalar; mypy's PropComparator stub doesn't know that overload
    )


class ActivityDayModel(Base):
    """One row per person per Zimbabwean day they used Maritcho (ADR-014)."""

    __tablename__ = "activity_days"
    person_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("persons.id"), primary_key=True
    )
    day: Mapped[date] = mapped_column(Date, primary_key=True, index=True)
    logins: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

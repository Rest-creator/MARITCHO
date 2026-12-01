from decimal import Decimal

from sqlalchemy import Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class SuburbModel(Base):
    __tablename__ = "suburbs"
    name: Mapped[str] = mapped_column(String(100), primary_key=True)
    latitude: Mapped[Decimal] = mapped_column(Numeric(9, 6), nullable=False)
    longitude: Mapped[Decimal] = mapped_column(Numeric(9, 6), nullable=False)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    province: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)

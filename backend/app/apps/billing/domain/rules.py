import calendar
from datetime import datetime, time
from decimal import ROUND_HALF_UP, Decimal

from app.apps.billing.domain.entities import BillingSettings
from app.shared_kernel.clock import LOCAL_TZ

_CENT = Decimal("0.01")


def commission_on(price: Decimal, percent: Decimal) -> Decimal:
    return (price * percent / 100).quantize(_CENT, rounding=ROUND_HALF_UP)


def is_blocked(owed: Decimal, settings: BillingSettings) -> bool:
    """Owing this much stops new work. Work already booked carries on."""
    return settings.is_live and owed >= settings.owing_limit


def add_months(start: datetime, months: int) -> datetime:
    """The same day and time months later; 31 January + 1 is the end of February."""
    index = start.month - 1 + months
    year, month = start.year + index // 12, index % 12 + 1
    day = min(start.day, calendar.monthrange(year, month)[1])
    return start.replace(year=year, month=month, day=day)


def month_bounds(year: int, month: int) -> tuple[datetime, datetime]:
    """A calendar month in Zimbabwe: from its first moment up to the next one's."""
    start = datetime.combine(datetime(year, month, 1).date(), time.min, tzinfo=LOCAL_TZ)
    return start, add_months(start, 1)

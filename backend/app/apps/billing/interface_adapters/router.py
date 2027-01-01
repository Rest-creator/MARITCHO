"""What a person owes Maritcho and what Premium gives them (ADR-017)."""

from collections.abc import Sequence

from fastapi import APIRouter, Depends, Query
from opentelemetry import trace

from app.apps.accounts.domain.entities import Person
from app.apps.accounts.interface_adapters.dependencies import RequireRole, get_current_user
from app.apps.billing.domain.entities import CommissionEntry, SpendingLine
from app.apps.billing.domain.services import (
    GetMyBillingUseCase,
    GetSpendingReportUseCase,
    ListMyCommissionUseCase,
)
from app.apps.billing.interface_adapters.dependencies import (
    get_list_my_commission_use_case,
    get_my_billing_use_case,
    get_spending_report_use_case,
)
from app.apps.billing.interface_adapters.schemas import (
    MyBillingOut,
    MyCommissionEntryOut,
    SpendingLineOut,
)
from app.core.pagination import Pagination, pagination_params
from app.shared_kernel.enums import RoleEnum

router = APIRouter(prefix="/billing", tags=["billing"])
tracer = trace.get_tracer(__name__)


@router.get("/me", response_model=MyBillingOut)
async def read_my_billing(
    current_user: Person = Depends(get_current_user),
    use_case: GetMyBillingUseCase = Depends(get_my_billing_use_case),
) -> MyBillingOut:
    with tracer.start_as_current_span("billing.read_mine"):
        return MyBillingOut.of(await use_case.execute(current_user.id))


@router.get("/commission", response_model=list[MyCommissionEntryOut])
async def list_my_commission(
    current_user: Person = Depends(get_current_user),
    pagination: Pagination = Depends(pagination_params),
    use_case: ListMyCommissionUseCase = Depends(get_list_my_commission_use_case),
) -> Sequence[CommissionEntry]:
    """Every charge and payment, newest first."""
    with tracer.start_as_current_span("billing.list_my_commission"):
        return await use_case.execute(
            current_user.id, limit=pagination.limit, offset=pagination.offset
        )


@router.get("/spending", response_model=list[SpendingLineOut])
async def read_spending(
    month: str = Query(pattern=r"^20\d{2}-(0[1-9]|1[0-2])$", description="Like 2027-01"),
    current_user: Person = Depends(RequireRole([RoleEnum.BUYER])),
    use_case: GetSpendingReportUseCase = Depends(get_spending_report_use_case),
) -> Sequence[SpendingLine]:
    """Finished jobs and agreed prices in a month. Part of Premium."""
    with tracer.start_as_current_span("billing.read_spending") as span:
        span.set_attribute("billing.month", month)
        year, number = month.split("-")
        return await use_case.execute(current_user.id, int(year), int(number))

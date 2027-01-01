"""Staff side of commission and Premium (ADR-017). OPS only."""

import uuid

from fastapi import APIRouter, Depends, status
from opentelemetry import trace

from app.apps.accounts.domain.entities import Person
from app.apps.accounts.interface_adapters.dependencies import RequireRole
from app.apps.billing.domain.entities import (
    BillingOverview,
    BillingSettings,
    CommissionKindEnum,
    PersonBilling,
    PremiumPeriod,
)
from app.apps.billing.domain.services import (
    AddPremiumUseCase,
    CancelPremiumUseCase,
    GetBillingOverviewUseCase,
    GetBillingSettingsUseCase,
    GetPersonBillingUseCase,
    RecordCommissionUseCase,
    SaveBillingSettingsUseCase,
)
from app.apps.billing.interface_adapters.dependencies import (
    get_add_premium_use_case,
    get_billing_overview_use_case,
    get_billing_settings_use_case,
    get_cancel_premium_use_case,
    get_person_billing_use_case,
    get_record_commission_use_case,
    get_save_billing_settings_use_case,
)
from app.apps.billing.interface_adapters.schemas import (
    BillingOverviewOut,
    BillingSettingsIn,
    BillingSettingsOut,
    CommissionRecordCreate,
    PersonBillingOut,
    PremiumCreate,
    PremiumPeriodOut,
)
from app.core.telemetry import logger
from app.shared_kernel.enums import RoleEnum

router = APIRouter(prefix="/ops/billing", tags=["ops"])
tracer = trace.get_tracer(__name__)
require_staff = RequireRole([RoleEnum.OPS])


def _audit(event: str, staff: Person, **details: str) -> None:
    logger.info(
        f"{event} by staff_id={staff.id}",
        extra={"audit": {"event": event, "actor_id": str(staff.id), **details}},
    )


@router.get("", response_model=BillingOverviewOut)
async def read_billing_overview(
    current_user: Person = Depends(require_staff),
    use_case: GetBillingOverviewUseCase = Depends(get_billing_overview_use_case),
) -> BillingOverview:
    """Money in over the last 30 days, and who owes, most first."""
    with tracer.start_as_current_span("ops.billing.overview"):
        return await use_case.execute()


@router.get("/settings", response_model=BillingSettingsOut)
async def read_billing_settings(
    current_user: Person = Depends(require_staff),
    use_case: GetBillingSettingsUseCase = Depends(get_billing_settings_use_case),
) -> BillingSettings:
    with tracer.start_as_current_span("ops.billing.read_settings"):
        return await use_case.execute()


@router.put("/settings", response_model=BillingSettingsOut)
async def save_billing_settings(
    payload: BillingSettingsIn,
    current_user: Person = Depends(require_staff),
    use_case: SaveBillingSettingsUseCase = Depends(get_save_billing_settings_use_case),
) -> BillingSettings:
    """Saving a number to pay starts charging. Work already hired keeps its rate."""
    with tracer.start_as_current_span("ops.billing.save_settings"):
        settings = await use_case.execute(payload.to_entity(), staff_id=current_user.id)
        _audit(
            "billing_settings_changed",
            current_user,
            commission_percent=str(settings.commission_percent),
            premium_price=str(settings.premium_price),
        )
        return settings


@router.get("/people/{person_id}", response_model=PersonBillingOut)
async def read_person_billing(
    person_id: uuid.UUID,
    current_user: Person = Depends(require_staff),
    use_case: GetPersonBillingUseCase = Depends(get_person_billing_use_case),
) -> PersonBilling:
    with tracer.start_as_current_span("ops.billing.read_person") as span:
        span.set_attribute("person.id", str(person_id))
        return await use_case.execute(person_id)


@router.post("/people/{person_id}/commission", status_code=status.HTTP_204_NO_CONTENT)
async def record_commission(
    person_id: uuid.UUID,
    payload: CommissionRecordCreate,
    current_user: Person = Depends(require_staff),
    use_case: RecordCommissionUseCase = Depends(get_record_commission_use_case),
) -> None:
    """Write down a payment, take some off, or add some back."""
    with tracer.start_as_current_span("ops.billing.record_commission") as span:
        span.set_attribute("commission.kind", payload.kind)
        await use_case.execute(
            person_id=person_id,
            staff_id=current_user.id,
            kind=CommissionKindEnum(payload.kind),
            amount=payload.amount,
            note=payload.note,
        )
        _audit(
            "commission_recorded",
            current_user,
            person_id=str(person_id),
            kind=payload.kind,
            amount=str(payload.amount),
        )


@router.post(
    "/people/{person_id}/premium",
    response_model=PremiumPeriodOut,
    status_code=status.HTTP_201_CREATED,
)
async def add_premium(
    person_id: uuid.UUID,
    payload: PremiumCreate,
    current_user: Person = Depends(require_staff),
    use_case: AddPremiumUseCase = Depends(get_add_premium_use_case),
) -> PremiumPeriod:
    """Switch Premium on, or extend it, after a payment arrives."""
    with tracer.start_as_current_span("ops.billing.add_premium") as span:
        span.set_attribute("premium.months", payload.months)
        period = await use_case.execute(
            person_id=person_id,
            staff_id=current_user.id,
            months=payload.months,
            reference=payload.reference,
        )
        _audit("premium_added", current_user, person_id=str(person_id), months=str(payload.months))
        return period


@router.post("/premium/{period_id}/cancel", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_premium(
    period_id: uuid.UUID,
    current_user: Person = Depends(require_staff),
    use_case: CancelPremiumUseCase = Depends(get_cancel_premium_use_case),
) -> None:
    with tracer.start_as_current_span("ops.billing.cancel_premium"):
        await use_case.execute(period_id, staff_id=current_user.id)
        _audit("premium_cancelled", current_user, period_id=str(period_id))

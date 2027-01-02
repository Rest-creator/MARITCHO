"""Staff side of payments: gateway settings. OPS only."""

from fastapi import APIRouter, Depends

from app.apps.accounts.domain.entities import Person
from app.apps.accounts.interface_adapters.dependencies import RequireRole
from app.apps.payments.domain.entities import ECOCASH_PROVIDER, PaymentGatewayConfig
from app.apps.payments.domain.services import (
    GetGatewayConfigUseCase,
    SetGatewayConfigUseCase,
)
from app.apps.payments.interface_adapters.dependencies import (
    get_gateway_config_use_case,
    get_set_gateway_config_use_case,
)
from app.apps.payments.interface_adapters.schemas import (
    EcoCashConfigOut,
    EcoCashConfigUpdate,
)
from app.shared_kernel.enums import RoleEnum

router = APIRouter(prefix="/admin/payment-gateways", tags=["payment-gateways"])


def _config_out(config: PaymentGatewayConfig) -> EcoCashConfigOut:
    return EcoCashConfigOut(
        provider=config.provider,
        merchant_code=config.merchant_code,
        base_url=config.base_url,
        is_sandbox=config.is_sandbox,
        api_key_configured=bool(config.api_key),
        updated_at=config.updated_at,
    )


@router.get("/ecocash", response_model=EcoCashConfigOut)
async def get_ecocash_config(
    current_user: Person = Depends(RequireRole([RoleEnum.OPS])),
    use_case: GetGatewayConfigUseCase = Depends(get_gateway_config_use_case),
) -> EcoCashConfigOut:
    config = await use_case.execute(ECOCASH_PROVIDER)
    return _config_out(config)


@router.put("/ecocash", response_model=EcoCashConfigOut)
async def set_ecocash_config(
    payload: EcoCashConfigUpdate,
    current_user: Person = Depends(RequireRole([RoleEnum.OPS])),
    use_case: SetGatewayConfigUseCase = Depends(get_set_gateway_config_use_case),
) -> EcoCashConfigOut:
    """Set (or replace) the EcoCash merchant credentials, OPS-only.

    Entered from the admin side at runtime, not via env vars, per the
    product decision behind ADR-002 — credentials can be added/rotated
    without a redeploy.
    """
    config = await use_case.execute(
        provider=ECOCASH_PROVIDER,
        merchant_code=payload.merchant_code,
        api_key=payload.api_key,
        base_url=payload.base_url,
        is_sandbox=payload.is_sandbox,
    )
    return _config_out(config)

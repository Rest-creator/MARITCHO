import json

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status

from app.apps.payments.domain.services import (
    RecordWebhookCallbackUseCase,
)
from app.apps.payments.infrastructure.ecocash_gateway import EcoCashGateway
from app.apps.payments.interface_adapters.dependencies import (
    get_ecocash_gateway,
    get_record_webhook_callback_use_case,
)
from app.apps.payments.interface_adapters.schemas import (
    EcoCashWebhookPayload,
)

router = APIRouter(tags=["payment-gateways"])


@router.post("/webhooks/ecocash", status_code=status.HTTP_204_NO_CONTENT)
async def receive_ecocash_webhook(
    payload: EcoCashWebhookPayload,
    request: Request,
    authorization: str | None = Header(default=None),
    gateway: EcoCashGateway = Depends(get_ecocash_gateway),
    use_case: RecordWebhookCallbackUseCase = Depends(get_record_webhook_callback_use_case),
) -> None:
    """Receive an EcoCash payment-confirmation callback.

    Logged as a raw, append-only audit record (EcoCashCallbackLog) keyed
    by external_reference — deliberately not reconciled back into the
    immutable ledger tables. See ecocash_gateway.py's module docstring for
    what's genuinely verified here versus assumed.
    """
    if not await gateway.verify_webhook_auth(authorization):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid webhook auth")

    raw_body = await request.body()
    raw_payload = raw_body.decode("utf-8", errors="replace") or json.dumps(payload.model_dump())
    await use_case.execute(reference=payload.reference, raw_payload=raw_payload)

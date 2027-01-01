"""ADR-016: the currency on a booking only says how the two people agreed to pay
each other. Maritcho collects nothing, whichever one they pick."""

import pytest

from app.apps.payments.infrastructure.ecocash_gateway import EcoCashGateway
from app.shared_kernel.enums import TradeEnum
from tests.conftest import auth_headers

JOB_PAYLOAD = {
    "trade": "PLUMBING",
    "suburb": "Nkulumane",
    "address": "12 Fife Street, Nkulumane",
    "problem_description": "Leaking geyser in the bathroom, water on the floor.",
}


async def _create_matched_job(client, buyer, worker_factory):
    worker = await worker_factory(TradeEnum.PLUMBING, "Nkulumane")
    create_response = await client.post(
        "/jobs/request", json=JOB_PAYLOAD, headers=auth_headers(buyer)
    )
    job = create_response.json()
    await client.get(f"/jobs/{job['id']}/matches", headers=auth_headers(buyer))
    return job, worker


@pytest.mark.parametrize(("body", "currency"), [({}, "USD"), ({"currency": "ECOCASH"}, "ECOCASH")])
async def test_booking_records_how_they_pay_and_collects_nothing(
    client, buyer, worker_factory, monkeypatch, body, currency
):
    async def _fail_if_called(self, **kwargs):
        raise AssertionError("Maritcho must not collect money")

    monkeypatch.setattr(EcoCashGateway, "initiate_collection", _fail_if_called)
    job, worker = await _create_matched_job(client, buyer, worker_factory)

    response = await client.post(
        f"/jobs/{job['id']}/book",
        json={"worker_id": str(worker.id), **body},
        headers=auth_headers(buyer),
    )

    assert response.status_code == 200
    assert response.json()["currency"] == currency
    ledger = await client.get(f"/jobs/{job['id']}/ledger", headers=auth_headers(buyer))
    assert ledger.json() == []

"""ADR-017: workers pay commission on finished work, employers can buy Premium."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest

from app.apps.billing.domain.rules import add_months, commission_on, month_bounds
from app.apps.workers.infrastructure.models import WorkerVettingModel
from app.shared_kernel.clock import LOCAL_TZ, utcnow
from app.shared_kernel.enums import TradeEnum, VerificationStatusEnum
from tests.conftest import auth_headers
from tests.test_crew_orders import _create_crew, _create_matched_order
from tests.test_reviews import _completed_job

SETTINGS = {
    "commission_percent": "10",
    "owing_limit": "20",
    "premium_price": "10",
    "pay_to_phone": "+263770000009",
    "pay_to_name": "Maritcho",
}
JOB = {
    "trade": "PLUMBING",
    "suburb": "Hillside",
    "address": "14 Harrow Rd",
    "problem_description": "Leaking tap",
}


async def _settings(client, ops_user, **changes):
    return await client.put(
        "/ops/billing/settings", json={**SETTINGS, **changes}, headers=auth_headers(ops_user)
    )


@pytest.fixture
async def live(client, ops_user):
    response = await _settings(client, ops_user)
    assert response.status_code == 200, response.text


async def _me(client, person):
    return (await client.get("/billing/me", headers=auth_headers(person))).json()


async def _record(client, ops_user, person, kind, amount, note):
    return await client.post(
        f"/ops/billing/people/{person.id}/commission",
        json={"kind": kind, "amount": amount, "note": note},
        headers=auth_headers(ops_user),
    )


async def _premium(client, ops_user, person, reference="MP1", months=1):
    response = await client.post(
        f"/ops/billing/people/{person.id}/premium",
        json={"months": months, "reference": reference},
        headers=auth_headers(ops_user),
    )
    return response


async def _post(client, buyer, **changes):
    return await client.post("/jobs/request", json={**JOB, **changes}, headers=auth_headers(buyer))


def test_the_sums():
    assert commission_on(Decimal("33.35"), Decimal("10.00")) == Decimal("3.34")
    end_of_january = datetime(2027, 1, 31, 9, tzinfo=UTC)
    assert add_months(end_of_january, 1).date() == date(2027, 2, 28)
    assert add_months(end_of_january, 12).date() == date(2028, 1, 31)
    start, end = month_bounds(2026, 12)
    assert (start.isoformat(), end.isoformat()) == (
        "2026-12-01T00:00:00+02:00",
        "2027-01-01T00:00:00+02:00",
    )


async def test_nothing_is_charged_until_there_is_a_number_to_pay(client, buyer, worker_factory):
    worker = await worker_factory(TradeEnum.PLUMBING, "Hillside")
    await _completed_job(client, buyer, worker)
    mine = await _me(client, worker)
    assert mine["is_live"] is False
    assert mine["owed"] == "0.00"
    # Premium features stay open to everyone until Premium is sold.
    assert (await _post(client, buyer, required_check="ID")).status_code == 201


async def test_a_finished_job_is_charged_and_too_much_owed_stops_new_work(
    client, buyer, ops_user, worker_factory, live
):
    worker = await worker_factory(TradeEnum.PLUMBING, "Hillside")
    staff = auth_headers(ops_user)
    first = await _completed_job(client, buyer, worker)
    mine = await _me(client, worker)
    assert (mine["owed"], mine["is_blocked"]) == ("4.00", False)
    [line] = (await client.get("/billing/commission", headers=auth_headers(worker))).json()
    assert (line["job_id"], line["price"], line["percent"]) == (first, "40.00", "10.00")

    open_job = (await _post(client, buyer)).json()["id"]
    offer = {"quoted_amount": "30.00"}
    offers_url = f"/jobs/{open_job}/offers"
    sent = await client.post(offers_url, json=offer, headers=auth_headers(worker))
    assert sent.status_code in (200, 201), sent.text

    # Owing the limit exactly is already too much.
    assert (await _record(client, ops_user, worker, "CORRECTION", "16", "typo")).status_code == 204
    assert (await _me(client, worker))["is_blocked"] is True
    blocked = await client.post(offers_url, json=offer, headers=auth_headers(worker))
    assert blocked.status_code == 409
    assert "commission" in blocked.json()["detail"]
    found = await client.get(f"/jobs/{open_job}/matches", headers=auth_headers(buyer))
    assert found.json() == []
    refused = await client.post(
        f"/jobs/{open_job}/book", json={"worker_id": str(worker.id)}, headers=auth_headers(buyer)
    )
    assert refused.status_code == 409
    assert "commission" not in refused.json()["detail"]

    overview = (await client.get("/ops/billing", headers=staff)).json()
    assert overview["owed_total"] == "20.00"
    assert [(row["phone"], row["is_blocked"]) for row in overview["owing"]] == [
        (worker.phone, True)
    ]

    assert (await _record(client, ops_user, worker, "PAYMENT", "20", "mp27.a1")).status_code == 204
    again = await _record(client, ops_user, worker, "PAYMENT", "20", "MP27.A1")
    assert again.status_code == 409
    assert (await _me(client, worker))["owed"] == "0.00"
    found = await client.get(f"/jobs/{open_job}/matches", headers=auth_headers(buyer))
    assert [row["worker_id"] for row in found.json()] == [str(worker.id)]
    overview = (await client.get("/ops/billing", headers=staff)).json()
    assert (overview["commission_paid"], overview["owing"]) == ("20.00", [])


async def test_a_job_keeps_the_rate_it_was_hired_at(client, buyer, ops_user, worker_factory, live):
    worker = await worker_factory(TradeEnum.PLUMBING, "Hillside")
    job_id = (await _post(client, buyer)).json()["id"]
    url = f"/jobs/{job_id}"
    await client.get(f"{url}/matches", headers=auth_headers(buyer))
    booked = await client.post(
        f"{url}/book", json={"worker_id": str(worker.id)}, headers=auth_headers(buyer)
    )
    assert booked.json()["commission_percent"] == "10.00"
    assert (await _settings(client, ops_user, commission_percent="25")).status_code == 200
    price = {"labor_amount": "80.00", "materials_amount": "20.00"}
    await client.post(f"{url}/quote", json=price, headers=auth_headers(worker))
    done = await client.post(
        f"{url}/complete", json={"what_was_done": "Fixed"}, headers=auth_headers(buyer)
    )
    assert done.status_code == 200
    assert (await _me(client, worker))["owed"] == "10.00"


async def test_staff_can_waive_but_not_invent_a_charge_or_charge_an_employer(
    client, buyer, ops_user, worker_factory, live
):
    worker = await worker_factory(TradeEnum.PLUMBING, "Hillside")
    await _completed_job(client, buyer, worker)
    waived = await _record(client, ops_user, worker, "WAIVER", "4", "Client never paid")
    assert waived.status_code == 204
    assert (await _me(client, worker))["owed"] == "0.00"
    lines = (await client.get("/billing/commission", headers=auth_headers(worker))).json()
    assert [line["kind"] for line in lines] == ["WAIVER", "CHARGE"]
    assert all("note" not in line for line in lines)
    assert (await _record(client, ops_user, worker, "CHARGE", "4", "why")).status_code == 422
    assert (await _record(client, ops_user, buyer, "PAYMENT", "4", "X1Y")).status_code == 422
    assert (await _record(client, ops_user, worker, "PAYMENT", "-4", "X1Y")).status_code == 422


async def test_booking_a_crew_needs_premium_and_charges_the_leader(
    client, buyer, aggregator, ops_user, worker_factory, live
):
    crew, _workers = await _create_crew(client, aggregator, worker_factory, count=2)
    order = await _create_matched_order(client, buyer)
    url = f"/crew-orders/{order['id']}"
    book = {"crew_id": crew["id"]}
    refused = await client.post(f"{url}/book", json=book, headers=auth_headers(buyer))
    assert refused.status_code == 403
    assert "Premium" in refused.json()["detail"]

    assert (await _premium(client, ops_user, buyer)).status_code == 201
    for person, action, body in (
        (buyer, "book", book),
        (aggregator, "quote", {"labor_amount": "90.00", "materials_amount": "10.00"}),
        (buyer, "complete", {"what_was_done": "Wall built"}),
    ):
        response = await client.post(f"{url}/{action}", json=body, headers=auth_headers(person))
        assert response.status_code == 200, response.text
    assert (await _me(client, aggregator))["owed"] == "10.00"

    month = datetime.now(LOCAL_TZ).strftime("%Y-%m")
    report = await client.get(f"/billing/spending?month={month}", headers=auth_headers(buyer))
    [line] = report.json()
    assert (line["is_crew"], line["total_amount"]) == (True, "100.00")


async def test_premium_runs_on_stops_and_can_be_undone(client, buyer, worker, ops_user, live):
    staff = auth_headers(ops_user)
    assert (await _me(client, buyer))["premium_until"] is None
    first = (await _premium(client, ops_user, buyer, "MP1")).json()
    second = (await _premium(client, ops_user, buyer, "MP2", months=2)).json()
    assert second["starts_at"] == first["ends_at"]
    assert second["amount"] == "20.00"
    assert (await _me(client, buyer))["premium_until"] == second["ends_at"]
    assert (await _premium(client, ops_user, buyer, "mp2")).status_code == 409
    assert (await _premium(client, ops_user, worker, "MP3")).status_code == 422

    cancel = f"/ops/billing/premium/{first['id']}/cancel"
    assert (await client.post(cancel, headers=staff)).status_code == 204
    assert (await client.post(cancel, headers=staff)).status_code == 409
    # The second month was paid for later days, so today has none.
    assert (await _me(client, buyer))["premium_until"] is None
    overview = (await client.get("/ops/billing", headers=staff)).json()
    assert (overview["premium_people"], overview["premium_paid"]) == (0, "20.00")


async def test_premium_jobs_come_first(client, buyer, other_buyer, ops_user, worker_factory, live):
    worker = await worker_factory(TradeEnum.PLUMBING, "Hillside")
    assert (await _premium(client, ops_user, buyer)).status_code == 201
    paid = (await _post(client, buyer)).json()["id"]
    urgent = (await _post(client, other_buyer, needed_by="TODAY")).json()["id"]
    rows = (await client.get("/jobs/open", headers=auth_headers(worker))).json()
    assert [(row["job_id"], row["is_premium"]) for row in rows] == [(paid, True), (urgent, False)]


async def test_a_premium_job_can_ask_for_checked_workers(
    client, db_session, buyer, ops_user, worker_factory, live
):
    checked = await worker_factory(TradeEnum.PLUMBING, "Hillside")
    plain = await worker_factory(TradeEnum.PLUMBING, "Hillside")
    db_session.add(
        WorkerVettingModel(
            worker_id=checked.id,
            id_status=VerificationStatusEnum.VERIFIED,
            police_clearance_status=VerificationStatusEnum.VERIFIED,
            police_clearance_expires_on=utcnow().date() - timedelta(days=1),
        )
    )
    await db_session.commit()

    assert (await _post(client, buyer, required_check="ID")).status_code == 403
    ordinary = (await _post(client, buyer)).json()["id"]
    change = {"required_check": "ID"}
    edit = await client.patch(f"/jobs/{ordinary}", json=change, headers=auth_headers(buyer))
    assert edit.status_code == 403

    assert (await _premium(client, ops_user, buyer)).status_code == 201
    job_id = (await _post(client, buyer, required_check="ID")).json()["id"]
    url = f"/jobs/{job_id}"

    async def sees(person):
        rows = (await client.get("/jobs/open", headers=auth_headers(person))).json()
        return job_id in [row["job_id"] for row in rows]

    assert await sees(checked) is True
    assert await sees(plain) is False
    why = (await client.get(f"{url}/eligibility", headers=auth_headers(plain))).json()
    assert why["is_eligible"] is False
    assert "ID" in why["reason"]
    assert why["missing_check"] == "ID"
    offer = {"quoted_amount": "30.00"}
    refused = await client.post(f"{url}/offers", json=offer, headers=auth_headers(plain))
    assert refused.status_code == 422
    found = (await client.get(f"{url}/matches", headers=auth_headers(buyer))).json()
    assert [row["worker_id"] for row in found] == [str(checked.id)]
    book = {"worker_id": str(plain.id)}
    assert (
        await client.post(f"{url}/book", json=book, headers=auth_headers(buyer))
    ).status_code == 422

    # An expired clearance doesn't count.
    change = {"required_check": "POLICE"}
    edit = await client.patch(url, json=change, headers=auth_headers(buyer))
    assert edit.json()["required_check"] == "POLICE"
    assert await sees(checked) is False


async def test_the_spending_report_is_premium_and_only_your_own(
    client, buyer, other_buyer, ops_user, worker_factory, live
):
    worker = await worker_factory(TradeEnum.PLUMBING, "Hillside")
    await _completed_job(client, buyer, worker)
    month = datetime.now(LOCAL_TZ).strftime("%Y-%m")
    url = f"/billing/spending?month={month}"
    assert (await client.get(url, headers=auth_headers(buyer))).status_code == 403
    for number, person in enumerate((buyer, other_buyer)):
        assert (await _premium(client, ops_user, person, f"MP{number}")).status_code == 201
    [line] = (await client.get(url, headers=auth_headers(buyer))).json()
    assert (line["trade"], line["total_amount"], line["is_crew"]) == ("PLUMBING", "40.00", False)
    assert (await client.get(url, headers=auth_headers(other_buyer))).json() == []
    old = await client.get("/billing/spending?month=2020-01", headers=auth_headers(buyer))
    assert old.json() == []
    bad = await client.get("/billing/spending?month=2027-13", headers=auth_headers(buyer))
    assert bad.status_code == 422


async def test_settings_are_checked_and_the_number_cannot_be_removed(client, ops_user, live):
    assert (await _settings(client, ops_user, pay_to_phone="0771")).status_code == 422
    assert (await _settings(client, ops_user, commission_percent="80")).status_code == 422
    assert (await _settings(client, ops_user, pay_to_phone=None)).status_code == 422
    changed = await _settings(client, ops_user, premium_price="12.50")
    assert changed.json()["premium_price"] == "12.50"

"""Reporting a leader who declined (ADR-016), and work staff end (ADR-014)."""

import uuid

import pytest

from app.shared_kernel.enums import TradeEnum
from tests.conftest import auth_headers
from tests.test_billing import _me, _post, _settings
from tests.test_crew_orders import _create_crew, _create_matched_order

NOTE = {"note": "Client is frozen and can't sign off"}


async def _book_crew(client, buyer, order_id, crew_id):
    reply = await client.post(
        f"/crew-orders/{order_id}/book", json={"crew_id": crew_id}, headers=auth_headers(buyer)
    )
    assert reply.status_code == 200, reply.text


async def _booked_crew(client, buyer, lead, worker_factory):
    crew, workers = await _create_crew(client, lead, worker_factory, 2)
    url = f"/crew-orders/{(await _create_matched_order(client, buyer))['id']}"
    await _book_crew(client, buyer, url.split("/")[-1], crew["id"])
    return url, workers


async def _job_in_progress(client, buyer, worker):
    url = f"/jobs/{(await _post(client, buyer)).json()['id']}"
    await client.get(f"{url}/matches", headers=auth_headers(buyer))
    booked = await client.post(
        f"{url}/book", json={"worker_id": str(worker.id)}, headers=auth_headers(buyer)
    )
    assert booked.status_code == 200
    price = {"labor_amount": "50", "materials_amount": "0"}
    quoted = await client.post(f"{url}/quote", json=price, headers=auth_headers(worker))
    assert quoted.status_code == 200
    return url


async def _close(client, staff, url):
    return await client.post(f"/ops{url}/close", json=NOTE, headers=auth_headers(staff))


async def test_a_leader_who_declines_can_still_be_reported(
    client, buyer, aggregator, ops_user, worker_factory
):
    url, _ = await _booked_crew(client, buyer, aggregator, worker_factory)
    declined = await client.post(f"{url}/decline", headers=auth_headers(aggregator))
    assert declined.status_code == 204

    detail = (await client.get(url, headers=auth_headers(buyer))).json()
    assert [crew["lead_id"] for crew in detail["declined_crews"]] == [str(aggregator.id)]
    sent = await client.post(
        f"{url}/report", json={"reason": "TOOK_MONEY"}, headers=auth_headers(buyer)
    )
    assert sent.status_code == 201
    assert "lead_phone" not in detail["declined_crews"][0]
    listed = (await client.get("/ops/crew-orders", headers=auth_headers(ops_user))).json()
    assert listed[0]["declined_crews"][0]["lead_phone"] == aggregator.phone
    waiting = (await client.get("/ops/reports", headers=auth_headers(ops_user))).json()
    assert waiting[0]["subject"]["id"] == str(aggregator.id)


async def test_each_leader_of_an_order_can_be_reported(
    client, buyer, aggregator, other_aggregator, worker_factory
):
    url, workers = await _booked_crew(client, buyer, aggregator, worker_factory)
    me = auth_headers(buyer)
    took = {"reason": "TOOK_MONEY"}
    assert (await client.post(f"{url}/report", json=took, headers=me)).status_code == 201
    await client.post(f"{url}/decline", headers=auth_headers(aggregator))

    lead = auth_headers(other_aggregator)
    second = (await client.post("/crews/me", json={"name": "Second"}, headers=lead)).json()
    for worker in workers:
        await client.post("/crews/me/members", json={"worker_id": str(worker.id)}, headers=lead)
        await client.post(f"/crews/memberships/{second['id']}/accept", headers=auth_headers(worker))
    await _book_crew(client, buyer, url.split("/")[-1], second["id"])

    # Without a name it is about the crew booked now; the first report doesn't block it.
    assert (await client.get(f"{url}/report", headers=me)).json() is None
    late = {"reason": "DIDNT_COME"}
    assert (await client.post(f"{url}/report", json=late, headers=me)).status_code == 201
    assert (await client.post(f"{url}/report", json=late, headers=me)).status_code == 409
    first = {"about": str(aggregator.id)}
    mine = await client.get(f"{url}/report", params=first, headers=me)
    assert mine.json()["reason"] == "TOOK_MONEY"
    again = await client.post(f"{url}/report", json={**took, **first}, headers=me)
    assert again.status_code == 409
    # The crew working now isn't told who turned it down.
    assert (await client.get(url, headers=lead)).json()["declined_crews"] == []


async def test_only_someone_hired_for_the_work_can_be_named(
    client, buyer, aggregator, worker_factory
):
    url, workers = await _booked_crew(client, buyer, aggregator, worker_factory)
    for person_id in (workers[0].id, uuid.uuid4()):
        reply = await client.post(
            f"{url}/report",
            json={"reason": "TOOK_MONEY", "about": str(person_id)},
            headers=auth_headers(buyer),
        )
        assert reply.status_code == 409


async def test_staff_end_a_job_so_the_worker_can_work_again(
    client, buyer, other_buyer, ops_user, worker_factory
):
    await _settings(client, ops_user)
    worker = await worker_factory(TradeEnum.PLUMBING, "Hillside")
    url = await _job_in_progress(client, buyer, worker)
    await client.post(
        f"/ops/users/{buyer.id}/freeze", json={"reason": "No pay"}, headers=auth_headers(ops_user)
    )
    next_job = (await _post(client, other_buyer)).json()["id"]
    offer = {"quoted_amount": "20"}
    send = f"/jobs/{next_job}/offers"
    stuck = await client.post(send, json=offer, headers=auth_headers(worker))
    assert stuck.status_code == 409

    assert (await _close(client, ops_user, url)).status_code == 204

    free = await client.post(send, json=offer, headers=auth_headers(worker))
    assert free.status_code == 201
    assert (await _me(client, worker))["owed"] == "0.00"
    # Ending it takes away nobody's right to report.
    unpaid = await client.post(
        f"{url}/report", json={"reason": "DIDNT_PAY"}, headers=auth_headers(worker)
    )
    assert unpaid.status_code == 201
    assert (await _close(client, ops_user, url)).status_code == 409


async def test_ending_a_disputed_job_settles_the_dispute(client, buyer, ops_user, worker_factory):
    worker = await worker_factory(TradeEnum.PLUMBING, "Hillside")
    url = await _job_in_progress(client, buyer, worker)
    await client.post(f"{url}/dispute", json={"reason": "Leaks"}, headers=auth_headers(buyer))

    assert (await _close(client, ops_user, url)).status_code == 204

    waiting = await client.get("/ops/disputes", headers=auth_headers(ops_user))
    assert waiting.json() == []
    job = await client.get(url, headers=auth_headers(buyer))
    assert job.json()["status"] == "CANCELLED"
    standing = (await client.get("/workers/me/standing", headers=auth_headers(worker))).json()
    assert standing["is_frozen"] is False


async def test_staff_end_a_crew_job_when_the_leader_is_frozen(
    client, buyer, aggregator, ops_user, worker_factory
):
    url, _ = await _booked_crew(client, buyer, aggregator, worker_factory)
    await client.post(
        f"/ops/users/{aggregator.id}/freeze",
        json={"reason": "Fraud"},
        headers=auth_headers(ops_user),
    )
    assert (await client.post(f"{url}/cancel", headers=auth_headers(buyer))).status_code == 409

    assert (await _close(client, ops_user, url)).status_code == 204

    order = await client.get(url, headers=auth_headers(buyer))
    assert order.json()["status"] == "CANCELLED"
    sent = await client.post(
        f"{url}/report", json={"reason": "TOOK_MONEY"}, headers=auth_headers(buyer)
    )
    assert sent.status_code == 201
    assert (await _close(client, ops_user, url)).status_code == 409


@pytest.mark.parametrize("kind", ["jobs", "crew-orders"])
async def test_only_staff_can_end_work_and_must_say_why(client, buyer, ops_user, kind):
    url = f"/{kind}/{uuid.uuid4()}"
    assert (await _close(client, buyer, url)).status_code == 403
    blank = await client.post(
        f"/ops{url}/close", json={"note": "  "}, headers=auth_headers(ops_user)
    )
    assert blank.status_code == 422


async def test_work_nobody_is_hired_for_cannot_be_ended(client, buyer, ops_user):
    job_id = (await _post(client, buyer)).json()["id"]
    assert (await _close(client, ops_user, f"/jobs/{job_id}")).status_code == 409

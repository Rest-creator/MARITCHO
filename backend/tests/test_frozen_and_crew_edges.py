"""Crew orders, frozen clients and the staff queue, where two rules meet."""

import asyncio

from app.apps.crews.domain.matching import CrewMatchingService
from app.shared_kernel.enums import TradeEnum
from tests.conftest import auth_headers
from tests.test_billing import _post
from tests.test_crew_orders import _create_crew, _create_matched_order, _create_order
from tests.test_reviews import _completed_job


async def test_a_cancel_while_matches_load_stays_cancelled(
    client, buyer, aggregator, worker_factory, monkeypatch
):
    await _create_crew(client, aggregator, worker_factory, 2)
    url = f"/crew-orders/{(await _create_order(client, buyer))['id']}"
    headers = auth_headers(buyer)
    find = CrewMatchingService.find_top_candidates
    started, cancelled = asyncio.Event(), asyncio.Event()

    async def find_slowly(self, order):
        started.set()
        try:
            await asyncio.wait_for(cancelled.wait(), 1)
        except TimeoutError:
            pass  # The cancel is waiting for this request, as it should.
        return await find(self, order)

    monkeypatch.setattr(CrewMatchingService, "find_top_candidates", find_slowly)
    matches = asyncio.create_task(client.get(f"{url}/matches", headers=headers))
    await started.wait()
    cancel = await client.post(f"{url}/cancel", headers=headers)
    cancelled.set()
    await matches

    assert cancel.status_code == 200
    assert (await client.get(url, headers=headers)).json()["status"] == "CANCELLED"


async def test_a_client_is_not_a_worker_on_their_own_crew_order(client, aggregator, worker_factory):
    crew, workers = await _create_crew(client, aggregator, worker_factory, 2)
    member = workers[0]
    await client.patch("/users/me", json={"role": "BUYER"}, headers=auth_headers(member))

    order = await _create_order(client, member)
    url = f"/crew-orders/{order['id']}"
    matches = await client.get(f"{url}/matches", headers=auth_headers(member))
    assert matches.json() == []
    booked = await client.post(
        f"{url}/book", json={"crew_id": crew["id"]}, headers=auth_headers(member)
    )
    assert booked.status_code == 409


async def test_staff_see_crew_orders_under_way_before_freezing(
    client, buyer, aggregator, ops_user, worker_factory
):
    crew, _ = await _create_crew(client, aggregator, worker_factory, 2)
    order = await _create_matched_order(client, buyer)

    async def under_way(person):
        reply = await client.get(f"/ops/users/{person.id}", headers=auth_headers(ops_user))
        return reply.json()["active_jobs"]

    assert await under_way(buyer) == 0
    booked = await client.post(
        f"/crew-orders/{order['id']}/book",
        json={"crew_id": crew["id"]},
        headers=auth_headers(buyer),
    )
    assert booked.status_code == 200
    assert (await under_way(buyer), await under_way(aggregator)) == (1, 1)


async def test_a_frozen_clients_job_takes_no_offers_by_link(
    client, buyer, ops_user, worker_factory
):
    worker = await worker_factory(TradeEnum.PLUMBING, "Hillside")
    job_id = (await _post(client, buyer)).json()["id"]
    assert (await client.get(f"/jobs/{job_id}/share")).json()["is_open"] is True

    await client.post(
        f"/ops/users/{buyer.id}/freeze", json={"reason": "Fraud"}, headers=auth_headers(ops_user)
    )

    assert (await client.get(f"/jobs/{job_id}/share")).json()["is_open"] is False
    offer = await client.post(
        f"/jobs/{job_id}/offers", json={"quoted_amount": "20"}, headers=auth_headers(worker)
    )
    assert offer.status_code == 409


async def test_a_review_reported_again_is_counted_again(client, buyer, ops_user, worker_factory):
    worker = await worker_factory(TradeEnum.PLUMBING, "Hillside")
    job_id = await _completed_job(client, buyer, worker)
    review = {"rating": 1, "comment": "Bad"}
    sent = await client.post(f"/jobs/{job_id}/review", json=review, headers=auth_headers(buyer))
    await client.post(f"/jobs/{job_id}/review", json={"rating": 5}, headers=auth_headers(worker))
    url = f"/reviews/{sent.json()['id']}/report"

    async def waiting():
        reply = await client.get("/ops/analytics", headers=auth_headers(ops_user))
        return reply.json()["waiting"]["reported_reviews"]

    await client.post(url, json={"reason": "Abuse"}, headers=auth_headers(worker))
    assert await waiting() == 1
    kept = await client.post(
        f"/ops/reviews/{sent.json()['id']}/moderate",
        json={"decision": "KEEP"},
        headers=auth_headers(ops_user),
    )
    assert kept.status_code in (200, 204)
    assert await waiting() == 0
    again = await client.post(url, json={"reason": "Threat"}, headers=auth_headers(worker))
    assert again.status_code in (200, 201, 204)
    assert await waiting() == 1

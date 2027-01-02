"""ADR-019: keep someone away, and report what someone wrote, posted or showed."""

import asyncio
import uuid
from typing import Any, cast

import pytest

from app.apps.messaging.interface_adapters.router import (
    _WS_FORBIDDEN,
    _socket_close_code,
    chat_socket,
)
from app.core.security import create_access_token
from app.shared_kernel.enums import TradeEnum
from tests.conftest import auth_headers
from tests.test_crew_orders import _create_crew, _create_matched_order
from tests.test_messaging import JOB_PAYLOAD, _create_booked_job
from tests.test_reviews import _completed_job


async def _block(client, person, **target):
    body = {key: str(value) for key, value in target.items()}
    return await client.post("/blocks", json=body, headers=auth_headers(person))


async def _say(client, person, job_id):
    return await client.post(
        f"/jobs/{job_id}/messages",
        json={"message_type": "TEXT", "body": "Hello"},
        headers=auth_headers(person),
    )


async def _offer(client, worker, job_id):
    return await client.post(
        f"/jobs/{job_id}/offers", json={"quoted_amount": "35.00"}, headers=auth_headers(worker)
    )


async def _post_job(client, buyer) -> str:
    response = await client.post("/jobs/request", json=JOB_PAYLOAD, headers=auth_headers(buyer))
    return str(response.json()["id"])


async def _ids(client, person, url, key) -> list[str]:
    response = await client.get(url, headers=auth_headers(person))
    assert response.status_code == 200, response.text
    return [row[key] for row in response.json()]


@pytest.fixture(params=["client blocks", "worker blocks"])
def blocks_first(request):
    """Every rule has to hold whoever did the blocking."""

    def order(buyer, worker):
        pair = (buyer, worker)
        return pair if request.param == "client blocks" else pair[::-1]

    return order


async def test_blocked_people_disappear_from_each_others_lists(
    client, buyer, worker_factory, blocks_first
):
    worker = await worker_factory(TradeEnum.PLUMBING, "Nkulumane")
    bystander = await worker_factory(TradeEnum.PLUMBING, "Nkulumane")
    job_id = await _post_job(client, buyer)
    assert (await _offer(client, worker, job_id)).status_code == 201
    search = "/jobs/search?q=leaking geyser"
    assert job_id in await _ids(client, worker, "/jobs/open", "job_id")
    assert job_id in await _ids(client, worker, search, "job_id")

    blocker, blocked = blocks_first(buyer, worker)
    assert (await _block(client, blocker, person_id=blocked.id)).status_code == 204

    assert job_id not in await _ids(client, worker, "/jobs/open", "job_id")
    assert job_id not in await _ids(client, worker, "/jobs/open?q=leaking geyser", "job_id")
    assert job_id not in await _ids(client, worker, search, "job_id")
    assert await _ids(client, buyer, "/workers", "worker_id") == [str(bystander.id)]
    assert await _ids(client, buyer, f"/jobs/{job_id}/matches", "worker_id") == [str(bystander.id)]
    # The offer no longer opens the job either.
    seen = await client.get(f"/jobs/{job_id}", headers=auth_headers(worker))
    assert seen.status_code == 403
    profile = await client.get(f"/workers/{worker.id}", headers=auth_headers(buyer))
    assert profile.json()["is_available"] is False
    # Nobody else is affected.
    assert job_id in await _ids(client, bystander, "/jobs/open", "job_id")


async def test_no_offers_or_bookings_between_blocked_people(
    client, buyer, worker_factory, blocks_first
):
    worker = await worker_factory(TradeEnum.PLUMBING, "Nkulumane")
    job_id = await _post_job(client, buyer)
    await client.get(f"/jobs/{job_id}/matches", headers=auth_headers(buyer))
    blocker, blocked = blocks_first(buyer, worker)
    await _block(client, blocker, person_id=blocked.id)

    assert (await _offer(client, worker, job_id)).status_code == 409
    book = {"json": {"worker_id": str(worker.id)}, "headers": auth_headers(buyer)}
    assert (await client.post(f"/jobs/{job_id}/book", **book)).status_code == 409

    await client.delete(f"/blocks/{blocked.id}", headers=auth_headers(blocker))
    assert (await _offer(client, worker, job_id)).status_code == 201
    assert (await client.post(f"/jobs/{job_id}/book", **book)).status_code == 200


async def test_messages_stop_but_booked_work_carries_on(
    client, buyer, worker_factory, blocks_first
):
    job, worker = await _create_booked_job(client, buyer, worker_factory)
    url = f"/jobs/{job['id']}"
    assert (await _say(client, buyer, job["id"])).status_code == 201
    blocker, blocked = blocks_first(buyer, worker)
    await _block(client, blocker, person_id=blocked.id)

    refusals = [await _say(client, buyer, job["id"]), await _say(client, worker, job["id"])]
    assert [refusal.status_code for refusal in refusals] == [403, 403]
    # Both read the same words, so neither learns who did it.
    assert {refusal.json()["detail"] for refusal in refusals} == {"You can't message each other."}
    assert len(await _ids(client, worker, f"{url}/messages", "id")) == 1

    quote = await client.post(
        f"{url}/quote",
        headers=auth_headers(worker),
        json={"labor_amount": "30.00", "materials_amount": "10.00"},
    )
    assert quote.status_code == 200
    done = await client.post(
        f"{url}/complete", headers=auth_headers(buyer), json={"what_was_done": "Fixed"}
    )
    assert done.status_code == 200
    for person, reason in ((buyer, "TOOK_MONEY"), (worker, "DIDNT_PAY")):
        report = await client.post(
            f"{url}/report", headers=auth_headers(person), json={"reason": reason}
        )
        assert report.status_code == 201


async def test_a_blocked_bidder_leaves_the_clients_chat(client, buyer, worker_factory):
    first = await worker_factory(TradeEnum.PLUMBING, "Nkulumane")
    second = await worker_factory(TradeEnum.PLUMBING, "Nkulumane")
    job_id = await _post_job(client, buyer)
    for worker in (first, second):
        assert (await _offer(client, worker, job_id)).status_code == 201
        assert (await _say(client, worker, job_id)).status_code == 201
    token = create_access_token(data={"sub": first.phone})
    assert await _ids(client, first, "/messages/unread", "job_id") == [job_id]
    assert await _socket_close_code(uuid.UUID(job_id), token) is None

    await _block(client, buyer, person_id=first.id)
    assert (await _say(client, first, job_id)).status_code == 403
    messages = await client.get(f"/jobs/{job_id}/messages", headers=auth_headers(first))
    assert messages.status_code == 403
    assert await _ids(client, first, "/messages/unread", "job_id") == []
    assert await _ids(client, second, "/messages/unread", "job_id") == [job_id]
    assert await _socket_close_code(uuid.UUID(job_id), token) == _WS_FORBIDDEN
    # The client can go on talking to the other one.
    assert (await _say(client, buyer, job_id)).status_code == 201
    assert (await _say(client, second, job_id)).status_code == 201
    # With nobody left who may read it, sending says so.
    await _block(client, buyer, person_id=second.id)
    assert (await _say(client, buyer, job_id)).status_code == 403


async def test_blocked_crews_are_not_offered_or_booked(
    client, buyer, aggregator, worker_factory, blocks_first
):
    crew, _workers = await _create_crew(client, aggregator, worker_factory, count=2)
    order = await _create_matched_order(client, buyer)
    url = f"/crew-orders/{order['id']}"
    assert await _ids(client, buyer, f"{url}/matches", "crew_id") == [crew["id"]]
    blocker, blocked = blocks_first(buyer, aggregator)
    await _block(client, blocker, person_id=blocked.id)
    assert await _ids(client, buyer, f"{url}/matches", "crew_id") == []
    booked = await client.post(
        f"{url}/book", json={"crew_id": crew["id"]}, headers=auth_headers(buyer)
    )
    assert booked.status_code == 409


async def test_a_blocked_crew_member_does_not_count_and_cannot_be_invited(
    client, buyer, aggregator, worker_factory
):
    _crew, workers = await _create_crew(client, aggregator, worker_factory, count=2)
    order = await _create_matched_order(client, buyer)
    await _block(client, buyer, person_id=workers[0].id)
    assert await _ids(client, buyer, f"/crew-orders/{order['id']}/matches", "crew_id") == []

    stranger = await worker_factory(TradeEnum.BUILDING, "Nkulumane")
    await _block(client, stranger, person_id=aggregator.id)
    invite = await client.post(
        "/crews/me/members", json={"worker_id": str(stranger.id)}, headers=auth_headers(aggregator)
    )
    assert invite.status_code == 422


async def test_the_list_shows_my_own_blocks_without_numbers(
    client, db_session, buyer, other_buyer, worker_factory
):
    worker = await worker_factory(TradeEnum.PLUMBING, "Nkulumane")
    for person, name in ((buyer, "Rudo"), (worker, "Tendai")):
        person.display_name = name
        db_session.add(person)
    await db_session.commit()
    job_id = await _post_job(client, buyer)

    assert (await _block(client, worker, job_id=job_id)).status_code == 204
    assert (await _block(client, worker, job_id=job_id)).status_code == 204
    assert (await _block(client, buyer, person_id=worker.id)).status_code == 204

    (by_worker,) = (await client.get("/blocks", headers=auth_headers(worker))).json()
    # An open job never showed the client's name, so blocking must not reveal it.
    assert by_worker["name"] is None
    assert (by_worker["job_trade"], by_worker["job_suburb"]) == ("PLUMBING", "Nkulumane")
    (by_buyer,) = (await client.get("/blocks", headers=auth_headers(buyer))).json()
    assert by_buyer["name"] == "Tendai"
    assert "+263" not in str(by_buyer) + str(by_worker)
    assert (await client.get("/blocks", headers=auth_headers(other_buyer))).json() == []

    # Lifting my block leaves theirs in place.
    await client.delete(f"/blocks/{buyer.id}", headers=auth_headers(worker))
    assert (await _offer(client, worker, job_id)).status_code == 409


async def test_who_cannot_be_blocked_or_reported(client, buyer, ops_user):
    unknown = uuid.uuid4()
    assert (await _block(client, buyer, person_id=buyer.id)).status_code == 422
    assert (await _block(client, buyer)).status_code == 422
    for target in ({"person_id": ops_user.id}, {"person_id": unknown}, {"job_id": unknown}):
        assert (await _block(client, buyer, **target)).status_code == 404
        report = {"reason": "SCAM", **{key: str(value) for key, value in target.items()}}
        response = await client.post("/reports", json=report, headers=auth_headers(buyer))
        assert response.status_code == 404
    own = {"reason": "SCAM", "person_id": str(buyer.id)}
    assert (await client.post("/reports", json=own, headers=auth_headers(buyer))).status_code == 422
    assert (await client.get("/blocks")).status_code == 401


async def test_a_profile_can_be_reported_without_any_job(client, buyer, ops_user, worker_factory):
    worker = await worker_factory(TradeEnum.PLUMBING, "Nkulumane")
    body = {"person_id": str(worker.id), "reason": "OFFENSIVE", "details": "Rude photo"}
    first = await client.post("/reports", json=body, headers=auth_headers(buyer))
    assert first.status_code == 201
    again = await client.post("/reports", json=body, headers=auth_headers(buyer))
    assert again.status_code == 409

    (row,) = (await client.get("/ops/reports", headers=auth_headers(ops_user))).json()
    assert row["kind"] == "CONTENT"
    assert (row["job_id"], row["trade"], row["suburb"]) == (None, None, None)
    assert row["subject"]["id"] == str(worker.id)
    assert row["is_subject_worker"] is True
    closed = await client.post(
        f"/ops/reports/{row['id']}/close",
        json={"outcome": "UPHELD", "note": "Photo removed"},
        headers=auth_headers(ops_user),
    )
    assert closed.status_code == 204
    assert (
        await client.post("/reports", json=body, headers=auth_headers(buyer))
    ).status_code == 201


async def test_a_job_post_and_a_bidder_can_be_reported(
    client, buyer, other_buyer, ops_user, worker_factory
):
    worker = await worker_factory(TradeEnum.PLUMBING, "Nkulumane")
    job_id = await _post_job(client, buyer)
    post = {"job_id": job_id, "reason": "SCAM"}
    assert (
        await client.post("/reports", json=post, headers=auth_headers(worker))
    ).status_code == 201
    bidder = {"job_id": job_id, "person_id": str(worker.id), "reason": "UNSAFE"}
    # Not on this job yet.
    refused = await client.post("/reports", json=bidder, headers=auth_headers(buyer))
    assert refused.status_code == 404
    await _offer(client, worker, job_id)
    assert (
        await client.post("/reports", json=bidder, headers=auth_headers(buyer))
    ).status_code == 201

    rows = (await client.get("/ops/reports", headers=auth_headers(ops_user))).json()
    assert [(row["subject"]["id"], row["trade"]) for row in rows] == [
        (str(buyer.id), "PLUMBING"),
        (str(worker.id), "PLUMBING"),
    ]
    assert [row["is_subject_worker"] for row in rows] == [False, True]


async def test_reasons_and_the_two_kinds_stay_apart(client, buyer, worker_factory):
    worker = await worker_factory(TradeEnum.PLUMBING, "Hillside")
    job_id = await _completed_job(client, buyer, worker)
    content = {"job_id": job_id, "person_id": str(worker.id)}
    headers = auth_headers(buyer)
    for reason in ("DIDNT_COME", "OTHER"):
        bad = await client.post("/reports", json={**content, "reason": reason}, headers=headers)
        assert bad.status_code == 422
    sent = await client.post("/reports", json={**content, "reason": "SCAM"}, headers=headers)
    assert sent.status_code == 201
    # A report about the work itself is still possible, and is what the job shows.
    url = f"/jobs/{job_id}/report"
    assert (await client.get(url, headers=headers)).json() is None
    assert (await client.post(url, json={"reason": "SCAM"}, headers=headers)).status_code == 422
    assert (
        await client.post(url, json={"reason": "TOOK_MONEY"}, headers=headers)
    ).status_code == 201
    assert (await client.get(url, headers=headers)).json()["reason"] == "TOOK_MONEY"


class _OpenSocket:
    """A phone with the chat open. Not a real socket: see the note in test_messaging."""

    def __init__(self) -> None:
        self.received: asyncio.Queue[str] = asyncio.Queue()
        self.close_code: int | None = None

    async def accept(self) -> None: ...

    async def send_text(self, text: str) -> None:
        self.received.put_nowait(text)

    async def receive_text(self) -> str:
        await asyncio.Event().wait()
        raise AssertionError("never sends")

    async def close(self, code: int) -> None:
        self.close_code = code


class _Channel:
    """The live messages of one job, without Redis."""

    def __init__(self) -> None:
        self.messages: asyncio.Queue[str] = asyncio.Queue()

    def pubsub(self):
        return self

    async def subscribe(self, name: str) -> None: ...

    async def unsubscribe(self, name: str) -> None: ...

    async def aclose(self) -> None: ...

    async def listen(self):
        while True:
            yield {"type": "message", "data": await self.messages.get()}


async def test_an_open_chat_closes_for_a_bidder_who_gets_blocked(client, buyer, worker_factory):
    worker = await worker_factory(TradeEnum.PLUMBING, "Nkulumane")
    job_id = await _post_job(client, buyer)
    await _offer(client, worker, job_id)
    phone, channel = _OpenSocket(), _Channel()
    socket, redis = cast(Any, phone), cast(Any, channel)
    token = create_access_token(data={"sub": worker.phone})
    chat = asyncio.create_task(chat_socket(socket, uuid.UUID(job_id), token, redis))

    channel.messages.put_nowait("before")
    assert await asyncio.wait_for(phone.received.get(), 5) == "before"

    await _block(client, buyer, person_id=worker.id)
    channel.messages.put_nowait("after")
    await asyncio.wait_for(chat, 5)
    assert phone.close_code == _WS_FORBIDDEN
    assert phone.received.empty()

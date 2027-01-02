"""Two requests at the same moment must not double money or give a job away twice."""

import asyncio

import pytest

from app.shared_kernel.enums import TradeEnum
from tests.conftest import auth_headers
from tests.test_billing import _me, _post, _premium, _settings
from tests.test_reviews import _completed_job

ROUNDS = range(4)


@pytest.fixture
async def live(client, ops_user):
    assert (await _settings(client, ops_user)).status_code == 200


async def _matched(client, buyer):
    job_id = (await _post(client, buyer)).json()["id"]
    await client.get(f"/jobs/{job_id}/matches", headers=auth_headers(buyer))
    return job_id


async def _book(client, buyer, job_id, worker):
    return await client.post(
        f"/jobs/{job_id}/book", json={"worker_id": str(worker.id)}, headers=auth_headers(buyer)
    )


@pytest.mark.parametrize("_round", ROUNDS)
async def test_signing_off_twice_charges_once(client, buyer, worker_factory, live, _round):
    worker = await worker_factory(TradeEnum.PLUMBING, "Hillside")
    job_id = await _matched(client, buyer)
    assert (await _book(client, buyer, job_id, worker)).status_code == 200
    price = {"labor_amount": "40.00", "materials_amount": "0"}
    await client.post(f"/jobs/{job_id}/quote", json=price, headers=auth_headers(worker))
    replies = await asyncio.gather(
        *(
            client.post(
                f"/jobs/{job_id}/complete",
                json={"what_was_done": "Fixed"},
                headers=auth_headers(buyer),
            )
            for _ in range(3)
        )
    )
    assert sorted(reply.status_code for reply in replies) == [200, 409, 409]
    assert (await _me(client, worker))["owed"] == "4.00"


@pytest.mark.parametrize("_round", ROUNDS)
async def test_a_job_goes_to_one_worker(client, buyer, worker_factory, live, _round):
    workers = [await worker_factory(TradeEnum.PLUMBING, "Hillside") for _ in range(3)]
    job_id = await _matched(client, buyer)
    replies = await asyncio.gather(*(_book(client, buyer, job_id, worker) for worker in workers))
    assert sorted(reply.status_code for reply in replies) == [200, 409, 409]


@pytest.mark.parametrize("_round", ROUNDS)
async def test_a_worker_gets_one_job_at_a_time(
    client, buyer, other_buyer, worker_factory, live, _round
):
    worker = await worker_factory(TradeEnum.PLUMBING, "Hillside")
    people = (buyer, other_buyer)
    jobs = [await _matched(client, person) for person in people]
    replies = await asyncio.gather(
        *(_book(client, person, job, worker) for person, job in zip(people, jobs, strict=True))
    )
    assert sorted(reply.status_code for reply in replies) == [200, 409]


@pytest.mark.parametrize("_round", ROUNDS)
async def test_two_premium_payments_never_overlap(client, buyer, ops_user, live, _round):
    replies = await asyncio.gather(
        *(_premium(client, ops_user, buyer, f"MP{number}") for number in range(3))
    )
    assert [reply.status_code for reply in replies] == [201, 201, 201]
    periods = sorted((reply.json()["starts_at"], reply.json()["ends_at"]) for reply in replies)
    assert periods[0][1] == periods[1][0]
    assert periods[1][1] == periods[2][0]


@pytest.mark.parametrize("_round", ROUNDS)
async def test_a_double_tapped_offer_is_one_offer(client, buyer, worker_factory, _round):
    worker = await worker_factory(TradeEnum.PLUMBING, "Hillside")
    job_id = (await _post(client, buyer)).json()["id"]
    replies = await asyncio.gather(
        *(
            client.post(
                f"/jobs/{job_id}/offers",
                json={"quoted_amount": "30"},
                headers=auth_headers(worker),
            )
            for _ in range(2)
        )
    )
    assert [reply.status_code for reply in replies] == [201, 201]
    assert replies[0].json()["id"] == replies[1].json()["id"]


@pytest.mark.parametrize("_round", ROUNDS)
async def test_a_double_tapped_review_counts_once(client, buyer, worker_factory, _round):
    worker = await worker_factory(TradeEnum.PLUMBING, "Hillside")
    job_id = await _completed_job(client, buyer, worker)
    replies = await asyncio.gather(
        *(
            client.post(f"/jobs/{job_id}/review", json={"rating": 5}, headers=auth_headers(buyer))
            for _ in range(2)
        )
    )
    assert sorted(reply.status_code for reply in replies) == [201, 409]


async def test_worker_answer_and_staff_close_never_deadlock(
    client, buyer, ops_user, worker_factory
):
    worker = await worker_factory(TradeEnum.PLUMBING, "Hillside")
    job_id = await _matched(client, buyer)
    assert (await _book(client, buyer, job_id, worker)).status_code == 200
    price = {"labor_amount": "40.00", "materials_amount": "0"}
    await client.post(f"/jobs/{job_id}/quote", json=price, headers=auth_headers(worker))
    for _ in range(8):
        dispute = await client.post(
            f"/jobs/{job_id}/dispute", json={"reason": "Leaks"}, headers=auth_headers(buyer)
        )
        replies = await asyncio.gather(
            client.post(
                f"/jobs/{job_id}/dispute/respond",
                json={"response": "Coming back"},
                headers=auth_headers(worker),
            ),
            client.post(
                f"/ops/disputes/{dispute.json()['id']}/close",
                json={"note": "Agreed by phone"},
                headers=auth_headers(ops_user),
            ),
        )
        # One settles it; the other hears that it is settled.
        assert sorted(reply.status_code for reply in replies)[1] == 409
        job = await client.get(f"/jobs/{job_id}", headers=auth_headers(buyer))
        assert job.json()["status"] == "IN_PROGRESS"


@pytest.mark.parametrize("_round", ROUNDS)
async def test_signing_off_while_staff_end_the_job_has_one_outcome(
    client, buyer, ops_user, worker_factory, live, _round
):
    worker = await worker_factory(TradeEnum.PLUMBING, "Hillside")
    job_id = await _matched(client, buyer)
    assert (await _book(client, buyer, job_id, worker)).status_code == 200
    price = {"labor_amount": "40.00", "materials_amount": "0"}
    await client.post(f"/jobs/{job_id}/quote", json=price, headers=auth_headers(worker))
    signed, ended = await asyncio.gather(
        client.post(
            f"/jobs/{job_id}/complete",
            json={"what_was_done": "Fixed"},
            headers=auth_headers(buyer),
        ),
        client.post(
            f"/ops/jobs/{job_id}/close", json={"note": "Stuck"}, headers=auth_headers(ops_user)
        ),
    )
    assert (signed.status_code, ended.status_code) in {(200, 409), (409, 204)}
    job = (await client.get(f"/jobs/{job_id}", headers=auth_headers(buyer))).json()
    is_signed = signed.status_code == 200
    assert job["status"] == ("COMPLETED" if is_signed else "CANCELLED")
    assert (await _me(client, worker))["owed"] == ("4.00" if is_signed else "0.00")

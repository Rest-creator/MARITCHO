"""ADR-016: people pay each other directly; reports and reviews keep them honest."""

import pytest

from app.shared_kernel.enums import TradeEnum
from tests.conftest import auth_headers
from tests.test_crew_orders import _create_crew, _create_matched_order
from tests.test_reviews import _completed_job


@pytest.fixture
async def done_job(client, buyer, worker_factory):
    worker = await worker_factory(TradeEnum.PLUMBING, "Hillside")
    return worker, await _completed_job(client, buyer, worker)


@pytest.fixture
async def done_crew_order(client, buyer, aggregator, worker_factory):
    crew, _workers = await _create_crew(client, aggregator, worker_factory, count=2)
    order = await _create_matched_order(client, buyer)
    url = f"/crew-orders/{order['id']}"
    for person, action, body in (
        (buyer, "book", {"crew_id": crew["id"]}),
        (aggregator, "quote", {"labor_amount": "90.00", "materials_amount": "10.00"}),
        (buyer, "complete", {"what_was_done": "Wall built"}),
    ):
        response = await client.post(f"{url}/{action}", json=body, headers=auth_headers(person))
        assert response.status_code == 200, response.text
    return url


async def _report(client, person, url, reason, details=None):
    return await client.post(
        f"{url}/report", json={"reason": reason, "details": details}, headers=auth_headers(person)
    )


async def test_a_worker_reports_a_client_who_did_not_pay_and_staff_deal_with_it(
    client, buyer, ops_user, done_job
):
    worker, job_id = done_job
    url = f"/jobs/{job_id}"
    assert (await client.get(f"{url}/report", headers=auth_headers(worker))).json() is None

    sent = await _report(client, worker, url, "DIDNT_PAY", "Says <b>next week</b>, every week")
    assert sent.status_code == 201, sent.text
    assert sent.json()["details"] == "Says next week, every week"
    assert sent.json()["is_closed"] is False
    assert (await _report(client, worker, url, "DIDNT_PAY")).status_code == 409

    # The person reported isn't told.
    assert (await client.get(f"{url}/report", headers=auth_headers(buyer))).json() is None

    staff = auth_headers(ops_user)
    waiting = (await client.get("/ops/analytics?days=7", headers=staff)).json()["waiting"]
    assert waiting["open_reports"] == 1
    [report] = (await client.get("/ops/reports", headers=staff)).json()
    assert report["reason"] == "DIDNT_PAY"
    assert report["reporter"]["phone"] == worker.phone
    assert report["subject"]["phone"] == buyer.phone
    assert report["is_subject_worker"] is False
    assert report["quote_amount"] == "40.00"
    assert report["upheld_before"] == 0

    close = f"/ops/reports/{report['id']}/close"
    assert (
        await client.post(close, json={"outcome": "UPHELD", "note": " "}, headers=staff)
    ).status_code == 422
    body = {"outcome": "UPHELD", "note": "Client agreed they still owe it"}
    assert (await client.post(close, json=body, headers=staff)).status_code == 204
    assert (await client.post(close, json=body, headers=staff)).status_code == 409
    assert (await client.get("/ops/reports", headers=staff)).json() == []

    # The reporter learns it was handled, not what staff wrote.
    mine = (await client.get(f"{url}/report", headers=auth_headers(worker))).json()
    assert mine["is_closed"] is True
    assert "staff_note" not in mine and "outcome" not in mine

    # It can be reported again, and staff see the history.
    assert (await _report(client, worker, url, "DIDNT_PAY")).status_code == 201
    [again] = (await client.get("/ops/reports", headers=staff)).json()
    assert again["upheld_before"] == 1
    about = (await client.get(f"/ops/reports?subject_id={buyer.id}", headers=staff)).json()
    assert [row["outcome"] for row in about] == [None, "UPHELD"]
    nobody = (await client.get(f"/ops/reports?subject_id={worker.id}", headers=staff)).json()
    assert nobody == []


async def test_both_sides_can_report_the_same_job(client, buyer, ops_user, done_job):
    worker, job_id = done_job
    url = f"/jobs/{job_id}"
    assert (await _report(client, worker, url, "PAID_LESS")).status_code == 201
    assert (await _report(client, buyer, url, "TOOK_MONEY")).status_code == 201
    rows = (await client.get("/ops/reports", headers=auth_headers(ops_user))).json()
    assert [row["is_subject_worker"] for row in rows] == [False, True]


async def test_reasons_must_fit_who_is_reporting(client, buyer, done_job):
    worker, job_id = done_job
    url = f"/jobs/{job_id}"
    assert (await _report(client, buyer, url, "DIDNT_PAY")).status_code == 422
    assert (await _report(client, worker, url, "DIDNT_COME")).status_code == 422
    assert (await _report(client, worker, url, "OTHER", "  ")).status_code == 422


async def test_strangers_and_unhired_workers_cannot_report(
    client, buyer, other_buyer, worker_factory, done_job
):
    _worker, job_id = done_job
    assert (await _report(client, other_buyer, f"/jobs/{job_id}", "OTHER", "x")).status_code == 404
    hidden = await client.get(f"/jobs/{job_id}/report", headers=auth_headers(other_buyer))
    assert hidden.status_code == 404

    suggested = await worker_factory(TradeEnum.PLUMBING, "Hillside")
    job = await client.post(
        "/jobs/request",
        headers=auth_headers(buyer),
        json={
            "trade": "PLUMBING",
            "suburb": "Hillside",
            "address": "1 Fife St",
            "problem_description": "Leaking tap",
        },
    )
    url = f"/jobs/{job.json()['id']}"
    await client.get(f"{url}/matches", headers=auth_headers(buyer))
    assert (await _report(client, suggested, url, "DIDNT_PAY")).status_code == 404
    assert (await _report(client, buyer, url, "DIDNT_COME")).status_code == 409


async def test_a_crew_job_can_be_reported_by_client_and_leader(
    client, buyer, aggregator, ops_user, done_crew_order
):
    assert (await _report(client, aggregator, done_crew_order, "DIDNT_PAY")).status_code == 201
    assert (await _report(client, buyer, done_crew_order, "CHANGED_PRICE")).status_code == 201
    rows = (await client.get("/ops/reports", headers=auth_headers(ops_user))).json()
    assert [row["subject"]["id"] for row in rows] == [str(buyer.id), str(aggregator.id)]
    assert rows[0]["trade"] == "BUILDING"
    assert rows[0]["job_id"] is None
    mine = await client.get(f"{done_crew_order}/report", headers=auth_headers(buyer))
    assert mine.json()["reason"] == "CHANGED_PRICE"


async def test_crew_jobs_are_reviewed_both_ways_and_count_for_the_leader(
    client, buyer, aggregator, other_buyer, done_crew_order
):
    async def review(person, rating, tag):
        return await client.post(
            f"{done_crew_order}/review",
            json={"rating": rating, "tags": [tag], "comment": "Said so"},
            headers=auth_headers(person),
        )

    assert (await review(other_buyer, 5, "ON_TIME")).status_code == 404
    first = await review(buyer, 4, "ON_TIME")
    assert first.status_code == 201, first.text
    assert (await review(buyer, 5, "ON_TIME")).status_code == 409

    # Hidden until the leader has reviewed too.
    seen = (await client.get(f"{done_crew_order}/reviews", headers=auth_headers(aggregator))).json()
    assert seen["is_theirs_waiting"] is True and seen["theirs"] is None
    assert seen["can_review"] is True

    assert (await review(aggregator, 2, "PAID_ON_TIME")).status_code == 201
    seen = (await client.get(f"{done_crew_order}/reviews", headers=auth_headers(aggregator))).json()
    assert seen["theirs"]["rating"] == 4

    page = (
        await client.get(f"/workers/{aggregator.id}/reviews", headers=auth_headers(buyer))
    ).json()
    assert page["summary"]["count"] == 1
    assert page["reviews"][0]["trade"] == "BUILDING"
    about_client = (
        await client.get(f"/clients/{buyer.id}/reviews", headers=auth_headers(aggregator))
    ).json()
    assert about_client["reviews"][0]["rating"] == 2

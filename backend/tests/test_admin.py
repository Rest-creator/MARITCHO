"""The admin side (ADR-014): who gets in, what a freeze stops, and the numbers."""

import os
import subprocess
import sys
import uuid
from datetime import timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.apps.accounts.infrastructure.activity_repository import SqlAlchemyActivityRepository
from app.apps.accounts.infrastructure.models import ActivityDayModel, PersonModel
from app.apps.jobs.domain.entities import DisputeStatusEnum, JobStatusEnum
from app.apps.jobs.infrastructure.models import DisputeModel, JobModel, JobOfferModel
from app.apps.media.infrastructure.models import MediaFileModel
from app.apps.workers.infrastructure.models import (
    ServiceAreaModel,
    SkillModel,
    WorkerVettingModel,
)
from app.cli.create_admin import CreateAdminError, create_admin
from app.core.security import create_access_token
from app.shared_kernel.clock import local_date, utcnow
from app.shared_kernel.enums import CurrencyEnum, RoleEnum, TradeEnum

PASSWORD = "Passw0rd!"


def _auth(person) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token({'sub': person.phone})}"}


async def _job(db, buyer, *, worker=None, status=JobStatusEnum.REQUESTED, days_ago=0, **extra):
    job = JobModel(
        buyer_id=buyer.id,
        worker_id=worker.id if worker else None,
        status=status,
        trade=extra.pop("trade", TradeEnum.PLUMBING),
        suburb="Hillside",
        address="1 Main Rd",
        problem_description="Sink leaking",
        created_at=utcnow() - timedelta(days=days_ago),
        **extra,
    )
    db.add(job)
    await db.commit()
    return job


async def _offer(db, job, worker):
    db.add(
        JobOfferModel(
            job_id=job.id, worker_id=worker.id, quoted_amount=Decimal("20"), created_at=utcnow()
        )
    )
    await db.commit()


async def _freeze(client, ops_user, person, reason="Reported for fraud"):
    return await client.post(
        f"/ops/users/{person.id}/freeze", json={"reason": reason}, headers=_auth(ops_user)
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("role", ["OPS", "AGGREGATOR"])
async def test_nobody_can_sign_up_as_staff(client, role):
    response = await client.post(
        "/auth/signup",
        json={"phone": "+263779990001", "password": PASSWORD, "name": "Sneaky", "role": role},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_admin_endpoints_are_staff_only(client, buyer, worker):
    paths = [
        ("GET", "/ops/analytics"),
        ("GET", "/ops/users"),
        ("GET", f"/ops/users/{worker.id}"),
        ("POST", f"/ops/users/{worker.id}/freeze"),
        ("POST", f"/ops/users/{worker.id}/unfreeze"),
    ]
    for method, path in paths:
        body = {"reason": "because"} if method == "POST" else None
        for person in (buyer, worker):
            denied = await client.request(method, path, json=body, headers=_auth(person))
            assert denied.status_code == 403, path
        assert (await client.request(method, path, json=body)).status_code == 401, path


@pytest.mark.asyncio
async def test_freeze_signs_out_blocks_sign_in_and_can_be_undone(client, ops_user):
    details = {"phone": "+263779990002", "password": PASSWORD}
    signup = await client.post("/auth/signup", json={**details, "name": "Tendai", "role": "WORKER"})
    session = {"Authorization": f"Bearer {signup.json()['access_token']}"}
    user_id = (await client.get("/users/me", headers=session)).json()["id"]

    frozen = await client.post(
        f"/ops/users/{user_id}/freeze", json={"reason": "Fake ID"}, headers=_auth(ops_user)
    )
    assert frozen.status_code == 200
    assert frozen.json()["summary"]["frozen_at"] is not None
    assert frozen.json()["actions"][0]["reason"] == "Fake ID"

    kicked_out = await client.get("/users/me", headers=session)
    assert kicked_out.status_code == 401
    assert "frozen" in kicked_out.json()["detail"]
    refused = await client.post("/auth/signin", json=details)
    assert refused.status_code == 403
    assert "frozen" in refused.json()["detail"]
    # A wrong password says nothing about the account being frozen.
    guess = await client.post("/auth/signin", json={**details, "password": "not-the-one"})
    assert guess.status_code == 401
    assert "frozen" not in guess.json()["detail"]

    restored = await client.post(
        f"/ops/users/{user_id}/unfreeze", json={"reason": "ID checked"}, headers=_auth(ops_user)
    )
    assert restored.status_code == 200
    assert [item["action"] for item in restored.json()["actions"]] == ["UNFREEZE", "FREEZE"]
    assert (await client.get("/users/me", headers=session)).status_code == 200


@pytest.mark.asyncio
async def test_freeze_rules(client, ops_user, worker):
    staff = await _freeze(client, ops_user, ops_user)
    assert staff.status_code == 403
    assert (await _freeze(client, ops_user, worker, reason="  ")).status_code == 422
    not_frozen = await client.post(
        f"/ops/users/{worker.id}/unfreeze", json={"reason": "oops"}, headers=_auth(ops_user)
    )
    assert not_frozen.status_code == 409
    assert (await _freeze(client, ops_user, worker)).status_code == 200
    assert (await _freeze(client, ops_user, worker)).status_code == 409
    missing = await client.post(
        f"/ops/users/{uuid.uuid4()}/freeze", json={"reason": "nobody"}, headers=_auth(ops_user)
    )
    assert missing.status_code == 404


@pytest.mark.asyncio
async def test_frozen_worker_cannot_be_found_or_booked(client, db_session, ops_user, buyer, worker):
    db_session.add_all(
        [
            SkillModel(worker_id=worker.id, trade=TradeEnum.PLUMBING),
            ServiceAreaModel(worker_id=worker.id, suburb="Hillside"),
        ]
    )
    job = await _job(db_session, buyer)
    matches = await client.get(f"/jobs/{job.id}/matches", headers=_auth(buyer))
    assert [item["worker_id"] for item in matches.json()] == [str(worker.id)]
    directory = await client.get("/workers", headers=_auth(buyer))
    assert str(worker.id) in directory.text

    assert (await _freeze(client, ops_user, worker)).status_code == 200

    matches = await client.get(f"/jobs/{job.id}/matches", headers=_auth(buyer))
    assert matches.json() == []
    for query in ("", "?trade=PLUMBING"):
        directory = await client.get(f"/workers{query}", headers=_auth(buyer))
        assert directory.status_code == 200
        assert str(worker.id) not in directory.text
    booked = await client.post(
        f"/jobs/{job.id}/book",
        json={"worker_id": str(worker.id), "currency": "USD"},
        headers=_auth(buyer),
    )
    assert booked.status_code == 409


@pytest.mark.asyncio
async def test_frozen_clients_jobs_are_hidden_from_workers(
    client, db_session, ops_user, buyer, worker
):
    db_session.add_all(
        [
            SkillModel(worker_id=worker.id, trade=TradeEnum.PLUMBING),
            ServiceAreaModel(worker_id=worker.id, suburb="Hillside"),
        ]
    )
    job = await _job(db_session, buyer)
    assert str(job.id) in (await client.get("/jobs/open", headers=_auth(worker))).text
    assert (await _freeze(client, ops_user, buyer)).status_code == 200
    assert (await client.get("/jobs/open", headers=_auth(worker))).json() == []


@pytest.mark.asyncio
async def test_users_can_be_searched_and_filtered(client, db_session, ops_user, buyer, worker):
    db_session.add(
        PersonModel(
            phone="+263774123089",
            role=RoleEnum.WORKER,
            roles=["BUYER", "WORKER"],
            display_name="Rudo 100%",
            created_at=utcnow(),
        )
    )
    await db_session.commit()

    async def names(query: str) -> list[str | None]:
        response = await client.get(f"/ops/users{query}", headers=_auth(ops_user))
        assert response.status_code == 200
        assert response.json()["total"] == len(response.json()["users"])
        return [user["display_name"] for user in response.json()["users"]]

    assert len(await names("")) == 4
    assert await names("?q=rudo") == ["Rudo 100%"]
    assert await names("?q=077 412 3089") == ["Rudo 100%"]
    assert await names("?q=%25") == ["Rudo 100%"]  # a wildcard is just a character
    assert len(await names("?type=HIRING")) == 2
    assert len(await names("?type=WORKING")) == 2
    assert len(await names("?type=STAFF")) == 1
    await _freeze(client, ops_user, worker)
    assert len(await names("?status=FROZEN")) == 1
    assert len(await names("?status=ACTIVE")) == 3

    page = await client.get("/ops/users?limit=1&offset=1", headers=_auth(ops_user))
    assert page.json()["total"] == 4
    assert len(page.json()["users"]) == 1


@pytest.mark.asyncio
async def test_analytics_counts_jobs_and_how_they_were_won(
    client, db_session, ops_user, buyer, worker
):
    offered = await _job(
        db_session,
        buyer,
        worker=worker,
        status=JobStatusEnum.COMPLETED,
        currency=CurrencyEnum.USD,
        labor_amount=Decimal("30"),
        materials_amount=Decimal("10"),
        quote_amount=Decimal("40"),
    )
    await _offer(db_session, offered, worker)
    await _job(db_session, buyer, worker=worker, status=JobStatusEnum.BOOKED, days_ago=2)
    await _job(db_session, buyer, trade=TradeEnum.LAUNDRY)
    await _job(db_session, buyer, days_ago=9)  # the week before

    response = await client.get("/ops/analytics?days=7", headers=_auth(ops_user))
    assert response.status_code == 200
    body = response.json()
    assert body["jobs"] == {
        "posted": 3,
        "got_offer": 1,
        "hired": 2,
        "completed": 1,
        "cancelled": 0,
        "hired_through_offer": 1,
        "hired_picked_by_client": 1,
    }
    assert body["jobs_posted_previous"] == 1
    assert body["completed_value"] == [{"currency": "USD", "amount": "40.00"}]
    assert body["trades"][0] == {"trade": "PLUMBING", "posted": 2, "hired": 2}
    top = body["top_workers"]
    assert [(item["worker_id"], item["jobs_won"], item["through_offer"]) for item in top] == [
        (str(worker.id), 2, 1)
    ]
    assert body["active_people"] == 2
    assert body["users"]["total"] == 3
    assert body["users"]["staff"] == 1
    # Staff accounts aren't sign-ups.
    assert body["signups"] == 2
    assert len(body["signups_by_day"]) == 7
    assert sum(day["count"] for day in body["signups_by_day"]) == 2

    detail = await client.get(f"/ops/users/{worker.id}", headers=_auth(ops_user))
    assert detail.status_code == 200
    assert detail.json()["active_jobs"] == 1
    assert detail.json()["jobs_completed_as_worker"] == 1
    assert {job["hired_through"] for job in detail.json()["recent_jobs"]} == {
        "OFFER",
        "PICKED_BY_CLIENT",
    }


@pytest.mark.asyncio
async def test_signups_are_counted_in_the_zimbabwean_day(client, db_session, ops_user):
    # 23:30 UTC the day before is already 01:30 today in Harare.
    today = (utcnow() + timedelta(hours=2)).date()
    midnight_utc = utcnow().replace(
        year=today.year, month=today.month, day=today.day, hour=0, minute=0, second=0, microsecond=0
    )
    db_session.add(
        PersonModel(
            phone="+263779990003",
            role=RoleEnum.BUYER,
            created_at=midnight_utc - timedelta(minutes=30),
        )
    )
    await db_session.commit()
    body = (await client.get("/ops/analytics?days=1", headers=_auth(ops_user))).json()
    assert body["signups_by_day"] == [{"day": today.isoformat(), "count": 1}]


@pytest.mark.asyncio
async def test_create_admin_command(client, db_session, buyer):
    details = {"phone": "+263779990004", "name": "Boss"}
    with pytest.raises(CreateAdminError, match="at least 12"):
        await create_admin(db_session, **details, password="short")
    with pytest.raises(CreateAdminError, match="ordinary account"):
        await create_admin(db_session, phone=buyer.phone, name="Boss", password="a-long-password")
    with pytest.raises(CreateAdminError, match="like \\+263"):
        await create_admin(db_session, phone="0771", name="Boss", password="a-long-password")

    assert await create_admin(db_session, **details, password="a-long-password") is True
    assert await create_admin(db_session, **details, password="another-password") is False
    signin = await client.post(
        "/auth/signin", json={"phone": details["phone"], "password": "another-password"}
    )
    headers = {"Authorization": f"Bearer {signin.json()['access_token']}"}
    assert (await client.get("/ops/analytics", headers=headers)).status_code == 200


@pytest.mark.asyncio
async def test_create_admin_works_outside_the_app(client):
    """On the server it runs alone, without everything app.main imports."""
    script = (
        "import asyncio; from app.cli.create_admin import _run; "
        "print(asyncio.run(_run('+263779990005', 'Boss', 'a-long-password')))"
    )
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=os.path.dirname(os.path.dirname(__file__)),
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip().endswith("True")
    signin = await client.post(
        "/auth/signin", json={"phone": "+263779990005", "password": "a-long-password"}
    )
    assert signin.status_code == 200


async def _dispute(db, buyer, worker, reason="Still leaking"):
    job = await _job(db, buyer, worker=worker, status=JobStatusEnum.DISPUTED)
    dispute = DisputeModel(
        job_id=job.id,
        raised_by_id=buyer.id,
        reason=reason,
        status=DisputeStatusEnum.OPEN,
        created_at=utcnow(),
    )
    db.add(dispute)
    await db.commit()
    return job, dispute


@pytest.mark.asyncio
async def test_staff_can_close_a_dispute_for_a_return_visit(
    client, db_session, ops_user, buyer, worker
):
    job, dispute = await _dispute(db_session, buyer, worker)
    staff = _auth(ops_user)

    queue = (await client.get("/ops/disputes", headers=staff)).json()
    assert [(row["reason"], row["client_phone"], row["worker_phone"]) for row in queue] == [
        ("Still leaking", buyer.phone, worker.phone)
    ]

    url = f"/ops/disputes/{dispute.id}/close"
    assert (await client.post(url, json={"note": " <b> "}, headers=staff)).status_code == 422
    note = {"note": "Worker returns on Friday"}
    assert (await client.post(url, json=note, headers=staff)).status_code == 204
    assert (await client.post(url, json=note, headers=staff)).status_code == 409

    assert (await client.get("/ops/disputes", headers=staff)).json() == []
    await db_session.refresh(dispute)
    assert (dispute.closed_by_id, dispute.staff_note) == (ops_user.id, note["note"])
    assert (dispute.worker_response, dispute.responded_at) == (None, None)
    seen = await client.get(f"/jobs/{job.id}", headers=_auth(buyer))
    assert seen.json()["status"] == "IN_PROGRESS"
    # The note is for staff; the client and worker are phoned instead.
    assert "staff_note" not in (
        await client.get(f"/jobs/{job.id}/disputes", headers=_auth(buyer))
    ).json()[0]


@pytest.mark.asyncio
async def test_dispute_queue_is_staff_only(client, db_session, buyer, worker):
    _, dispute = await _dispute(db_session, buyer, worker)
    for person in (buyer, worker):
        assert (await client.get("/ops/disputes", headers=_auth(person))).status_code == 403
        response = await client.post(
            f"/ops/disputes/{dispute.id}/close", json={"note": "All good"}, headers=_auth(person)
        )
        assert response.status_code == 403


@pytest.mark.asyncio
async def test_visits_and_logins_are_counted_once_per_person_per_day(client, ops_user):
    signup = {"phone": "+263779990011", "password": PASSWORD, "name": "Rudo", "role": "BUYER"}
    token = (await client.post("/auth/signup", json=signup)).json()["access_token"]
    mine = {"Authorization": f"Bearer {token}"}
    for _ in range(3):
        me = (await client.get("/users/me", headers=mine)).json()
    signin = {"phone": signup["phone"], "password": PASSWORD}
    for _ in range(2):
        assert (await client.post("/auth/signin", json=signin)).status_code == 200
    assert (
        await client.post("/auth/signin", json={**signin, "password": "wrong-one"})
    ).status_code == 401

    today = local_date(utcnow()).isoformat()
    visits = (await client.get("/ops/analytics?days=7", headers=_auth(ops_user))).json()["visits"]
    # Staff aren't counted, and days before counting began are left out.
    assert visits == {
        "since": today,
        "people": 1,
        "logins": 2,
        "by_day": [{"day": today, "count": 1}],
    }
    detail = (await client.get(f"/ops/users/{me['id']}", headers=_auth(ops_user))).json()
    assert (detail["last_visit_on"], detail["logins"]) == (today, 2)


@pytest.mark.asyncio
async def test_visit_day_is_zimbabwean_and_failures_do_not_break_requests(db_session, buyer):
    activity = SqlAlchemyActivityRepository(db_session)
    late = utcnow().replace(year=2030, month=1, day=1, hour=23, minute=0)
    await activity.record_visit(buyer.id, late)
    rows = (await db_session.scalars(select(ActivityDayModel))).all()
    assert [row.day.isoformat() for row in rows] == ["2030-01-02"]

    await activity.record_visit(uuid.uuid4(), late)  # nobody: the foreign key refuses it
    await activity.record_login(uuid.uuid4(), late)


@pytest.mark.asyncio
async def test_staff_do_not_keep_copies_of_identity_photos(
    client, db_session, ops_user, worker, tmp_path, monkeypatch
):
    monkeypatch.setattr("app.apps.media.infrastructure.storage.MEDIA_ROOT", tmp_path.resolve())
    (tmp_path / "id.jpg").write_bytes(b"photo")
    media = MediaFileModel(
        id=uuid.uuid4(),
        created_at=utcnow(),
        owner_id=worker.id,
        idempotency_key="id-photo",
        storage_name="id.jpg",
        content_type="image/jpeg",
        size_bytes=5,
    )
    db_session.add(media)
    await db_session.flush()
    db_session.add(WorkerVettingModel(worker_id=worker.id, id_photo_url=f"/media/{media.id}"))
    await db_session.commit()

    for_staff = await client.get(f"/media/{media.id}", headers=_auth(ops_user))
    assert (for_staff.status_code, for_staff.headers["cache-control"]) == (200, "no-store")
    for_owner = await client.get(f"/media/{media.id}", headers=_auth(worker))
    assert for_owner.status_code == 200
    assert "no-store" not in for_owner.headers.get("cache-control", "")

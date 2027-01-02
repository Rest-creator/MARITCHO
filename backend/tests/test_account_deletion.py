"""Deleting your own account (ADR-018)."""

import asyncio

import pytest
from sqlalchemy import text

from app.core.database import Base
from app.core.security import create_access_token, hash_password
from app.shared_kernel.enums import TradeEnum
from tests.conftest import auth_headers
from tests.test_billing import _post
from tests.test_crew_orders import _create_matched_order
from tests.test_declined_and_closed_work import _booked_crew, _job_in_progress
from tests.test_media_upload import JPEG_BYTES, media_root  # noqa: F401
from tests.test_reviews import _completed_job, _review

PASSWORD = "correct horse battery"
NAME = "Zvikomborero Quillfeather"
KIN = "+263779999001"
REFERENCE = "+263779999002"
STREET = "77 Quaggafontein Close"


@pytest.fixture
def give_password(db_session):
    async def _give(person, name=NAME):
        person.password_hash = hash_password(PASSWORD)
        person.display_name = name
        await db_session.commit()
        await db_session.refresh(person)
        return person

    return _give


async def _delete(client, headers, password=PASSWORD):
    return await client.post("/users/me/delete", json={"password": password}, headers=headers)


async def _upload(client, person, key):
    reply = await client.post(
        "/media/upload",
        headers={**auth_headers(person), "Idempotency-Key": key},
        files={"file": ("p.jpg", JPEG_BYTES, "image/jpeg")},
    )
    return reply.json()["url"]


async def _everything_stored(db_session) -> tuple[str, int]:
    """Every row of every table as text, so a forgotten column is found too."""
    parts = []
    tables = [table.name for table in Base.metadata.sorted_tables if table.name != "suburbs"]
    for table in tables:
        rows = await db_session.execute(text(f'SELECT row_to_json(t)::text FROM "{table}" t'))
        parts += [f"{table}: {row}" for row in rows.scalars()]
    return "\n".join(parts), len(tables)


async def test_nothing_personal_is_left_and_shared_work_stays(
    client,
    db_session,
    buyer,
    worker_factory,
    give_password,
    media_root,  # noqa: F811
):
    worker = await give_password(await worker_factory(TradeEnum.PLUMBING, "Hillside"))
    await give_password(buyer, "Other Client")
    me = auth_headers(worker)
    photos = [await _upload(client, worker, f"k{n}") for n in range(4)]
    url = await _job_in_progress(client, buyer, worker)
    job_id = url.split("/")[-1]
    signed_off = {"what_was_done": "Fixed", "after_photo_url": photos[2]}
    done = await client.post(f"{url}/complete", json=signed_off, headers=auth_headers(buyer))
    assert done.status_code == 200, done.text
    assert (await _review(client, buyer, job_id, 5, ["ON_TIME"], "Neat work")).status_code == 201
    assert (await _review(client, worker, job_id, 4, [], "Good client")).status_code == 201

    added = await client.post("/workers/me/work-photos", json={"photo_url": photos[0]}, headers=me)
    assert added.status_code == 201, added.text
    id_photo = {"id_photo_url": photos[1]}
    sent = await client.post("/workers/me/vetting/id-photo", json=id_photo, headers=me)
    assert sent.status_code in (200, 201), sent.text
    await db_session.execute(
        text("UPDATE jobs SET problem_photo_url = :url WHERE id = :id"),
        {"url": photos[3], "id": job_id},
    )
    await db_session.commit()
    reference = {"name": NAME, "phone": REFERENCE}
    sent = await client.post("/workers/me/references", json=reference, headers=me)
    assert sent.status_code == 201, sent.text
    await client.patch("/users/me", json={"next_of_kin_phone": KIN}, headers=me)
    chat = {"message_type": "TEXT", "body": f"I am {NAME}"}
    assert (await client.post(f"/jobs/{job_id}/messages", json=chat, headers=me)).status_code == 201
    for blocker, blocked in ((worker, buyer), (buyer, worker)):
        sent = await client.post(
            "/blocks", json={"person_id": str(blocked.id)}, headers=auth_headers(blocker)
        )
        assert sent.status_code in (200, 201, 204), sent.text
    # A job they posted themselves, with their own address.
    await client.patch("/users/me", json={"role": "BUYER"}, headers=me)
    posted = await client.post(
        "/jobs/request",
        json={
            "trade": "PLUMBING",
            "suburb": "Hillside",
            "address": STREET,
            "landmark_narrative": STREET,
            "problem_description": f"Ask for {NAME}",
        },
        headers=me,
    )
    assert posted.status_code == 201

    erased_photos = [photos[n].split("/")[-1] for n in (0, 1, 3)]
    secrets = [NAME, worker.phone, KIN, REFERENCE, STREET, *erased_photos]
    before, _ = await _everything_stored(db_session)
    assert [secret for secret in secrets if secret not in before] == []
    assert len(list(media_root.iterdir())) == 4

    assert (await _delete(client, me)).status_code == 204

    after, tables = await _everything_stored(db_session)
    assert tables > 20
    assert [secret for secret in secrets if secret in after] == []
    assert list(media_root.iterdir()) == []

    theirs = auth_headers(buyer)
    job = (await client.get(f"/jobs/{job_id}", headers=theirs)).json()
    assert (job["status"], job["quote_amount"]) == ("COMPLETED", "50.00")
    # The work record can't be changed, but its photo is gone.
    assert (await client.get(photos[2], headers=theirs)).status_code == 404
    assert await db_session.scalar(text("SELECT count(*) FROM person_blocks")) == 0
    about_client = (await client.get(f"/jobs/{job_id}/reviews", headers=theirs)).text
    assert "Good client" in about_client
    reviews = (await client.get(f"/clients/{buyer.id}/reviews", headers=theirs)).text
    assert '"Former member"' in reviews


async def test_signed_out_everywhere_and_the_number_is_free(client, worker, give_password):
    await give_password(worker)
    old = auth_headers(worker)
    phone = worker.phone
    assert (await _delete(client, old)).status_code == 204

    assert (await client.get("/users/me", headers=old)).status_code == 401
    login = {"phone": phone, "password": PASSWORD}
    assert (await client.post("/auth/signin", json=login)).status_code == 401
    again = {"phone": phone, "password": "another password", "name": "New", "role": "BUYER"}
    assert (await client.post("/auth/signup", json=again)).status_code == 200


async def test_an_old_token_never_opens_a_new_account_on_the_same_number(
    client, db_session, worker
):
    token = create_access_token({"sub": worker.phone})
    headers = {"Authorization": f"Bearer {token}"}
    assert (await client.get("/users/me", headers=headers)).status_code == 200
    await db_session.execute(
        text("UPDATE persons SET created_at = now() + interval '1 minute' WHERE id = :id"),
        {"id": worker.id},
    )
    await db_session.commit()
    assert (await client.get("/users/me", headers=headers)).status_code == 401


async def test_needs_the_password_and_refuses_staff(client, worker, ops_user, give_password):
    await give_password(worker)
    await give_password(ops_user, "Staff")
    assert (await _delete(client, auth_headers(worker), "wrong one")).status_code == 403
    assert (await _delete(client, auth_headers(ops_user))).status_code == 403
    assert (await client.post("/users/me/delete", json={"password": PASSWORD})).status_code == 401
    assert (await client.get("/users/me", headers=auth_headers(worker))).status_code == 200


async def test_waits_for_a_job_under_way_on_both_sides(
    client, buyer, worker_factory, give_password
):
    worker = await give_password(await worker_factory(TradeEnum.PLUMBING, "Hillside"))
    await give_password(buyer, "Client")
    await _job_in_progress(client, buyer, worker)
    assert (await _delete(client, auth_headers(worker))).status_code == 409
    assert (await _delete(client, auth_headers(buyer))).status_code == 409


async def test_waits_for_a_crew_job_under_way_on_both_sides(
    client, buyer, aggregator, worker_factory, give_password
):
    await _booked_crew(client, buyer, aggregator, worker_factory)
    for person in (buyer, aggregator):
        await give_password(person)
        assert (await _delete(client, auth_headers(person))).status_code == 409


async def test_open_work_ends_and_they_disappear_from_lists(
    client, buyer, other_buyer, worker_factory, give_password
):
    worker = await worker_factory(TradeEnum.PLUMBING, "Hillside")
    other = await worker_factory(TradeEnum.PLUMBING, "Hillside")
    for person in (buyer, worker):
        await give_password(person)
    mine = (await _post(client, buyer)).json()["id"]
    order = (await _create_matched_order(client, buyer))["id"]
    theirs = (await _post(client, other_buyer)).json()["id"]
    offer = await client.post(
        f"/jobs/{theirs}/offers", json={"quoted_amount": "25"}, headers=auth_headers(worker)
    )
    assert offer.status_code == 201, offer.text

    assert (await _delete(client, auth_headers(worker))).status_code == 204
    shown = await client.get(f"/jobs/{theirs}/matches", headers=auth_headers(other_buyer))
    assert str(other.id) in shown.text
    assert str(worker.id) not in shown.text

    assert (await _delete(client, auth_headers(buyer))).status_code == 204
    open_jobs = (await client.get("/jobs/open", headers=auth_headers(other))).text
    assert theirs in open_jobs
    assert mine not in open_jobs
    assert order


async def test_staff_can_still_phone_someone_who_left_with_a_report_open(
    client, buyer, worker_factory, ops_user, give_password
):
    worker = await give_password(await worker_factory(TradeEnum.PLUMBING, "Hillside"))
    phone = worker.phone
    job_id = await _completed_job(client, buyer, worker)
    await client.post(
        f"/jobs/{job_id}/report", json={"reason": "TOOK_MONEY"}, headers=auth_headers(buyer)
    )
    assert (await _delete(client, auth_headers(worker))).status_code == 204

    staff = auth_headers(ops_user)
    report = (await client.get("/ops/reports", headers=staff)).json()[0]
    assert (report["subject"]["name"], report["subject"]["phone"]) == (NAME, phone)
    closing = {"outcome": "UPHELD", "note": "Phoned both"}
    closed = await client.post(f"/ops/reports/{report['id']}/close", json=closing, headers=staff)
    assert closed.status_code == 204
    about = await client.get(f"/ops/reports?person_id={worker.id}", headers=staff)
    assert about.status_code == 200
    assert phone not in about.text


async def test_staff_cannot_bring_a_deleted_account_back(client, worker, ops_user, give_password):
    await give_password(worker)
    await _delete(client, auth_headers(worker))
    staff = auth_headers(ops_user)
    reply = await client.post(
        f"/ops/users/{worker.id}/unfreeze", json={"reason": "They asked"}, headers=staff
    )
    assert reply.status_code == 409
    assert (await client.get("/ops/users", headers=staff)).json()["total"] == 1


@pytest.mark.parametrize("_round", range(4))
async def test_being_hired_and_deleting_at_the_same_moment(
    client, buyer, worker_factory, give_password, _round
):
    worker = await give_password(await worker_factory(TradeEnum.PLUMBING, "Hillside"))
    job_id = (await _post(client, buyer)).json()["id"]
    await client.get(f"/jobs/{job_id}/matches", headers=auth_headers(buyer))
    booked, deleted = await asyncio.gather(
        client.post(
            f"/jobs/{job_id}/book",
            json={"worker_id": str(worker.id)},
            headers=auth_headers(buyer),
        ),
        _delete(client, auth_headers(worker)),
    )
    # One of the two wins; never a hired worker who no longer exists.
    assert (booked.status_code, deleted.status_code) in {(200, 409), (409, 204)}

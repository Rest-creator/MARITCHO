"""Evidence of works completed: photos a worker shows clients."""

import asyncio
import uuid
from pathlib import Path

import pytest

from app.apps.media.infrastructure import storage as media_storage
from app.shared_kernel.enums import TradeEnum
from tests.conftest import auth_headers

ONE_MB = 1024 * 1024


@pytest.fixture(autouse=True)
def media_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "media"
    monkeypatch.setattr(media_storage, "MEDIA_ROOT", root)
    return root


async def _upload(client, person, size: int = 64, content_type: str = "image/jpeg") -> str:
    response = await client.post(
        "/media/upload",
        headers={**auth_headers(person), "Idempotency-Key": str(uuid.uuid4())},
        files={"file": ("photo", b"x" * size, content_type)},
    )
    assert response.status_code == 201
    return str(response.json()["url"])


async def _add(client, person, url: str):
    return await client.post(
        "/workers/me/work-photos", json={"photo_url": url}, headers=auth_headers(person)
    )


async def test_client_sees_and_can_open_a_workers_photos(client, worker_factory, buyer):
    worker = await worker_factory(TradeEnum.PLUMBING, "Nkulumane")
    url = await _upload(client, worker)
    assert (await client.get(url, headers=auth_headers(buyer))).status_code == 404

    assert (await _add(client, worker, url)).status_code == 201

    profile = await client.get(f"/workers/{worker.id}", headers=auth_headers(buyer))
    assert profile.json()["work_photo_urls"] == [url]
    assert (await client.get(url, headers=auth_headers(buyer))).status_code == 200


async def test_at_most_ten_photos(client, worker_factory):
    worker = await worker_factory(TradeEnum.PLUMBING, "Nkulumane")
    urls = [await _upload(client, worker) for _ in range(12)]
    for url in urls[:9]:
        assert (await _add(client, worker, url)).status_code == 201

    # Three at once for the last place: only one gets it.
    results = await asyncio.gather(*(_add(client, worker, url) for url in urls[9:]))
    assert sorted(r.status_code for r in results) == [201, 409, 409]

    # Repeating a photo that is already there is not an eleventh.
    assert (await _add(client, worker, urls[0])).status_code == 201
    listed = await client.get("/workers/me/work-photos", headers=auth_headers(worker))
    assert len(listed.json()) == 10


async def test_photo_must_be_under_one_mb(client, worker_factory):
    worker = await worker_factory(TradeEnum.PLUMBING, "Nkulumane")
    too_big = await _add(client, worker, await _upload(client, worker, ONE_MB))
    assert too_big.status_code == 422
    just_under = await _add(client, worker, await _upload(client, worker, ONE_MB - 1))
    assert just_under.status_code == 201


async def test_only_the_workers_own_uploaded_images(client, worker_factory):
    worker = await worker_factory(TradeEnum.PLUMBING, "Nkulumane")
    other = await worker_factory(TradeEnum.PLUMBING, "Nkulumane")
    not_theirs = await _upload(client, other)
    voice_note = await _upload(client, worker, content_type="audio/ogg")
    for url in (not_theirs, voice_note, "https://example.com/photo.jpg"):
        assert (await _add(client, worker, url)).status_code == 422


async def test_removing_a_photo_makes_it_private_again(client, worker_factory, buyer):
    worker = await worker_factory(TradeEnum.PLUMBING, "Nkulumane")
    other = await worker_factory(TradeEnum.PLUMBING, "Nkulumane")
    url = await _upload(client, worker)
    path = f"/workers/me/work-photos/{(await _add(client, worker, url)).json()['id']}"

    assert (await client.delete(path, headers=auth_headers(other))).status_code == 404
    assert (await client.delete(path, headers=auth_headers(worker))).status_code == 204
    assert (await client.get(url, headers=auth_headers(buyer))).status_code == 404


async def test_identity_documents_stay_private(client, worker_factory, buyer):
    worker = await worker_factory(TradeEnum.PLUMBING, "Nkulumane")
    id_photo = await _upload(client, worker)
    submit = {"json": {"id_photo_url": id_photo}, "headers": auth_headers(worker)}
    assert (await client.post("/workers/me/vetting/id-photo", **submit)).status_code == 200
    assert (await _add(client, worker, id_photo)).status_code == 422

    # The other way round: shown as work first, then submitted as an ID.
    shown = await _upload(client, worker)
    await _add(client, worker, shown)
    submit["json"] = {"id_photo_url": shown}
    assert (await client.post("/workers/me/vetting/id-photo", **submit)).status_code == 200
    assert (await client.get(shown, headers=auth_headers(buyer))).status_code == 404


async def test_buyers_cannot_add_work_photos(client, buyer):
    assert (await _add(client, buyer, await _upload(client, buyer))).status_code == 403

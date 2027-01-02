"""Photos lose their GPS position on the server, whichever app sent them."""

import base64

import pytest

from app.apps.media.domain.photo_metadata import without_metadata
from tests.conftest import auth_headers
from tests.test_media_upload import media_root  # noqa: F401

# 8x8 red pictures, taken sideways (orientation 6) by a "SecretPhone", with a GPS position.
JPEG = base64.b64decode(
    "/9j/4AAQSkZJRgABAQAAAQABAAD/4QCsRXhpZgAATU0AKgAAAAgAAwEPAAIAAAAMAAAAMgESAAMAAAABAAYAAIglAA"
    "QAAAABAAAAPgAAAABTZWNyZXRQaG9uZQAABAABAAIAAAACUwAAAAACAAUAAAADAAAAdAADAAIAAAACRQAAAAAEAAUA"
    "AAADAAAAjAAAAAAAAAARAAAAAQAAADEAAAABAAAAHgAAAAEAAAAfAAAAAQAAAAMAAAABAAAAAQAAAAH/2wBDACgcHi"
    "MeGSgjISMtKygwPGRBPDc3PHtYXUlkkYCZlo+AjIqgtObDoKrarYqMyP/L2u71////m8H////6/+b9//j/2wBDASst"
    "LTw1PHZBQXb4pYyl+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj/wAARCA"
    "AIAAgDASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9"
    "AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVF"
    "VWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT"
    "1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAg"
    "ECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2"
    "Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tb"
    "a3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwCrRRRXOewf/9k="
)
WEBP = base64.b64decode(
    "UklGRvoAAABXRUJQVlA4WAoAAAAIAAAABwAABwAAVlA4IDAAAADQAQCdASoIAAgAAUAmJaACdLoB+AADsAD+8ut//N"
    "gVzXPv9//S4P0uD9Lg/9KQAABFWElGpAAAAE1NACoAAAAIAAMBDwACAAAADAAAADIBEgADAAAAAQAGAACIJQAEAAAA"
    "AQAAAD4AAAAAU2VjcmV0UGhvbmUAAAQAAQACAAAAAlMAAAAAAgAFAAAAAwAAAHQAAwACAAAAAkUAAAAABAAFAAAAAw"
    "AAAIwAAAAAAAAAEQAAAAEAAAAxAAAAAQAAAB4AAAABAAAAHwAAAAEAAAADAAAAAQAAAAEAAAAB"
)
SIDEWAYS = bytes.fromhex("011200030000000100060000")
COLOUR_PROFILE = b"\xff\xe2\x00\x12ICC_PROFILE\x00\x01\x01"


def test_jpeg_keeps_the_picture_and_which_way_up_it_is():
    cleaned = without_metadata(JPEG, "image/jpeg")
    assert b"SecretPhone" in JPEG
    assert b"SecretPhone" not in cleaned
    assert SIDEWAYS in cleaned
    picture = JPEG[JPEG.index(b"\xff\xdb") :]
    assert cleaned.endswith(picture)


def test_jpeg_drops_what_is_hidden_after_the_end_and_keeps_colours():
    motion_photo = JPEG[:2] + COLOUR_PROFILE + JPEG[2:] + b"video" + JPEG
    cleaned = without_metadata(motion_photo, "image/jpeg")
    assert COLOUR_PROFILE in cleaned
    assert b"SecretPhone" not in cleaned
    assert b"video" not in cleaned


def test_webp_loses_its_exif():
    cleaned = without_metadata(WEBP, "image/webp")
    assert b"SecretPhone" in WEBP
    assert b"SecretPhone" not in cleaned
    assert b"EXIF" not in cleaned
    assert int.from_bytes(cleaned[4:8], "little") == len(cleaned) - 8


@pytest.mark.parametrize("photo, content_type", [(JPEG, "image/jpeg"), (WEBP, "image/webp")])
def test_a_cut_off_photo_never_breaks_the_upload(photo, content_type):
    for length in range(len(photo)):
        cleaned = without_metadata(photo[:length], content_type)
        assert len(cleaned) <= length + 40


async def test_an_uploaded_photo_is_stored_without_its_position(client, buyer, media_root):  # noqa: F811
    response = await client.post(
        "/media/upload",
        headers={**auth_headers(buyer), "Idempotency-Key": "gps"},
        files={"file": ("p.jpg", JPEG, "image/jpeg")},
    )
    assert response.status_code == 201, response.text
    (stored,) = media_root.iterdir()
    assert b"SecretPhone" not in stored.read_bytes()
    assert response.json()["size_bytes"] == stored.stat().st_size

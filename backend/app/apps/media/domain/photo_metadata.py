"""Takes hidden details (GPS position, camera, time) out of an uploaded photo.

The apps shrink photos on the phone, but the camera package the mobile app uses
copies the GPS position into the smaller photo. Doing it here covers every app
version. The picture itself is not re-encoded.
"""

import struct

_SOI, _EOI, _SOS = 0xD8, 0xD9, 0xDA
_APP0, _APP1, _APP2, _APP14, _APP15, _COMMENT = 0xE0, 0xE1, 0xE2, 0xEE, 0xEF, 0xFE
_RESTARTS = range(0xD0, 0xD8)
_EXIF = b"Exif\x00\x00"
_COLOUR_PROFILE = b"ICC_PROFILE\x00"
_ORIENTATION_TAG = 0x0112


def without_metadata(content: bytes, content_type: str) -> bytes:
    """The same photo without its hidden details. Anything else comes back as it was."""
    if content_type == "image/jpeg" and content.startswith(b"\xff\xd8"):
        return _clean_jpeg(content)
    if content_type == "image/webp" and content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return _clean_webp(content)
    return content


def _clean_jpeg(content: bytes) -> bytes:
    kept = bytearray()
    orientation = 1
    at = 2
    while at + 1 < len(content):
        if content[at] != 0xFF:
            at += 1  # Stray bytes between parts; photo viewers skip them too.
            continue
        marker = content[at + 1]
        if marker == _EOI:
            break  # Phones hide a second photo or a video, with its own GPS, after the end.
        if marker == 0xFF:
            at += 1
            continue
        end = at + 2
        if marker not in _RESTARTS:
            if at + 4 > len(content):
                break
            end = at + 2 + int.from_bytes(content[at + 2 : at + 4], "big")
        data = content[at + 4 : end]
        if marker == _APP1 and data.startswith(_EXIF):
            orientation = _orientation(data[len(_EXIF) :])
        if marker == _SOS:
            end = _end_of_scan(content, end)
        if _is_needed(marker, data):
            kept += content[at:end]
        at = end
    upright = b"" if orientation == 1 else _orientation_only(orientation)
    return b"\xff\xd8" + upright + bytes(kept) + b"\xff\xd9"


def _is_needed(marker: int, data: bytes) -> bool:
    if marker == _COMMENT:
        return False
    if _APP0 <= marker <= _APP15:
        # JFIF, Adobe colour and the colour profile change how the photo looks.
        is_profile = marker == _APP2 and data.startswith(_COLOUR_PROFILE)
        return marker in (_APP0, _APP14) or is_profile
    return True


def _end_of_scan(content: bytes, at: int) -> int:
    """Picture data runs until a marker that is not an escaped 0xFF or a restart."""
    while (at := content.find(b"\xff", at)) != -1 and at + 1 < len(content):
        if content[at + 1] != 0 and content[at + 1] not in _RESTARTS:
            return at
        at += 2
    return len(content)


def _orientation(tiff: bytes) -> int:
    """Which way up the photo is (1 to 8); 1 when it isn't said."""
    order = {b"II": "<", b"MM": ">"}.get(tiff[:2])
    if order is None:
        return 1
    try:
        (start,) = struct.unpack_from(f"{order}I", tiff, 4)
        (count,) = struct.unpack_from(f"{order}H", tiff, start)
        for entry in range(start + 2, start + 2 + count * 12, 12):
            tag, _, _, value = struct.unpack_from(f"{order}HHIH", tiff, entry)
            if tag == _ORIENTATION_TAG:
                return value if 1 <= value <= 8 else 1
    except struct.error:
        pass
    return 1


def _orientation_only(orientation: int) -> bytes:
    tiff = b"MM\x00\x2a" + struct.pack(">IHHHIHHI", 8, 1, _ORIENTATION_TAG, 3, 1, orientation, 0, 0)
    data = _EXIF + tiff
    return b"\xff\xe1" + struct.pack(">H", len(data) + 2) + data


def _clean_webp(content: bytes) -> bytes:
    kept = bytearray()
    at = 12
    while at + 8 <= len(content):
        kind = content[at : at + 4]
        size = int.from_bytes(content[at + 4 : at + 8], "little")
        end = at + 8 + size + size % 2
        chunk = bytearray(content[at:end])
        if kind == b"VP8X" and len(chunk) > 8:
            chunk[8] &= ~0x0C & 0xFF  # Says "no EXIF, no XMP inside".
        if kind not in (b"EXIF", b"XMP "):
            kept += chunk
        at = end
    return b"RIFF" + (len(kept) + 4).to_bytes(4, "little") + b"WEBP" + bytes(kept)

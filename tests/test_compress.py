import numpy as np
import pytest

from oled_anim.compress import (
    decode_frames,
    dedupe_consecutive,
    encode_frames,
    rle_decode,
    rle_encode,
    write_compressed_header,
)
from oled_anim.packing import PACKING_CHOICES, pack_frame


def test_rle_round_trip():
    data = bytes([1, 1, 1, 2, 3, 3, 0, 0, 0, 0])
    assert rle_decode(rle_encode(data)) == data


def test_rle_long_run():
    data = bytes([7] * 600)
    encoded = rle_encode(data)
    assert len(encoded) < len(data)
    assert rle_decode(encoded) == data


def test_dedupe_consecutive():
    a = np.zeros((8, 8), dtype=np.uint8)
    b = np.ones((8, 8), dtype=np.uint8)
    unique, holds = dedupe_consecutive([a, a, a, b, a])
    assert len(unique) == 3
    assert holds == [3, 1, 1]


def make_frames():
    rng = np.random.default_rng(3)
    base = (rng.random((8, 8)) > 0.5).astype(np.uint8)
    other = 1 - base
    return [base, base, other, other, other, base]


@pytest.mark.parametrize("packing", PACKING_CHOICES)
def test_encode_decode_round_trip(packing):
    frames = make_frames()
    encoded = encode_frames(frames, packing)
    decoded = decode_frames(encoded)
    expected = [bytes(pack_frame(frame, packing)) for frame in frames]
    assert decoded == expected


def test_write_compressed_header(tmp_path):
    frames = make_frames()
    encoded = encode_frames(frames, "row-msb")
    path = tmp_path / "out.h"
    write_compressed_header(encoded, path, "row-msb", "gif_frames")
    text = path.read_text(encoding="utf-8")
    assert "#define GIF_FRAMES_FRAME_COUNT" in text
    assert "const uint32_t gif_frames_offsets" in text
    assert "const uint8_t gif_frames_data" in text

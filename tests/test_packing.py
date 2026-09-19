import numpy as np
import pytest

from oled_anim.packing import (
    PACKING_CHOICES,
    pack_frame,
    validate_packing,
)


def unpack_frame(packed, packing, height=64, width=128):
    frame = np.zeros((height, width), dtype=np.uint8)
    if packing.startswith("row-"):
        lsb_first = packing == "row-lsb"
        index = 0
        for y in range(height):
            for x in range(0, width, 8):
                value = packed[index]
                index += 1
                for bit in range(8):
                    if value & (1 << (bit if lsb_first else 7 - bit)):
                        frame[y, x + bit] = 1
    else:
        msb_first = packing == "page-msb"
        index = 0
        for page in range(0, height, 8):
            for x in range(width):
                value = packed[index]
                index += 1
                for bit in range(8):
                    if value & (1 << (7 - bit if msb_first else bit)):
                        frame[page + bit, x] = 1
    return frame


@pytest.mark.parametrize("packing", PACKING_CHOICES)
def test_round_trip(packing):
    rng = np.random.default_rng(0)
    frame = (rng.random((64, 128)) > 0.5).astype(np.uint8)
    packed = pack_frame(frame, packing)
    assert len(packed) == 128 * 64 // 8
    assert np.array_equal(unpack_frame(packed, packing), frame)


def test_row_msb_known_bytes():
    frame = np.zeros((8, 8), dtype=np.uint8)
    frame[0, 0] = 1
    frame[0, 7] = 1
    assert pack_frame(frame, "row-msb") == [0x81, 0, 0, 0, 0, 0, 0, 0]


def test_row_lsb_known_bytes():
    frame = np.zeros((8, 8), dtype=np.uint8)
    frame[0, 0] = 1
    frame[0, 7] = 1
    assert pack_frame(frame, "row-lsb") == [0x81, 0, 0, 0, 0, 0, 0, 0]


def test_page_lsb_known_bytes():
    frame = np.zeros((8, 8), dtype=np.uint8)
    frame[0, 0] = 1
    frame[7, 0] = 1
    assert pack_frame(frame, "page-lsb") == [0x81, 0, 0, 0, 0, 0, 0, 0]


def test_page_msb_known_bytes():
    frame = np.zeros((8, 8), dtype=np.uint8)
    frame[0, 0] = 1
    frame[7, 0] = 1
    assert pack_frame(frame, "page-msb") == [0x81, 0, 0, 0, 0, 0, 0, 0]


def test_validate_packing_rejects_unknown():
    with pytest.raises(ValueError):
        validate_packing("row-msb-ish")
    with pytest.raises(ValueError):
        pack_frame(np.zeros((8, 8), dtype=np.uint8), "bogus")

import re

import numpy as np
import pytest

from oled_anim.packing import pack_frame, write_header


def make_frames(count=3, height=64, width=128):
    rng = np.random.default_rng(1)
    return [(rng.random((height, width)) > 0.5).astype(np.uint8) for _ in range(count)]


def parse_header(path):
    text = path.read_text(encoding="utf-8")
    match = re.search(r"const uint8_t (\w+)\[(\d+)\]\[(\d+)\] = \{", text)
    assert match, "array declaration not found"
    symbol, frames, bytes_per_frame = (
        match.group(1),
        int(match.group(2)),
        int(match.group(3)),
    )
    values = [int(v, 16) for v in re.findall(r"0x([0-9A-Fa-f]{2})", text)]
    return symbol, frames, bytes_per_frame, values


def test_write_header_round_trip(tmp_path):
    frames = make_frames()
    path = tmp_path / "output.h"
    write_header(frames, path, "row-msb", "gif_frames")

    symbol, count, bytes_per_frame, values = parse_header(path)
    assert symbol == "gif_frames"
    assert count == len(frames)
    assert bytes_per_frame == 128 * 64 // 8
    assert len(values) == count * bytes_per_frame

    expected = [b for frame in frames for b in pack_frame(frame, "row-msb")]
    assert values == expected


def test_write_header_respects_symbol_and_packing(tmp_path):
    frames = make_frames(count=2)
    path = tmp_path / "boot.h"
    write_header(frames, path, "page-lsb", "boot_frames")

    symbol, _, _, values = parse_header(path)
    assert symbol == "boot_frames"
    expected = [b for frame in frames for b in pack_frame(frame, "page-lsb")]
    assert values == expected


def test_write_header_empty_raises(tmp_path):
    with pytest.raises(ValueError):
        write_header([], tmp_path / "empty.h", "row-msb", "x")

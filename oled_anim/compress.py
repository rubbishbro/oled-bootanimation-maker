"""Frame de-duplication, delta + RLE compression and compressed C headers.

The compressed container is designed to be decoded by the bundled C player
(``embedded/oled_anim_player.c``):

* consecutive identical frames are stored once with a ``hold`` count,
* frame 0 is stored raw,
* every following frame is ``RLE(XOR(frame, previous_frame))``.

RLE uses ``(count, value)`` byte pairs with ``count`` in ``1..255``.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import numpy as np

from .packing import pack_frame


def dedupe_consecutive(
    frames: Sequence[np.ndarray],
) -> tuple[list[np.ndarray], list[int]]:
    """Collapse runs of identical consecutive frames into a hold count."""
    unique: list[np.ndarray] = []
    holds: list[int] = []
    last_bytes: bytes | None = None
    for frame in frames:
        data = frame.tobytes()
        if unique and data == last_bytes:
            holds[-1] += 1
        else:
            unique.append(frame)
            holds.append(1)
            last_bytes = data
    return unique, holds


def rle_encode(data: bytes) -> bytes:
    out = bytearray()
    index = 0
    length = len(data)
    while index < length:
        value = data[index]
        run = 1
        while index + run < length and data[index + run] == value and run < 255:
            run += 1
        out.append(run)
        out.append(value)
        index += run
    return bytes(out)


def rle_decode(data: bytes) -> bytes:
    if len(data) % 2 != 0:
        raise ValueError("corrupt RLE payload: odd number of bytes")
    out = bytearray()
    for index in range(0, len(data), 2):
        count = data[index]
        value = data[index + 1]
        out.extend([value] * count)
    return bytes(out)


def encode_frames(frames: Sequence[np.ndarray], packing: str) -> dict[str, object]:
    """Encode frames into the delta+RLE container."""
    if not frames:
        raise ValueError("cannot compress an empty animation")

    unique, holds = dedupe_consecutive(frames)
    packed = [bytes(pack_frame(frame, packing)) for frame in unique]
    frame_bytes = len(packed[0])

    payloads: list[bytes] = []
    previous: bytes | None = None
    for index, current in enumerate(packed):
        if index == 0:
            payloads.append(current)
        else:
            assert previous is not None
            delta = bytes(a ^ b for a, b in zip(current, previous))
            payloads.append(rle_encode(delta))
        previous = current

    offsets: list[int] = []
    total = 0
    for payload in payloads:
        offsets.append(total)
        total += len(payload)
    offsets.append(total)

    return {
        "unique": len(unique),
        "total": sum(holds),
        "holds": holds,
        "payloads": payloads,
        "offsets": offsets,
        "data_size": total,
        "frame_bytes": frame_bytes,
        "width": frames[0].shape[1],
        "height": frames[0].shape[0],
    }


def decode_frames(encoded: dict[str, object]) -> list[bytes]:
    """Decode a container back into raw packed frames (for tests/tools)."""
    payloads = encoded["payloads"]
    holds = encoded["holds"]
    frame_bytes = encoded["frame_bytes"]
    assert isinstance(payloads, list) and isinstance(holds, list)
    assert isinstance(frame_bytes, int)

    frames: list[bytes] = []
    previous: bytes | None = None
    for index, payload in enumerate(payloads):
        if index == 0:
            raw = payload
        else:
            assert previous is not None
            delta = rle_decode(payload)
            if len(delta) != frame_bytes:
                raise ValueError("decoded frame has an unexpected size")
            raw = bytes(a ^ b for a, b in zip(previous, delta))
        previous = raw
        frames.extend([raw] * holds[index])
    return frames


def write_compressed_header(
    encoded: dict[str, object],
    output_path: str | Path,
    packing: str,
    symbol: str,
) -> None:
    unique = int(encoded["unique"])
    total = int(encoded["total"])
    holds = encoded["holds"]
    offsets = encoded["offsets"]
    payloads = encoded["payloads"]
    data_size = int(encoded["data_size"])
    frame_bytes = int(encoded["frame_bytes"])
    width = int(encoded["width"])
    height = int(encoded["height"])

    assert isinstance(holds, list) and isinstance(offsets, list)
    assert isinstance(payloads, list)
    data = b"".join(payloads)
    assert len(data) == data_size
    macro = symbol.upper()

    with open(output_path, "w", encoding="utf-8", newline="\n") as header:
        header.write("// Auto-generated compressed OLED animation data\n")
        header.write(
            f"// {width}x{height}, {unique} unique frames ({total} total), "
            f"packing: {packing}, delta+RLE\n"
        )
        header.write(f"#define {macro}_WIDTH {width}\n")
        header.write(f"#define {macro}_HEIGHT {height}\n")
        header.write(f"#define {macro}_FRAME_BYTES {frame_bytes}\n")
        header.write(f"#define {macro}_FRAME_COUNT {unique}\n")
        header.write(f"#define {macro}_TOTAL_FRAMES {total}\n\n")

        header.write(f"const uint16_t {symbol}_hold[{unique}] = {{\n")
        _write_values(header, holds, fmt="{}", per_line=16)
        header.write("};\n\n")

        header.write(f"const uint32_t {symbol}_offsets[{unique + 1}] = {{\n")
        _write_values(header, offsets, fmt="{}", per_line=8)
        header.write("};\n\n")

        header.write(f"const uint8_t {symbol}_data[{data_size}] = {{\n")
        _write_values(header, data, fmt="0x{:02X}", per_line=16)
        header.write("};\n")


def _write_values(header, values, fmt: str, per_line: int) -> None:
    items = list(values)
    for offset in range(0, len(items), per_line):
        chunk = items[offset : offset + per_line]
        line = ", ".join(fmt.format(value) for value in chunk)
        header.write(f"    {line},\n")

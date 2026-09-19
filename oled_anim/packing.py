"""Packing and export helpers for monochrome OLED animation data.

This module has no MoviePy dependency so that it can be reused by both the
video pipeline (``oled_anim.video``) and the GIF pipeline (``oled_anim.gif``).
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from pathlib import Path

import numpy as np
from PIL import Image

DEFAULT_SIZE = (128, 64)
PACKING_CHOICES = ("row-msb", "row-lsb", "page-lsb", "page-msb")

# Human friendly hints shown in ``--help`` and reported in generated headers.
PACKING_DESCRIPTIONS = {
    "row-msb": "row-major, bit7 is the leftmost pixel (Adafruit GFX style)",
    "row-lsb": "row-major, bit0 is the leftmost pixel (XBM style)",
    "page-lsb": "8 vertical pixels per byte, bit0 on top (SSD1306 native)",
    "page-msb": "8 vertical pixels per byte, bit7 on top",
}


def pack_frame(frame: np.ndarray, packing: str) -> list[int]:
    """Pack a 1-bit frame into bytes.

    ``row-msb`` preserves the original script's format.
    ``row-lsb`` is suitable for common XBM-style data.
    ``page-lsb`` packs 8 vertical pixels per byte, common for SSD1306 page data.
    ``page-msb`` is the same layout with the vertical bit order reversed.
    """
    if packing not in PACKING_CHOICES:
        raise ValueError(f"unsupported packing: {packing}")

    height, width = frame.shape
    result: list[int] = []

    if packing.startswith("row-"):
        lsb_first = packing == "row-lsb"
        for y in range(height):
            for x in range(0, width, 8):
                value = 0
                for bit in range(8):
                    if frame[y, x + bit]:
                        value |= 1 << (bit if lsb_first else 7 - bit)
                result.append(value)
        return result

    msb_first = packing == "page-msb"
    for page in range(0, height, 8):
        for x in range(width):
            value = 0
            for bit in range(8):
                if frame[page + bit, x]:
                    value |= 1 << (7 - bit if msb_first else bit)
            result.append(value)
    return result


def save_binary_gif(
    frames: Iterable[np.ndarray],
    output_path: str | Path,
    fps: float,
) -> None:
    """Write the black/white frames to a preview GIF.

    Note: the GIF encoder merges consecutive identical frames (extending the
    previous frame's duration), so the encoded frame count may be lower than
    the number of frames in the C header. Playback timing is preserved.
    """
    images = [Image.fromarray((frame * 255).astype(np.uint8)) for frame in frames]
    if not images:
        raise ValueError("cannot save an empty animation")
    images[0].save(
        str(output_path),
        save_all=True,
        append_images=images[1:],
        duration=max(1, round(1000 / fps)),
        loop=0,
        optimize=False,
    )


def write_header(
    frames: Sequence[np.ndarray],
    output_path: str | Path,
    packing: str,
    symbol: str,
) -> None:
    """Write the packed animation as a C ``uint8_t`` array header."""
    frame_list = list(frames)
    if not frame_list:
        raise ValueError("cannot write an empty animation")

    height, width = frame_list[0].shape
    bytes_per_frame = width * height // 8
    packed_frames = [pack_frame(frame, packing) for frame in frame_list]
    if any(len(frame) != bytes_per_frame for frame in packed_frames):
        raise ValueError("packed frame size does not match the target dimensions")

    with open(output_path, "w", encoding="utf-8", newline="\n") as header:
        header.write("// Auto-generated monochrome OLED animation data\n")
        header.write(
            f"// {width}x{height}, {len(frame_list)} frames, packing: {packing}\n"
        )
        header.write(
            f"const uint8_t {symbol}[{len(frame_list)}][{bytes_per_frame}] = {{\n"
        )
        for frame in packed_frames:
            header.write("  {\n")
            for offset in range(0, bytes_per_frame, 16):
                values = ", ".join(
                    f"0x{value:02X}" for value in frame[offset : offset + 16]
                )
                header.write(f"    {values},\n")
            header.write("  },\n")
        header.write("};\n")


def validate_packing(packing: str) -> None:
    if packing not in PACKING_CHOICES:
        raise ValueError(f"unsupported packing: {packing}")

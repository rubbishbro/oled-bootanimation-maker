"""Alternative output formats: raw binary, PNG sequence and ASCII preview."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import numpy as np
from PIL import Image

from .packing import pack_frame


def frames_to_bytes(frames: Sequence[np.ndarray], packing: str) -> bytes:
    data = bytearray()
    for frame in frames:
        data.extend(pack_frame(frame, packing))
    return bytes(data)


def write_binary(
    frames: Sequence[np.ndarray], output_path: str | Path, packing: str
) -> int:
    data = frames_to_bytes(frames, packing)
    Path(output_path).write_bytes(data)
    return len(data)


def write_png_sequence(
    frames: Sequence[np.ndarray],
    directory: str | Path,
    prefix: str = "frame",
) -> int:
    target = Path(directory)
    target.mkdir(parents=True, exist_ok=True)
    for index, frame in enumerate(frames):
        image = Image.fromarray((frame * 255).astype(np.uint8))
        image.save(target / f"{prefix}_{index:04d}.png")
    return len(frames)


def frame_to_ascii(frame: np.ndarray, on: str = "#", off: str = " ") -> str:
    return "\n".join("".join(on if pixel else off for pixel in row) for row in frame)


def write_ascii(
    frames: Sequence[np.ndarray],
    output_path: str | Path,
    on: str = "#",
    off: str = " ",
) -> None:
    lines: list[str] = []
    for index, frame in enumerate(frames):
        lines.append(f"// frame {index}")
        lines.append(frame_to_ascii(frame, on, off))
        lines.append("")
    Path(output_path).write_text("\n".join(lines), encoding="utf-8")

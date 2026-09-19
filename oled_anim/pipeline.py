"""Shared frame processing and output stage."""

from __future__ import annotations

import dataclasses
from pathlib import Path

import numpy as np

from . import compress, outputs
from .image_ops import apply_orientation, apply_tone, binarize
from .options import RenderOptions
from .packing import save_binary_gif, write_header


def _ensure_parent(path: str | Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)


def process_frame(gray: np.ndarray, options: RenderOptions) -> np.ndarray:
    """Tone-map, binarize and orient a single grayscale frame."""
    toned = apply_tone(
        gray,
        brightness=options.brightness,
        contrast=options.contrast,
        gamma=options.gamma,
        invert=options.invert,
    )
    binary = binarize(
        toned,
        threshold=options.threshold,
        auto_threshold=options.auto_threshold,
        dither=options.dither,
    )
    return apply_orientation(binary, rotate=options.rotate, flip=options.flip)


def render_frames(
    gray_frames: list[np.ndarray], options: RenderOptions
) -> list[np.ndarray]:
    return [process_frame(frame, options) for frame in gray_frames]


def emit_outputs(
    frames: list[np.ndarray],
    options: RenderOptions,
    fps: float,
) -> None:
    """Write every requested output and report size estimates."""
    if not frames:
        raise ValueError("cannot write an empty animation")

    height, width = frames[0].shape
    raw_bytes = len(frames) * width * height // 8

    _ensure_parent(options.output_header)
    _ensure_parent(options.output_gif)
    write_header(frames, options.output_header, options.packing, options.symbol)
    save_binary_gif(frames, options.output_gif, fps)

    if options.output_bin:
        _ensure_parent(options.output_bin)
        written = outputs.write_binary(frames, options.output_bin, options.packing)
        if not options.quiet:
            print(f"Wrote {options.output_bin} ({written} bytes)")

    if options.output_png_dir:
        count = outputs.write_png_sequence(frames, options.output_png_dir)
        if not options.quiet:
            print(f"Wrote {count} PNG frames to {options.output_png_dir}")

    if options.output_ascii:
        _ensure_parent(options.output_ascii)
        outputs.write_ascii(frames, options.output_ascii)
        if not options.quiet:
            print(f"Wrote ASCII preview: {options.output_ascii}")

    if options.print_ascii:
        middle = frames[len(frames) // 2]
        print(outputs.frame_to_ascii(middle))

    compressed_size = None
    if options.output_compressed:
        _ensure_parent(options.output_compressed)
        encoded = compress.encode_frames(frames, options.packing)
        compress.write_compressed_header(
            encoded, options.output_compressed, options.packing, options.symbol
        )
        compressed_size = int(encoded["data_size"])
        if not options.quiet:
            unique = int(encoded["unique"])
            print(
                f"Wrote {options.output_compressed} "
                f"({unique} unique frames, {compressed_size} bytes)"
            )

    if not options.quiet:
        print(
            f"Generated {len(frames)} frames ({width}x{height}) "
            f"at {fps:g} FPS: {options.output_header}"
        )
        print(f"Uncompressed data: {raw_bytes} bytes")
        if compressed_size is not None:
            ratio = compressed_size / raw_bytes * 100 if raw_bytes else 0.0
            print(
                f"Compressed data:   {compressed_size} bytes " f"({ratio:.1f}% of raw)"
            )


def derive_outputs(
    output_dir: str | Path, stem: str, options: RenderOptions
) -> RenderOptions:
    """Clone options with per-input output paths under ``output_dir``."""
    base = Path(output_dir)
    cloned = dataclasses.replace(
        options,
        output_header=str(base / f"{stem}.h"),
        output_gif=str(base / f"{stem}.gif"),
    )
    if options.output_bin:
        cloned.output_bin = str(base / f"{stem}.bin")
    if options.output_png_dir:
        cloned.output_png_dir = str(base / f"{stem}_frames")
    if options.output_ascii:
        cloned.output_ascii = str(base / f"{stem}.txt")
    if options.output_compressed:
        cloned.output_compressed = str(base / f"{stem}_compressed.h")
    return cloned

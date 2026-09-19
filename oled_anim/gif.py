"""GIF -> monochrome OLED animation pipeline."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

from .options import (
    add_render_arguments,
    render_options_from_args,
    resolve_preset,
)
from .pipeline import derive_outputs, emit_outputs, render_frames
from .progress import Progress

FIT_CHOICES = ("pad", "crop", "stretch")


def resize_with_padding(
    image: Image.Image,
    target_size: tuple[int, int],
) -> Image.Image:
    """Scale preserving aspect ratio, then center on a black canvas."""
    original_size = image.size
    ratio = min(target_size[0] / original_size[0], target_size[1] / original_size[1])
    new_size = (
        max(1, round(original_size[0] * ratio)),
        max(1, round(original_size[1] * ratio)),
    )
    resized = image.resize(new_size, Image.Resampling.LANCZOS).convert("RGB")
    canvas = Image.new("RGB", target_size, (0, 0, 0))
    position = (
        (target_size[0] - new_size[0]) // 2,
        (target_size[1] - new_size[1]) // 2,
    )
    canvas.paste(resized, position)
    return canvas


def _crop_to_aspect(image: Image.Image, target_size: tuple[int, int]) -> Image.Image:
    """Center-crop the source to the target aspect ratio."""
    target_ratio = target_size[0] / target_size[1]
    width, height = image.size
    source_ratio = width / height
    if source_ratio > target_ratio:
        new_width = max(1, round(height * target_ratio))
        left = (width - new_width) // 2
        return image.crop((left, 0, left + new_width, height))
    new_height = max(1, round(width / target_ratio))
    top = (height - new_height) // 2
    return image.crop((0, top, width, top + new_height))


def prepare_rgb_frame(
    image: Image.Image,
    target_size: tuple[int, int],
    fit: str = "pad",
) -> Image.Image:
    if fit == "pad":
        return resize_with_padding(image, target_size)
    if fit == "stretch":
        return image.convert("RGB").resize(target_size, Image.Resampling.LANCZOS)
    if fit == "crop":
        return _crop_to_aspect(image.convert("RGB"), target_size).resize(
            target_size, Image.Resampling.LANCZOS
        )
    raise ValueError(f"unsupported fit mode: {fit}")


def load_gif_frames(input_path: str | Path) -> list[Image.Image]:
    frames: list[Image.Image] = []
    with Image.open(input_path) as source:
        try:
            while True:
                frames.append(source.copy().convert("RGB"))
                source.seek(source.tell() + 1)
        except EOFError:
            pass
    if not frames:
        raise ValueError(f"no frames found in {input_path}")
    return frames


def sample_frames(frames: list[Image.Image], count: int) -> list[Image.Image]:
    total = len(frames)
    if count <= 0:
        raise ValueError("frames must be greater than 0")
    if count >= total:
        return frames
    return [frames[int(i * total / count)] for i in range(count)]


def generate_from_gif(
    input_gif: str | Path,
    options,
    frame_count: int = 30,
    fit: str = "pad",
) -> list[np.ndarray]:
    """Full GIF -> processed frames -> all outputs pipeline."""
    if not 0 <= options.threshold <= 255:
        raise ValueError("threshold must be between 0 and 255")
    if not options.symbol.isidentifier():
        raise ValueError("symbol must be a valid C identifier")
    if fit not in FIT_CHOICES:
        raise ValueError(f"unsupported fit mode: {fit}")

    source_frames = load_gif_frames(input_gif)
    sampled = sample_frames(source_frames, frame_count)
    reporter = Progress(len(sampled), enabled=options.progress, prefix="Frames")
    gray_frames: list[np.ndarray] = []
    for index, image in enumerate(sampled):
        prepared = prepare_rgb_frame(image, options.target_size, fit)
        gray_frames.append(np.asarray(prepared.convert("L"), dtype=np.uint8))
        reporter.update(index + 1)
    reporter.close()

    frames = render_frames(gray_frames, options)
    emit_outputs(frames, options, fps=30)
    return frames


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--input",
        nargs="+",
        default=["examples/input.gif"],
        help="one or more input GIF paths",
    )
    parser.add_argument(
        "--frames", type=int, default=30, help="number of frames to sample"
    )
    parser.add_argument(
        "--fit",
        choices=FIT_CHOICES,
        default="pad",
        help="how to map the source into the target size",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="write per-input named outputs here (enables batch mode)",
    )
    parser.add_argument("--config", default=None, help="TOML configuration file")
    add_render_arguments(parser)


def run(args: argparse.Namespace) -> None:
    resolve_preset(args)
    options = render_options_from_args(args)

    inputs = list(args.input)
    batch = len(inputs) > 1 or args.output_dir is not None
    for path in inputs:
        current = options
        if batch:
            output_dir = args.output_dir or "."
            current = derive_outputs(output_dir, Path(path).stem, options)
        generate_from_gif(
            path,
            current,
            frame_count=args.frames,
            fit=args.fit,
        )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Convert a GIF to monochrome OLED animation data",
    )
    add_arguments(parser)
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    try:
        run(args)
    except (OSError, ValueError) as exc:
        raise SystemExit(f"error: {exc}") from exc


if __name__ == "__main__":
    main()

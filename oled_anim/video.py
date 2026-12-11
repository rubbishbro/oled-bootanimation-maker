"""Video -> monochrome OLED animation pipeline."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from .image_ops import letterbox_gray
from .options import (
    add_render_arguments,
    render_options_from_args,
    resolve_preset,
)
from .pipeline import derive_outputs, emit_outputs, render_frames
from .progress import Progress

FIT_CHOICES = ("crop", "pad", "stretch")


def validate_options(
    fps: float,
    seconds: float,
    start: float,
    frame_count: int | None,
    target_size: tuple[int, int],
    crop_size: tuple[int, int],
) -> None:
    if fps <= 0:
        raise ValueError("fps must be greater than 0")
    if seconds <= 0:
        raise ValueError("seconds must be greater than 0")
    if start < 0:
        raise ValueError("start must not be negative")
    if frame_count is not None and frame_count <= 0:
        raise ValueError("frames must be greater than 0")
    if target_size[0] <= 0 or target_size[1] <= 0:
        raise ValueError("target width and height must be greater than 0")
    if crop_size[0] <= 0 or crop_size[1] <= 0:
        raise ValueError("crop width and height must be greater than 0")


def to_gray(frame: np.ndarray) -> np.ndarray:
    gray = np.dot(frame[..., :3], [0.299, 0.587, 0.114])
    return gray.astype(np.uint8)


def _crop_box(
    source_size: tuple[int, int],
    crop_size: tuple[int, int],
    offset: tuple[int, int] | None,
) -> tuple[float, float, float, float]:
    width, height = source_size
    crop_width, crop_height = crop_size
    if crop_width > width or crop_height > height:
        raise ValueError(
            f"crop size {crop_size} is larger than video size {source_size}"
        )
    if offset is None:
        x1 = (width - crop_width) / 2
        y1 = (height - crop_height) / 2
    else:
        x1 = float(offset[0])
        y1 = float(offset[1])
        if not 0 <= x1 <= width - crop_width:
            raise ValueError("crop x offset is outside the video")
        if not 0 <= y1 <= height - crop_height:
            raise ValueError("crop y offset is outside the video")
    return x1, y1, x1 + crop_width, y1 + crop_height


def _fit_size(
    source_size: tuple[int, int], target_size: tuple[int, int]
) -> tuple[int, int]:
    width, height = source_size
    target_width, target_height = target_size
    ratio = min(target_width / width, target_height / height)
    return max(1, round(width * ratio)), max(1, round(height * ratio))


def extract_gray_frames(
    input_path: str | Path,
    start: float,
    seconds: float,
    fps: float,
    frame_count: int | None,
    target_size: tuple[int, int],
    fit: str = "crop",
    crop_size: tuple[int, int] = (1024, 512),
    crop_offset: tuple[int, int] | None = None,
    progress: bool = True,
) -> list[np.ndarray]:
    """Extract grayscale frames at 0, 1/fps, ... over the available interval."""
    # Imported lazily so the GIF pipeline works without the MoviePy extra.
    from .moviepy_compat import VideoFileClip, crop, resize, subclip

    if fit not in FIT_CHOICES:
        raise ValueError(f"unsupported fit mode: {fit}")

    with VideoFileClip(str(input_path)) as source:
        if start >= source.duration:
            raise ValueError(
                f"start ({start}s) is outside the video duration "
                f"({source.duration:.3f}s)"
            )

        actual_seconds = min(seconds, source.duration - start)
        if actual_seconds <= 0:
            raise ValueError("the requested time range does not contain any video")

        if frame_count is None:
            frame_count = max(1, round(actual_seconds * fps))
        elif frame_count > 1 and (frame_count - 1) / fps >= actual_seconds:
            raise ValueError(
                "frames/fps exceeds the requested seconds; "
                "use a larger --seconds value or fewer --frames"
            )

        clip = subclip(source, start, start + actual_seconds)
        source_size = clip.size
        pad = False
        if fit == "crop":
            x1, y1, x2, y2 = _crop_box(source_size, crop_size, crop_offset)
            clip = crop(clip, x1=x1, y1=y1, x2=x2, y2=y2)
            clip = resize(clip, target_size)
        elif fit == "stretch":
            clip = resize(clip, target_size)
        else:  # pad
            clip = resize(clip, _fit_size(source_size, target_size))
            pad = True

        reporter = Progress(frame_count, enabled=progress, prefix="Frames")
        frames: list[np.ndarray] = []
        for index in range(frame_count):
            gray = to_gray(clip.get_frame(index / fps))
            if pad:
                gray = letterbox_gray(gray, target_size)
            frames.append(gray)
            reporter.update(index + 1)
        reporter.close()
        return frames


def generate_from_video(
    input_video: str | Path,
    options,
    fps: float = 30,
    seconds: float = 10,
    start: float = 0,
    frame_count: int | None = None,
    fit: str = "crop",
    crop_size: tuple[int, int] = (1024, 512),
    crop_offset: tuple[int, int] | None = None,
) -> list[np.ndarray]:
    """Extract, process and export an animation from a video."""
    validate_options(fps, seconds, start, frame_count, options.target_size, crop_size)
    if not 0 <= options.threshold <= 255:
        raise ValueError("threshold must be between 0 and 255")
    if not options.symbol.isidentifier():
        raise ValueError("symbol must be a valid C identifier")

    gray_frames = extract_gray_frames(
        input_video,
        start,
        seconds,
        fps,
        frame_count,
        options.target_size,
        fit=fit,
        crop_size=crop_size,
        crop_offset=crop_offset,
        progress=options.progress,
    )
    frames = render_frames(gray_frames, options)
    emit_outputs(frames, options, fps)
    return frames


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--input",
        nargs="+",
        default=["samples/2560x1280.mp4"],
        help="one or more input video paths",
    )
    parser.add_argument("--fps", type=float, default=30, help="output/playback FPS")
    parser.add_argument("--seconds", type=float, default=10, help="duration to extract")
    parser.add_argument("--start", type=float, default=0, help="start time in seconds")
    parser.add_argument(
        "--frames",
        type=int,
        default=None,
        help="exact output frame count; defaults to round(seconds * fps)",
    )
    parser.add_argument(
        "--fit",
        choices=FIT_CHOICES,
        default="crop",
        help="how to map the source into the target size",
    )
    parser.add_argument("--crop-width", type=int, default=1024)
    parser.add_argument("--crop-height", type=int, default=512)
    parser.add_argument(
        "--crop-x", type=int, default=None, help="crop left offset (default: center)"
    )
    parser.add_argument(
        "--crop-y", type=int, default=None, help="crop top offset (default: center)"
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
        generate_from_video(
            path,
            current,
            fps=args.fps,
            seconds=args.seconds,
            start=args.start,
            frame_count=args.frames,
            fit=args.fit,
            crop_size=(args.crop_width, args.crop_height),
            crop_offset=(
                None
                if args.crop_x is None or args.crop_y is None
                else (args.crop_x, args.crop_y)
            ),
        )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Convert a video to monochrome OLED animation data",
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

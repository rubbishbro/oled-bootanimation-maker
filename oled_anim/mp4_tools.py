"""Video helper tools: export a small GIF and center-crop a video."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np


def mp4_to_gif(
    input_path: str | Path,
    output_path: str | Path = "example_128x64.gif",
    start: float = 0.0,
    seconds: float = 10.0,
    fps: float = 30.0,
    size: tuple[int, int] = (128, 64),
) -> None:
    """Export a short, downscaled grayscale GIF."""
    from .moviepy_compat import VideoFileClip, image_transform, resize, subclip

    def to_gray(frame: np.ndarray) -> np.ndarray:
        gray = np.dot(frame[..., :3], [0.299, 0.587, 0.114])
        return np.repeat(gray[..., np.newaxis], 3, axis=2).astype(np.uint8)

    with VideoFileClip(str(input_path)) as source:
        duration = source.duration
        if start >= duration:
            raise ValueError(
                f"start ({start}s) is outside the video duration ({duration:.3f}s)"
            )
        end = min(start + seconds, duration)
        clip = subclip(source, start, end)
        clip = resize(clip, size)
        clip = image_transform(clip, to_gray)
        clip.write_gif(str(output_path), fps=fps, logger=None)
    print(f"Wrote {output_path}")


def crop_center_video(
    input_path: str | Path,
    output_path: str | Path = "center_crop.mp4",
    width: int = 1024,
    height: int = 512,
    start: float = 0.0,
    end: float | None = None,
) -> None:
    """Crop the center of a video to a target resolution and re-encode it."""
    from .moviepy_compat import VideoFileClip, crop, subclip

    with VideoFileClip(str(input_path)) as source:
        duration = source.duration
        if start >= duration:
            raise ValueError(
                f"start ({start}s) is outside the video duration ({duration:.3f}s)"
            )
        end_time = min(end, duration) if end is not None else duration
        if end_time <= start:
            raise ValueError("end must be greater than start")

        clip = subclip(source, start, end_time)
        source_width, source_height = clip.size
        if width > source_width or height > source_height:
            raise ValueError(
                f"crop size {(width, height)} is larger than video size "
                f"{(source_width, source_height)}"
            )

        x1 = (source_width - width) / 2
        y1 = (source_height - height) / 2
        clip = crop(clip, x1=x1, y1=y1, x2=x1 + width, y2=y1 + height)
        clip.write_videofile(
            str(output_path),
            codec="libx264",
            audio_codec="aac",
            fps=clip.fps,
            logger=None,
        )
    print(f"Wrote {output_path}")


def add_gif_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--input", default="samples/2560x1280.mp4", help="input video path"
    )
    parser.add_argument(
        "--output", default="example_128x64.gif", help="output GIF path"
    )
    parser.add_argument(
        "--start", type=float, default=0.0, help="start time in seconds"
    )
    parser.add_argument(
        "--seconds", type=float, default=10.0, help="duration to export"
    )
    parser.add_argument("--fps", type=float, default=30.0, help="GIF frame rate")
    parser.add_argument("--width", type=int, default=128, help="output width")
    parser.add_argument("--height", type=int, default=64, help="output height")


def run_mp4_to_gif(args: argparse.Namespace) -> None:
    mp4_to_gif(
        input_path=args.input,
        output_path=args.output,
        start=args.start,
        seconds=args.seconds,
        fps=args.fps,
        size=(args.width, args.height),
    )


def add_cut_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--input", default="samples/2560x1280.mp4", help="input video path"
    )
    parser.add_argument("--output", default="center_crop.mp4", help="output video path")
    parser.add_argument("--width", type=int, default=1024, help="crop width")
    parser.add_argument("--height", type=int, default=512, help="crop height")
    parser.add_argument(
        "--start", type=float, default=0.0, help="start time in seconds"
    )
    parser.add_argument("--end", type=float, default=None, help="end time in seconds")


def run_mp4_cut(args: argparse.Namespace) -> None:
    crop_center_video(
        input_path=args.input,
        output_path=args.output,
        width=args.width,
        height=args.height,
        start=args.start,
        end=args.end,
    )

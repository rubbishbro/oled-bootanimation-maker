"""Shared rendering options, presets and command line helpers."""

from __future__ import annotations

import argparse
from dataclasses import dataclass

from .image_ops import DITHER_CHOICES
from .packing import DEFAULT_SIZE, PACKING_CHOICES

FLIP_CHOICES = ("none", "h", "v", "both")
ROTATE_CHOICES = (0, 90, 180, 270)

# Controller presets. Values are applied only when the matching option was not
# given explicitly on the command line.
PRESETS: dict[str, dict[str, object]] = {
    "ssd1306": {"packing": "page-lsb", "width": 128, "height": 64},
    "sh1106": {"packing": "page-lsb", "width": 128, "height": 64},
    "ssd1309": {"packing": "page-lsb", "width": 128, "height": 64},
    "u8g2-xbm": {"packing": "row-lsb", "width": 128, "height": 64},
    "adafruit": {"packing": "row-msb", "width": 128, "height": 64},
}


@dataclass
class RenderOptions:
    width: int = DEFAULT_SIZE[0]
    height: int = DEFAULT_SIZE[1]
    packing: str = "row-msb"
    symbol: str = "gif_frames"
    threshold: int = 128
    auto_threshold: bool = False
    dither: str = "none"
    brightness: float = 1.0
    contrast: float = 1.0
    gamma: float = 1.0
    invert: bool = False
    rotate: int = 0
    flip: str = "none"
    output_header: str = "output.h"
    output_gif: str = "binary.gif"
    output_bin: str | None = None
    output_png_dir: str | None = None
    output_ascii: str | None = None
    output_compressed: str | None = None
    print_ascii: bool = False
    progress: bool = True
    quiet: bool = False

    @property
    def target_size(self) -> tuple[int, int]:
        return (self.width, self.height)


def add_render_arguments(parser: argparse.ArgumentParser) -> None:
    """Add options shared by the video and GIF pipelines."""
    parser.add_argument(
        "--preset",
        choices=("none", *sorted(PRESETS)),
        default="none",
        help="controller preset; explicit options win over the preset",
    )
    parser.add_argument(
        "--width",
        type=int,
        default=None,
        help=f"OLED width (default: {DEFAULT_SIZE[0]})",
    )
    parser.add_argument(
        "--height",
        type=int,
        default=None,
        help=f"OLED height (default: {DEFAULT_SIZE[1]})",
    )
    parser.add_argument(
        "--packing",
        choices=PACKING_CHOICES,
        default=None,
        help="byte layout; row-msb preserves the original script",
    )
    parser.add_argument("--symbol", default="gif_frames", help="C array symbol name")
    parser.add_argument(
        "--threshold", type=int, default=128, help="binarization threshold"
    )
    parser.add_argument(
        "--auto-threshold",
        action="store_true",
        help="compute the threshold with Otsu's method",
    )
    parser.add_argument(
        "--dither",
        choices=DITHER_CHOICES,
        default="none",
        help="dithering method (bayer ignores --threshold)",
    )
    parser.add_argument("--brightness", type=float, default=1.0)
    parser.add_argument("--contrast", type=float, default=1.0)
    parser.add_argument("--gamma", type=float, default=1.0)
    parser.add_argument("--invert", action="store_true", help="invert black/white")
    parser.add_argument("--rotate", type=int, choices=ROTATE_CHOICES, default=0)
    parser.add_argument("--flip", choices=FLIP_CHOICES, default="none")
    parser.add_argument("--output-header", default="output.h")
    parser.add_argument("--output-gif", default="binary.gif")
    parser.add_argument("--output-bin", default=None, help="write raw packed bytes")
    parser.add_argument(
        "--output-png-dir", default=None, help="write a per-frame PNG sequence"
    )
    parser.add_argument("--output-ascii", default=None, help="write an ASCII preview")
    parser.add_argument("--print-ascii", action="store_true", help="print a frame")
    parser.add_argument(
        "--output-compressed",
        default=None,
        help="write a delta+RLE compressed C header",
    )
    parser.add_argument(
        "--no-progress", action="store_true", help="disable the progress display"
    )
    parser.add_argument("--quiet", action="store_true", help="suppress status output")


def resolve_preset(args: argparse.Namespace) -> None:
    """Fill unset width/height/packing from the selected preset or defaults."""
    preset = PRESETS.get(getattr(args, "preset", "none"), {})
    for key, value in preset.items():
        if getattr(args, key, None) is None:
            setattr(args, key, value)
    if getattr(args, "width", None) is None:
        args.width = DEFAULT_SIZE[0]
    if getattr(args, "height", None) is None:
        args.height = DEFAULT_SIZE[1]
    if getattr(args, "packing", None) is None:
        args.packing = "row-msb"


def render_options_from_args(args: argparse.Namespace) -> RenderOptions:
    return RenderOptions(
        width=args.width,
        height=args.height,
        packing=args.packing,
        symbol=args.symbol,
        threshold=args.threshold,
        auto_threshold=args.auto_threshold,
        dither=args.dither,
        brightness=args.brightness,
        contrast=args.contrast,
        gamma=args.gamma,
        invert=args.invert,
        rotate=args.rotate,
        flip=args.flip,
        output_header=args.output_header,
        output_gif=args.output_gif,
        output_bin=args.output_bin,
        output_png_dir=args.output_png_dir,
        output_ascii=args.output_ascii,
        output_compressed=args.output_compressed,
        print_ascii=args.print_ascii,
        progress=not args.no_progress,
        quiet=args.quiet,
    )

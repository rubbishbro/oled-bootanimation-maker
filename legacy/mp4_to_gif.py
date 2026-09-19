"""Legacy wrapper around ``oled_anim.mp4_tools``.

Deprecated: prefer the installed command::

    oled-bootanim mp4-to-gif --input samples/2560x1280.mp4 --seconds 10
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from oled_anim import mp4_tools  # noqa: E402


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Export a downscaled grayscale GIF from a video"
    )
    mp4_tools.add_gif_arguments(parser)
    args = parser.parse_args(argv)
    try:
        mp4_tools.run_mp4_to_gif(args)
    except (OSError, ValueError) as exc:
        raise SystemExit(f"error: {exc}") from exc


if __name__ == "__main__":
    main()

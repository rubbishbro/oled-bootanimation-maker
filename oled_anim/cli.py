"""Command line interface for the OLED animation generator."""

from __future__ import annotations

import argparse

from . import __version__, gif, mp4_tools, video
from .config import config_for_command, load_config


def _missing_moviepy(exc: ImportError) -> SystemExit:
    return SystemExit(
        "error: MoviePy is required for video inputs. "
        "Install it with: pip install 'oled-bootanim[video]'\n"
        f"(original error: {exc})"
    )


def _run_video(args: argparse.Namespace) -> None:
    try:
        video.run(args)
    except ImportError as exc:
        raise _missing_moviepy(exc) from exc


def _run_mp4_to_gif(args: argparse.Namespace) -> None:
    try:
        mp4_tools.run_mp4_to_gif(args)
    except ImportError as exc:
        raise _missing_moviepy(exc) from exc


def _run_mp4_cut(args: argparse.Namespace) -> None:
    try:
        mp4_tools.run_mp4_cut(args)
    except ImportError as exc:
        raise _missing_moviepy(exc) from exc


def _run_web(args: argparse.Namespace) -> None:
    try:
        from . import webapp

        webapp.run(host=args.host, port=args.port, share=args.share)
    except ImportError as exc:
        raise SystemExit(
            "error: Gradio is required for the web UI. "
            "Install it with: pip install 'oled-bootanim[web]'\n"
            f"(original error: {exc})"
        ) from exc


def _apply_config(parser: argparse.ArgumentParser, config: dict) -> None:
    if not config:
        return
    known = {action.dest for action in parser._actions}
    filtered = {key: value for key, value in config.items() if key in known}
    parser.set_defaults(**filtered)


def build_parser(config: dict | None = None) -> argparse.ArgumentParser:
    config = config or {}
    parser = argparse.ArgumentParser(
        prog="oled-bootanim",
        description="Convert a video or GIF into monochrome OLED animation data",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    video_parser = subparsers.add_parser(
        "video", help="video -> C header + preview GIF"
    )
    video.add_arguments(video_parser)
    _apply_config(video_parser, config_for_command(config, "video"))
    video_parser.set_defaults(func=_run_video)

    gif_parser = subparsers.add_parser("gif", help="GIF -> C header + preview GIF")
    gif.add_arguments(gif_parser)
    _apply_config(gif_parser, config_for_command(config, "gif"))
    gif_parser.set_defaults(func=gif.run)

    gif_export_parser = subparsers.add_parser(
        "mp4-to-gif", help="video -> downscaled preview GIF"
    )
    mp4_tools.add_gif_arguments(gif_export_parser)
    _apply_config(gif_export_parser, config_for_command(config, "mp4-to-gif"))
    gif_export_parser.set_defaults(func=_run_mp4_to_gif)

    cut_parser = subparsers.add_parser(
        "mp4-cut", help="center-crop and re-encode a video"
    )
    mp4_tools.add_cut_arguments(cut_parser)
    _apply_config(cut_parser, config_for_command(config, "mp4-cut"))
    cut_parser.set_defaults(func=_run_mp4_cut)

    web_parser = subparsers.add_parser("web", help="launch the optional web UI")
    web_parser.add_argument("--host", default="127.0.0.1")
    web_parser.add_argument("--port", type=int, default=7860)
    web_parser.add_argument("--share", action="store_true")
    web_parser.set_defaults(func=_run_web)

    return parser


def main(argv: list[str] | None = None) -> None:
    pre_parser = build_parser()
    pre_args, _ = pre_parser.parse_known_args(argv)
    config_path = getattr(pre_args, "config", None)
    parser = build_parser(load_config(config_path)) if config_path else pre_parser
    args = parser.parse_args(argv)
    try:
        args.func(args)
    except (OSError, ValueError) as exc:
        raise SystemExit(f"error: {exc}") from exc


if __name__ == "__main__":
    main()

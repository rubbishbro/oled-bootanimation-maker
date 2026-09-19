# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- `oled-bootanim` command line interface with `video`, `gif`, `mp4-to-gif`,
  `mp4-cut` and `web` subcommands.
- `oled_anim` installable package layout.
- `moviepy` optional dependency extra; base install only needs NumPy and Pillow.
- README, LICENSE, contributing guide and CI workflow.
- Dithering (`bayer`, `floyd-steinberg`, `atkinson`) and Otsu auto threshold.
- Tone controls: brightness, contrast, gamma and invert.
- Controller presets (`ssd1306`, `sh1106`, `ssd1309`, `u8g2-xbm`, `adafruit`).
- Fit modes (`crop`, `pad`, `stretch`) with custom crop offsets.
- Rotation and horizontal/vertical flip.
- Extra outputs: raw `.bin`, PNG sequence, ASCII preview.
- Delta + RLE compressed headers with frame de-duplication.
- Flash/RAM size estimation after every run.
- TOML configuration files and multi-input batch mode.
- Optional Gradio web UI (`oled-bootanim web`).
- Dockerfile with ffmpeg preinstalled.
- Zero-allocation C decoder/player in `embedded/` plus a compiler-backed test.

### Fixed

- MoviePy 1.x `resize` no longer crashes on Pillow 10+ (removed
  `Image.ANTIALIAS`).
- Pillow `Image.fromarray(..., mode=...)` deprecation removed.
- Removed stale generated artifacts and orphan ``.pyc`` files.

### Changed

- `convert_git_to_mask.py` renamed to `convert_gif_to_mask.py` and rewritten
  with Pillow only (no `imageio` dependency).
- Packing/export logic shared through `oled_anim.packing`.
- Generated preview GIF may encode fewer frames than the C header because
  identical consecutive frames are merged by the GIF encoder. Timing is
  preserved; the header always contains every frame.
- Compatibility entry points (`final.py`, `convert_gif_to_mask.py`,
  `mp4_to_gif.py`, `mp4_cut.py`) moved to `legacy/`; the CLI is preferred.

### Removed

- `requirements.txt` (use `pip install -e .` / `pyproject.toml` instead).
- Sample videos moved to `samples/` (kept out of version control).

## [0.1.0] - 2025-11

### Added

- Initial `final.py` video pipeline and GIF conversion scripts.

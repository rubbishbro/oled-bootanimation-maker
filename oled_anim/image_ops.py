"""Grayscale tone mapping, thresholding/dithering and geometry helpers."""

from __future__ import annotations

import numpy as np
from PIL import Image

DITHER_CHOICES = ("none", "bayer", "floyd-steinberg", "atkinson")

# Classic 8x8 ordered-dither matrix (values 0..63).
_BAYER_8 = (
    np.array(
        [
            [0, 32, 8, 40, 2, 34, 10, 42],
            [48, 16, 56, 24, 50, 18, 58, 26],
            [12, 44, 4, 36, 14, 46, 6, 38],
            [60, 28, 52, 20, 62, 30, 54, 22],
            [3, 35, 11, 43, 1, 33, 9, 41],
            [51, 19, 59, 27, 49, 17, 57, 25],
            [15, 47, 7, 39, 13, 45, 5, 37],
            [63, 31, 55, 23, 61, 29, 53, 21],
        ],
        dtype=np.float32,
    )
    / 64.0
)


def apply_tone(
    frame: np.ndarray,
    brightness: float = 1.0,
    contrast: float = 1.0,
    gamma: float = 1.0,
    invert: bool = False,
) -> np.ndarray:
    """Apply brightness/contrast/gamma/invert to a grayscale frame."""
    values = frame.astype(np.float32) / 255.0
    if gamma != 1.0:
        if gamma <= 0:
            raise ValueError("gamma must be greater than 0")
        values = np.power(values, 1.0 / gamma)
    if contrast != 1.0:
        values = (values - 0.5) * contrast + 0.5
    if brightness != 1.0:
        values = values * brightness
    np.clip(values, 0.0, 1.0, out=values)
    if invert:
        values = 1.0 - values
    return (values * 255.0 + 0.5).astype(np.uint8)


def otsu_threshold(frame: np.ndarray) -> int:
    """Return the Otsu threshold (0..255) for a grayscale frame."""
    histogram = np.bincount(frame.ravel(), minlength=256).astype(np.float64)
    total = frame.size
    sum_total = float(np.dot(np.arange(256), histogram))
    weight_background = 0.0
    sum_background = 0.0
    best_variance = -1.0
    threshold = 0
    for level in range(256):
        weight_background += histogram[level]
        if weight_background == 0:
            continue
        weight_foreground = total - weight_background
        if weight_foreground == 0:
            break
        sum_background += level * histogram[level]
        mean_background = sum_background / weight_background
        mean_foreground = (sum_total - sum_background) / weight_foreground
        variance = (
            weight_background
            * weight_foreground
            * (mean_background - mean_foreground) ** 2
        )
        if variance > best_variance:
            best_variance = variance
            threshold = level
    # ``level`` is the last background value; ``>= threshold`` binarization
    # therefore needs level + 1.
    return min(threshold + 1, 255)


def _bayer_dither(frame: np.ndarray) -> np.ndarray:
    height, width = frame.shape
    tile_y = (height + 7) // 8
    tile_x = (width + 7) // 8
    matrix = np.tile(_BAYER_8, (tile_y, tile_x))[:height, :width]
    values = frame.astype(np.float32) / 255.0
    return (values > matrix).astype(np.uint8)


def _error_diffusion(frame: np.ndarray, threshold: int, method: str) -> np.ndarray:
    buffer = frame.astype(np.float32)
    height, width = buffer.shape
    output = np.zeros((height, width), dtype=np.uint8)

    if method == "floyd-steinberg":
        weights = ((1, 0, 7 / 16), (-1, 1, 3 / 16), (0, 1, 5 / 16), (1, 1, 1 / 16))
    elif method == "atkinson":
        weights = (
            (1, 0, 1 / 8),
            (2, 0, 1 / 8),
            (-1, 1, 1 / 8),
            (0, 1, 1 / 8),
            (1, 1, 1 / 8),
            (0, 2, 1 / 8),
        )
    else:
        raise ValueError(f"unsupported dither method: {method}")

    for y in range(height):
        for x in range(width):
            old = buffer[y, x]
            new = 255.0 if old >= threshold else 0.0
            output[y, x] = 1 if new else 0
            error = old - new
            for dx, dy, weight in weights:
                nx, ny = x + dx, y + dy
                if 0 <= nx < width and 0 <= ny < height:
                    buffer[ny, nx] += error * weight
    return output


def binarize(
    frame: np.ndarray,
    threshold: int = 128,
    auto_threshold: bool = False,
    dither: str = "none",
) -> np.ndarray:
    """Convert a grayscale frame to a 0/1 ``uint8`` bitmap."""
    if dither not in DITHER_CHOICES:
        raise ValueError(f"unsupported dither method: {dither}")
    if auto_threshold:
        threshold = otsu_threshold(frame)
    if dither == "none":
        return (frame >= threshold).astype(np.uint8)
    if dither == "bayer":
        return _bayer_dither(frame)
    return _error_diffusion(frame, threshold, dither)


def apply_orientation(
    frame: np.ndarray,
    rotate: int = 0,
    flip: str = "none",
) -> np.ndarray:
    """Rotate (clockwise) and/or flip a bitmap.

    ``rotate`` is one of 0/90/180/270 degrees clockwise. ``flip`` is one of
    ``none``, ``h``, ``v`` or ``both``.
    """
    if rotate not in (0, 90, 180, 270):
        raise ValueError("rotate must be one of 0, 90, 180, 270")
    if flip not in ("none", "h", "v", "both"):
        raise ValueError("flip must be one of none, h, v, both")
    if flip in ("h", "both"):
        frame = np.fliplr(frame)
    if flip in ("v", "both"):
        frame = np.flipud(frame)
    if rotate:
        frame = np.rot90(frame, k=-(rotate // 90))
    return np.ascontiguousarray(frame)


def letterbox_gray(frame: np.ndarray, target_size: tuple[int, int]) -> np.ndarray:
    """Scale a grayscale frame preserving aspect ratio, then pad with black."""
    target_width, target_height = target_size
    height, width = frame.shape
    ratio = min(target_width / width, target_height / height)
    new_size = (max(1, round(width * ratio)), max(1, round(height * ratio)))
    resized = np.asarray(
        Image.fromarray(frame).resize(new_size, Image.Resampling.LANCZOS)
    )
    canvas = np.zeros((target_height, target_width), dtype=np.uint8)
    offset_x = (target_width - new_size[0]) // 2
    offset_y = (target_height - new_size[1]) // 2
    canvas[offset_y : offset_y + new_size[1], offset_x : offset_x + new_size[0]] = (
        resized
    )
    return canvas

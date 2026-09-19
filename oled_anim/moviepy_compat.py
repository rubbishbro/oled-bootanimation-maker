"""Thin compatibility layer over the MoviePy 1.x / 2.x APIs.

MoviePy 2.0 renamed several methods (``subclip`` -> ``subclipped``,
``resize`` -> ``resized``, ``fl_image`` -> ``image_transform``, ...). The small
wrappers below keep the rest of the project version-agnostic.
"""

from __future__ import annotations

from typing import Callable

import numpy as np
from PIL import Image

__all__ = ["VideoFileClip", "crop", "image_transform", "resize", "subclip"]

try:  # MoviePy 1.x
    from moviepy.editor import VideoFileClip
    from moviepy.video.fx.all import crop as _crop

    MOVIEPY_V1 = True
except ImportError:  # MoviePy 2.x
    from moviepy import VideoFileClip
    from moviepy.video.fx import Crop, Resize

    MOVIEPY_V1 = False


def subclip(clip, start: float, end: float):
    if MOVIEPY_V1:
        return clip.subclip(start, end)
    return clip.subclipped(start, end)


def crop(clip, x1: float, y1: float, x2: float, y2: float):
    if MOVIEPY_V1:
        return _crop(clip, x1=x1, y1=y1, x2=x2, y2=y2)
    return clip.with_effects([Crop(x1=x1, y1=y1, x2=x2, y2=y2)])


def _resize_frame(frame: np.ndarray, new_size: tuple[int, int]) -> np.ndarray:
    # MoviePy 1.0.3's own resize effect calls the removed
    # ``Image.ANTIALIAS`` constant, so resize with Pillow directly.
    image = Image.fromarray(frame).resize(new_size, Image.Resampling.LANCZOS)
    return np.asarray(image)


def resize(clip, new_size: tuple[int, int]):
    if MOVIEPY_V1:
        return clip.fl_image(lambda frame: _resize_frame(frame, new_size))
    return clip.with_effects([Resize(new_size=new_size)])


def image_transform(clip, func: Callable[[np.ndarray], np.ndarray]):
    if MOVIEPY_V1:
        return clip.fl_image(func)
    return clip.image_transform(func)

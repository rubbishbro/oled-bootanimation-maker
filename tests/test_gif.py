import re

import numpy as np
import pytest
from PIL import Image

from oled_anim.gif import (
    generate_from_gif,
    load_gif_frames,
    resize_with_padding,
    sample_frames,
)
from oled_anim.options import RenderOptions


def make_gif(path, frames=8, size=(32, 32)):
    images = []
    for i in range(frames):
        array = np.zeros((size[1], size[0], 3), dtype=np.uint8)
        array[:, i * 2 : i * 2 + 2] = 255
        images.append(Image.fromarray(array))
    images[0].save(
        path,
        save_all=True,
        append_images=images[1:],
        duration=50,
        loop=0,
    )
    return frames


def test_sample_frames_uniform():
    frames = list(range(10))
    sampled = sample_frames(frames, 4)
    assert sampled == [0, 2, 5, 7]


def test_sample_frames_more_than_available():
    frames = list(range(3))
    assert sample_frames(frames, 10) == frames


def test_sample_frames_invalid_count():
    with pytest.raises(ValueError):
        sample_frames([1, 2, 3], 0)


def test_resize_with_padding_letterboxes():
    image = Image.new("RGB", (100, 100), (255, 255, 255))
    result = resize_with_padding(image, (128, 64))
    assert result.size == (128, 64)
    corner = result.getpixel((0, 0))
    assert corner == (0, 0, 0)


def test_generate_from_gif(tmp_path):
    source = tmp_path / "input.gif"
    make_gif(source, frames=8)
    header = tmp_path / "output.h"
    preview = tmp_path / "binary.gif"

    options = RenderOptions(
        width=16,
        height=8,
        output_header=str(header),
        output_gif=str(preview),
        progress=False,
        quiet=True,
    )
    frames = generate_from_gif(source, options, frame_count=4)

    assert len(frames) == 4
    assert header.exists() and preview.exists()

    text = header.read_text(encoding="utf-8")
    match = re.search(r"const uint8_t gif_frames\[(\d+)\]\[(\d+)\]", text)
    assert match
    assert int(match.group(1)) == 4
    assert int(match.group(2)) == 16 * 8 // 8


def test_load_gif_frames(tmp_path):
    source = tmp_path / "input.gif"
    created = make_gif(source, frames=5)
    loaded = load_gif_frames(source)
    assert len(loaded) == created


def test_generate_from_gif_rejects_bad_fit(tmp_path):
    source = tmp_path / "input.gif"
    make_gif(source, frames=2)
    options = RenderOptions(
        width=16,
        height=8,
        output_header=str(tmp_path / "h.h"),
        output_gif=str(tmp_path / "g.gif"),
        progress=False,
        quiet=True,
    )
    with pytest.raises(ValueError):
        generate_from_gif(source, options, fit="bogus")

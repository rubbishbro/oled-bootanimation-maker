import numpy as np

from oled_anim.image_ops import (
    apply_orientation,
    apply_tone,
    binarize,
    letterbox_gray,
    otsu_threshold,
)


def test_binarize_threshold():
    frame = np.array([[0, 127, 128, 255]], dtype=np.uint8)
    assert binarize(frame, 128).tolist() == [[0, 0, 1, 1]]


def test_otsu_separates_bimodal():
    frame = np.concatenate([np.full(100, 20), np.full(100, 220)]).astype(np.uint8)
    threshold = otsu_threshold(frame.reshape(10, 20))
    assert 20 < threshold < 220


def test_dithering_returns_bitmap():
    gradient = np.tile(np.linspace(0, 255, 32, dtype=np.uint8), (16, 1))
    for method in ("bayer", "floyd-steinberg", "atkinson"):
        result = binarize(gradient, 128, dither=method)
        assert result.shape == gradient.shape
        assert set(np.unique(result)).issubset({0, 1})
        assert result.sum() > 0


def test_apply_tone_invert():
    frame = np.array([[0, 255]], dtype=np.uint8)
    assert apply_tone(frame, invert=True).tolist() == [[255, 0]]


def test_apply_orientation_rotate_and_flip():
    frame = np.arange(12, dtype=np.uint8).reshape(3, 4)
    rotated = apply_orientation(frame, rotate=90)
    assert rotated.shape == (4, 3)
    flipped = apply_orientation(frame, flip="h")
    assert flipped.tolist() == frame[:, ::-1].tolist()


def test_letterbox_gray_centers():
    frame = np.full((100, 100), 255, dtype=np.uint8)
    result = letterbox_gray(frame, (128, 64))
    assert result.shape == (64, 128)
    assert result[0, 0] == 0

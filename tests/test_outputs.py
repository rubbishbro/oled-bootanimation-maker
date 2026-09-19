import numpy as np

from oled_anim.outputs import (
    frame_to_ascii,
    frames_to_bytes,
    write_ascii,
    write_binary,
    write_png_sequence,
)


def make_frames():
    return [np.ones((8, 8), dtype=np.uint8), np.zeros((8, 8), dtype=np.uint8)]


def test_frames_to_bytes_length():
    frames = make_frames()
    data = frames_to_bytes(frames, "row-msb")
    assert len(data) == len(frames) * 8 * 8 // 8


def test_write_binary(tmp_path):
    frames = make_frames()
    path = tmp_path / "anim.bin"
    written = write_binary(frames, path, "row-msb")
    assert written == len(path.read_bytes())


def test_write_png_sequence(tmp_path):
    frames = make_frames()
    target = tmp_path / "frames"
    count = write_png_sequence(frames, target)
    assert count == 2
    assert len(list(target.glob("*.png"))) == 2


def test_frame_to_ascii():
    frame = np.array([[1, 0], [0, 1]], dtype=np.uint8)
    assert frame_to_ascii(frame).splitlines() == ["# ", " #"]


def test_write_ascii(tmp_path):
    path = tmp_path / "preview.txt"
    write_ascii(make_frames(), path)
    assert "// frame 0" in path.read_text(encoding="utf-8")

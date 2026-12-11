import pytest

from oled_anim.options import RenderOptions
from oled_anim.video import generate_from_video


def test_video_shorter_than_requested_range(tmp_path):
    moviepy = pytest.importorskip("moviepy")
    if not hasattr(moviepy, "ColorClip"):
        import moviepy.editor as moviepy

    source = tmp_path / "short.mp4"
    clip = moviepy.ColorClip((96, 64), color=(255, 0, 0), duration=1)
    try:
        clip.write_videofile(str(source), fps=8, codec="libx264", logger=None)
    finally:
        clip.close()

    options = RenderOptions(
        output_header=str(tmp_path / "animation.h"),
        output_gif=str(tmp_path / "preview.gif"),
        progress=False,
        quiet=True,
    )
    frames = generate_from_video(source, options, fps=8, seconds=10, fit="pad")

    assert len(frames) == 8
    assert frames[0].shape == (64, 128)
    assert (tmp_path / "animation.h").is_file()
    assert (tmp_path / "preview.gif").is_file()

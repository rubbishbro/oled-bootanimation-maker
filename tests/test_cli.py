import numpy as np
import pytest
from PIL import Image

from oled_anim import cli, gif


def make_gif(path, frames=6, size=(32, 32)):
    images = []
    for i in range(frames):
        array = np.zeros((size[1], size[0], 3), dtype=np.uint8)
        array[i * 3 : i * 3 + 3, :, :] = 255
        images.append(Image.fromarray(array))
    images[0].save(path, save_all=True, append_images=images[1:], duration=50, loop=0)


def test_parser_registers_subcommands():
    parser = cli.build_parser()
    args = parser.parse_args(["gif"])
    assert args.command == "gif"
    assert args.func is gif.run

    args = parser.parse_args(["video"])
    assert args.command == "video"
    assert args.input  # default provided

    with pytest.raises(SystemExit):
        parser.parse_args([])


def test_version_exits(capsys):
    with pytest.raises(SystemExit):
        cli.main(["--version"])


def test_gif_subcommand_end_to_end(tmp_path):
    source = tmp_path / "input.gif"
    make_gif(source)
    header = tmp_path / "output.h"
    preview = tmp_path / "binary.gif"

    cli.main(
        [
            "gif",
            "--input",
            str(source),
            "--frames",
            "3",
            "--output-header",
            str(header),
            "--output-gif",
            str(preview),
        ]
    )

    assert header.exists()
    assert preview.exists()
    assert len(gif.load_gif_frames(source)) == 6

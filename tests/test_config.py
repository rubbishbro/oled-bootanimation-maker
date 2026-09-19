from oled_anim.cli import build_parser
from oled_anim.config import config_for_command, load_config


def write_config(tmp_path):
    path = tmp_path / "config.toml"
    path.write_text(
        """
[defaults]
dither = "bayer"
width = 64

[gif]
frames = 12
""",
        encoding="utf-8",
    )
    return path


def test_load_and_merge(tmp_path):
    config = load_config(write_config(tmp_path))
    merged = config_for_command(config, "gif")
    assert merged["dither"] == "bayer"
    assert merged["frames"] == 12


def test_build_parser_applies_config(tmp_path):
    config = load_config(write_config(tmp_path))
    parser = build_parser(config)
    args = parser.parse_args(["gif"])
    assert args.dither == "bayer"
    assert args.width == 64
    assert args.frames == 12


def test_command_line_overrides_config(tmp_path):
    config = load_config(write_config(tmp_path))
    parser = build_parser(config)
    args = parser.parse_args(["gif", "--dither", "none"])
    assert args.dither == "none"

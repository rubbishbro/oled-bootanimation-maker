import argparse

from oled_anim.options import (
    add_render_arguments,
    render_options_from_args,
    resolve_preset,
)


def build_args(**overrides):
    parser = argparse.ArgumentParser()
    add_render_arguments(parser)
    args = parser.parse_args([])
    for key, value in overrides.items():
        setattr(args, key, value)
    return args


def test_preset_fills_unset_values():
    args = build_args(preset="ssd1306")
    resolve_preset(args)
    assert args.packing == "page-lsb"
    assert args.width == 128
    assert args.height == 64


def test_explicit_values_win_over_preset():
    args = build_args(preset="ssd1306", packing="row-msb")
    resolve_preset(args)
    assert args.packing == "row-msb"


def test_defaults_without_preset():
    args = build_args()
    resolve_preset(args)
    assert args.packing == "row-msb"
    assert (args.width, args.height) == (128, 64)


def test_render_options_round_trip():
    args = build_args(dither="bayer", invert=True, rotate=90)
    resolve_preset(args)
    options = render_options_from_args(args)
    assert options.dither == "bayer"
    assert options.invert is True
    assert options.rotate == 90
    assert options.target_size == (128, 64)

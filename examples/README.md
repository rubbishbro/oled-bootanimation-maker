# Examples

| File | Description |
| --- | --- |
| `input.gif` | Sample source animation (128x64, 286 frames). |
| `binary.gif` | Preview generated from `input.gif` with `--frames 30`. |
| `output.h` | Raw C header generated from `input.gif` with `--frames 30`. |
| `output_compressed.h` | Delta+RLE compressed header (`ssd1306`, Floyd-Steinberg). |
| `play_frame.c` | Minimal U8g2 playback example for the `row-msb` packing. |

The compressed header is decoded on-device by
[`../embedded/oled_anim_player.c`](../embedded/oled_anim_player.c); see
[`../embedded/README.md`](../embedded/README.md) for the wiring code.

Regenerate both artifacts:

```bash
oled-bootanim gif --input examples/input.gif --frames 30 \
    --output-header examples/output.h --output-gif examples/binary.gif
```

Or with the legacy script:

```bash
python legacy/convert_gif_to_mask.py --input examples/input.gif --frames 30 \
    --output-header examples/output.h --output-gif examples/binary.gif
```

## Note on frame counts

`output.h` contains all 30 requested frames. `binary.gif` may encode fewer
frames because the GIF format merges consecutive identical frames into a
single frame with a longer duration. Playback timing stays the same, and the
firmware always uses the complete data from `output.h`.

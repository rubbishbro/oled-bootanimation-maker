# Examples

| File | Description |
| --- | --- |
| `input.gif` | Sample source animation (128x64, 286 frames). |
| `output.h` | Raw C header for the U8g2 player example. |
| `play_frame.c` | Minimal U8g2 playback example for the `row-msb` packing. |

Regenerate the raw header and preview GIF from the repository root.

```bash
oled-bootanim gif --input examples/input.gif --frames 30 \
    --output-header examples/output.h --output-gif examples/binary.gif
```

Generate a Delta+RLE header for an SSD1306.

```bash
oled-bootanim gif --input examples/input.gif --frames 30 \
    --preset ssd1306 --dither floyd-steinberg \
    --output-compressed examples/output_compressed.h
```

See the [embedded player guide](../embedded/README.md) for wiring and playback.
The generated preview and compressed header are ignored by Git.

## Note on frame counts

`output.h` contains all 30 requested frames. `binary.gif` may encode fewer
frames because the GIF format merges consecutive identical frames into a
single frame with a longer duration. Playback timing stays the same, and the
firmware always uses the complete data from `output.h`.

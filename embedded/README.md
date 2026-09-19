# Embedded player (C)

`oled_anim_player.c/.h` decodes the compact animation produced by:

```bash
oled-bootanim video --input boot.mp4 --packing page-lsb \
    --preset ssd1306 --output-compressed boot_anim.h
```

The generator writes a header containing:

```c
#define GIF_FRAMES_WIDTH 128
#define GIF_FRAMES_HEIGHT 64
#define GIF_FRAMES_FRAME_BYTES 1024
#define GIF_FRAMES_FRAME_COUNT 87   /* unique frames */
#define GIF_FRAMES_TOTAL_FRAMES 300 /* after hold counts */

const uint16_t gif_frames_hold[87];
const uint32_t gif_frames_offsets[88];
const uint8_t  gif_frames_data[...];
```

The player has no dynamic allocation and keeps only the previous frame in RAM
(`OLED_ANIM_MAX_FRAME_BYTES`, default 1024).

## Wiring it up

```c
#include "oled_anim_player.h"
#include "boot_anim.h" /* generated header */

static const oled_anim_t animation = {
    .width = GIF_FRAMES_WIDTH,
    .height = GIF_FRAMES_HEIGHT,
    .frame_bytes = GIF_FRAMES_FRAME_BYTES,
    .frame_count = GIF_FRAMES_FRAME_COUNT,
    .total_frames = GIF_FRAMES_TOTAL_FRAMES,
    .hold = gif_frames_hold,
    .offsets = gif_frames_offsets,
    .data = gif_frames_data,
};

static void flush_frame(const uint8_t *frame, void *context)
{
    (void)context;
    /* For `--packing page-lsb` this is exactly one SSD1306 page buffer. */
    ssd1306_write_all_pages(frame, GIF_FRAMES_FRAME_BYTES);
    delay_ms(33); /* match the generation FPS, e.g. 33 ms for 30 FPS */
}

void play_boot_animation(void)
{
    if (oled_anim_play(&animation, flush_frame, 0) != 0) {
        /* fall back to a static logo */
    }
}
```

`oled_anim_play()` already repeats each unique frame `hold` times, so no extra
de-duplication logic is needed on the device.

## Manual decoding

```c
oled_anim_decoder_t decoder;
oled_anim_decoder_init(&decoder, &animation);

uint8_t frame[OLED_ANIM_MAX_FRAME_BYTES];
while (oled_anim_decoder_next(&decoder, frame) == 0) {
    ssd1306_write_all_pages(frame, animation.frame_bytes);
    delay_ms(33);
}
```

## Choosing a packing

| Target | Recommended `--packing` |
| --- | --- |
| SSD1306 / SH1106 page writes | `page-lsb` |
| U8g2 `u8g2_DrawXBMP` | `row-lsb` |
| Adafruit GFX `drawBitmap` | `row-msb` |

For `row-*` packings the decoded frame is row-major, so draw it with the
matching function; the player itself is packing agnostic.

## Notes

- `OLED_ANIM_MAX_FRAME_BYTES` must be at least `FRAME_BYTES`. Override it with a
  compiler define if you use a display larger than 128x64.
- All animation tables are `const`, so they can stay in Flash on
  STM32/AVR/ESP32. Only `oled_anim_decoder_t` (~1 KB) and the output frame
  buffer are in RAM.
- The RLE step is a plain `(count, value)` byte stream; it keeps the decoder
  tiny while cutting typical animation sizes by 60-90%.

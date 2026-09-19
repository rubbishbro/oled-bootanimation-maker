/*
 * Reference integration for SSD1306/SH1106 (page addressing) on STM32/ESP32.
 *
 * Generate the header with:
 *   oled-bootanim video --input boot.mp4 --preset ssd1306 --dither floyd-steinberg \
 *       --output-compressed boot_anim.h
 *
 * Then define the platform hooks below and include this file in your project.
 */

#include "oled_anim_player.h"
#include "boot_anim.h" /* generated; defines GIF_FRAMES_* and gif_frames_* */

/* ------------------------------------------------------------------------- */
/* Platform hooks: implement these for your MCU.                              */
/* ------------------------------------------------------------------------- */

/* Send one SSD1306 page buffer (128 bytes for a 128x64 panel) to the panel. */
extern void ssd1306_write_page(uint8_t page, const uint8_t *data, uint16_t length);

/* Blocking delay in milliseconds. */
extern void platform_delay_ms(uint32_t milliseconds);

/* ------------------------------------------------------------------------- */

#define FRAME_DELAY_MS 33 /* ~30 FPS, match the generation FPS */

static const oled_anim_t boot_animation = {
    .width = GIF_FRAMES_WIDTH,
    .height = GIF_FRAMES_HEIGHT,
    .frame_bytes = GIF_FRAMES_FRAME_BYTES,
    .frame_count = GIF_FRAMES_FRAME_COUNT,
    .total_frames = GIF_FRAMES_TOTAL_FRAMES,
    .hold = gif_frames_hold,
    .offsets = gif_frames_offsets,
    .data = gif_frames_data,
};

/*
 * With `--packing page-lsb` the decoded frame is exactly the GDDRAM layout:
 * page 0 holds rows 0..7, page 1 holds rows 8..15, and so on.
 */
static void flush_frame(const uint8_t *frame, void *context)
{
    (void)context;
    uint16_t pages = (uint16_t)(boot_animation.frame_bytes / GIF_FRAMES_WIDTH);
    for (uint16_t page = 0; page < pages; page++) {
        ssd1306_write_page(
            (uint8_t)page,
            frame + page * GIF_FRAMES_WIDTH,
            GIF_FRAMES_WIDTH);
    }
    platform_delay_ms(FRAME_DELAY_MS);
}

/* Call this once during boot. Returns 0 on success. */
int play_boot_animation(void)
{
    return oled_anim_play(&boot_animation, flush_frame, 0);
}

/*
 * ESP32 note: `ssd1306_write_page()` is typically implemented on top of
 * `i2c_master_transmit()` (ESP-IDF) or the Arduino `Wire` library, uploading
 * one page starting at control byte 0x40.
 *
 * STM32 note: use `HAL_I2C_Mem_Write()` with the page command byte
 * (0xB0 | page) followed by the low/high column (0x00, 0x10) and 128 data
 * bytes.
 */

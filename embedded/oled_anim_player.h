/*
 * oled_anim_player - decoder for compressed headers produced by
 * `oled-bootanim ... --output-compressed`.
 *
 * The compressed container stores:
 *   - frame 0 raw,
 *   - every following frame as RLE(XOR(frame, previous_frame)),
 *   - consecutive identical frames as a "hold" count.
 *
 * All data is const and lives in Flash. The caller owns the output buffer
 * (FRAME_BYTES) and a decoder state. No dynamic allocation is used.
 */

#ifndef OLED_ANIM_PLAYER_H
#define OLED_ANIM_PLAYER_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#ifndef OLED_ANIM_MAX_FRAME_BYTES
#define OLED_ANIM_MAX_FRAME_BYTES 1024
#endif

typedef struct {
    uint16_t width;
    uint16_t height;
    uint16_t frame_bytes;
    uint16_t frame_count; /* number of unique frames */
    uint16_t total_frames; /* frame_count expanded by hold counts */
    const uint16_t *hold; /* [frame_count] */
    const uint32_t *offsets; /* [frame_count + 1] */
    const uint8_t *data;
} oled_anim_t;

typedef struct {
    const oled_anim_t *anim;
    uint16_t index;
    uint8_t previous[OLED_ANIM_MAX_FRAME_BYTES];
} oled_anim_decoder_t;

/* Reset the decoder to the first frame. */
void oled_anim_decoder_init(oled_anim_decoder_t *decoder, const oled_anim_t *anim);

/*
 * Decode the next unique frame into `frame` (must hold frame_bytes bytes).
 * Returns 0 on success, -1 on error, 1 when the animation is finished.
 */
int oled_anim_decoder_next(oled_anim_decoder_t *decoder, uint8_t *frame);

typedef void (*oled_anim_flush_fn)(const uint8_t *frame, void *context);

/*
 * Decode and flush every frame. A frame is flushed `hold` times so the
 * callback can implement the timing (for example a `delay_ms`).
 * Returns 0 on success, -1 on error.
 */
int oled_anim_play(
    const oled_anim_t *anim,
    oled_anim_flush_fn flush,
    void *context);

#ifdef __cplusplus
}
#endif

#endif /* OLED_ANIM_PLAYER_H */

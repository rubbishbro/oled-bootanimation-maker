#include "oled_anim_player.h"

#include <string.h>

void oled_anim_decoder_init(oled_anim_decoder_t *decoder, const oled_anim_t *anim)
{
    decoder->anim = anim;
    decoder->index = 0;
    memset(decoder->previous, 0, sizeof(decoder->previous));
}

static int decode_delta_rle(
    const uint8_t *payload,
    uint32_t payload_length,
    const uint8_t *previous,
    uint8_t *frame,
    uint16_t frame_bytes)
{
    uint32_t position = 0;
    uint32_t offset = 0;
    while (offset + 1 < payload_length && position < frame_bytes) {
        uint8_t count = payload[offset++];
        uint8_t value = payload[offset++];
        while (count > 0 && position < frame_bytes) {
            frame[position] = (uint8_t)(value ^ previous[position]);
            position++;
            count--;
        }
    }
    return position == frame_bytes ? 0 : -1;
}

int oled_anim_decoder_next(oled_anim_decoder_t *decoder, uint8_t *frame)
{
    const oled_anim_t *anim = decoder->anim;
    if (decoder->index >= anim->frame_count) {
        return 1;
    }

    uint32_t start = anim->offsets[decoder->index];
    uint32_t end = anim->offsets[decoder->index + 1];
    const uint8_t *payload = anim->data + start;

    if (decoder->index == 0) {
        if (end - start < anim->frame_bytes) {
            return -1;
        }
        memcpy(frame, payload, anim->frame_bytes);
    } else {
        if (decode_delta_rle(
                payload, end - start, decoder->previous, frame, anim->frame_bytes) != 0) {
            return -1;
        }
    }

    memcpy(decoder->previous, frame, anim->frame_bytes);
    decoder->index++;
    return 0;
}

int oled_anim_play(const oled_anim_t *anim, oled_anim_flush_fn flush, void *context)
{
    oled_anim_decoder_t decoder;
    uint8_t frame[OLED_ANIM_MAX_FRAME_BYTES];

    if (anim->frame_bytes > OLED_ANIM_MAX_FRAME_BYTES) {
        return -1;
    }

    oled_anim_decoder_init(&decoder, anim);
    for (uint16_t index = 0; index < anim->frame_count; index++) {
        if (oled_anim_decoder_next(&decoder, frame) != 0) {
            return -1;
        }
        uint16_t hold = anim->hold[index];
        for (uint16_t repeat = 0; repeat < hold; repeat++) {
            flush(frame, context);
        }
    }
    return 0;
}

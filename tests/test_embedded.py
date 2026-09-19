import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from oled_anim.compress import encode_frames, write_compressed_header
from oled_anim.packing import pack_frame

EMBEDDED_DIR = Path(__file__).resolve().parent.parent / "embedded"
GCC = shutil.which("gcc") or shutil.which("cc")

HARNESS = """\
#include <stdio.h>
#include "oled_anim_player.h"
#include "anim.h"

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
    fwrite(frame, 1, animation.frame_bytes, (FILE *)context);
}

int main(int argc, char **argv)
{
    if (argc < 2) {
        return 2;
    }
    FILE *output = fopen(argv[1], "wb");
    if (output == NULL) {
        return 2;
    }
    int rc = oled_anim_play(&animation, flush_frame, output);
    fclose(output);
    return rc == 0 ? 0 : 1;
}
"""


def _frames():
    rng = np.random.default_rng(7)
    base = (rng.random((8, 8)) > 0.5).astype(np.uint8)
    other = 1 - base
    return [base, base, other, other, base, other, other]


@pytest.mark.skipif(GCC is None, reason="no C compiler available")
def test_c_decoder_matches_python(tmp_path):
    packing = "row-msb"
    frames = _frames()
    encoded = encode_frames(frames, packing)
    write_compressed_header(encoded, tmp_path / "anim.h", packing, "gif_frames")
    (tmp_path / "main.c").write_text(HARNESS, encoding="utf-8")

    executable = tmp_path / "decoder"
    subprocess.run(
        [
            GCC,
            "-std=c99",
            "-Wall",
            "-Wextra",
            "-I",
            str(EMBEDDED_DIR),
            "-I",
            str(tmp_path),
            str(EMBEDDED_DIR / "oled_anim_player.c"),
            str(tmp_path / "main.c"),
            "-o",
            str(executable),
        ],
        check=True,
    )

    output = tmp_path / "out.bin"
    subprocess.run([str(executable), str(output)], check=True)

    expected = b"".join(bytes(pack_frame(frame, packing)) for frame in frames)
    assert output.read_bytes() == expected

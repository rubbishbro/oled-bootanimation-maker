"""Optional Gradio web UI.

Requires the ``web`` extra: ``pip install 'oled-bootanim[web]'``.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

from .options import RenderOptions

DITHERS = ("none", "bayer", "floyd-steinberg", "atkinson")
PACKINGS = ("row-msb", "row-lsb", "page-lsb", "page-msb")


def _convert(
    source_kind,
    source_file,
    frames,
    seconds,
    fps,
    width,
    height,
    threshold,
    dither,
    packing,
    invert,
):
    from . import gif, video

    path = source_file if isinstance(source_file, str) else source_file.name
    workdir = Path(tempfile.mkdtemp(prefix="oled-bootanim-"))
    options = RenderOptions(
        width=int(width),
        height=int(height),
        packing=packing,
        threshold=int(threshold),
        dither=dither,
        invert=bool(invert),
        output_header=str(workdir / "output.h"),
        output_gif=str(workdir / "binary.gif"),
        progress=False,
    )
    if source_kind == "GIF":
        gif.generate_from_gif(path, options, frame_count=int(frames))
    else:
        video.generate_from_video(
            path,
            options,
            fps=float(fps),
            seconds=float(seconds),
        )

    header = (workdir / "output.h").read_text(encoding="utf-8")
    preview = str(workdir / "binary.gif")
    return header, preview, str(workdir / "output.h")


def run(host: str = "127.0.0.1", port: int = 7860, share: bool = False) -> None:
    import gradio as gr

    with gr.Blocks(title="oled-bootanim") as demo:
        gr.Markdown("# oled-bootanim\nConvert a video or GIF into OLED animation data.")
        with gr.Row():
            source_kind = gr.Dropdown(
                ["GIF", "Video"], value="GIF", label="Source type"
            )
            source_file = gr.File(label="Input file")
        with gr.Row():
            frames = gr.Slider(1, 300, value=30, step=1, label="Frames (GIF)")
            seconds = gr.Slider(1, 30, value=10, step=1, label="Seconds (video)")
            fps = gr.Slider(1, 60, value=30, step=1, label="FPS (video)")
        with gr.Row():
            width = gr.Number(value=128, label="Width")
            height = gr.Number(value=64, label="Height")
            threshold = gr.Slider(0, 255, value=128, step=1, label="Threshold")
        with gr.Row():
            dither = gr.Dropdown(DITHERS, value="none", label="Dithering")
            packing = gr.Dropdown(PACKINGS, value="row-msb", label="Packing")
            invert = gr.Checkbox(value=False, label="Invert")
        run_button = gr.Button("Generate", variant="primary")
        header_output = gr.Textbox(label="output.h", lines=15)
        preview_output = gr.Image(label="Preview")
        file_output = gr.File(label="Download output.h")

        run_button.click(
            _convert,
            inputs=[
                source_kind,
                source_file,
                frames,
                seconds,
                fps,
                width,
                height,
                threshold,
                dither,
                packing,
                invert,
            ],
            outputs=[header_output, preview_output, file_output],
        )

    demo.launch(server_name=host, server_port=port, share=share)


if __name__ == "__main__":
    run()

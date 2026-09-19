# legacy

Early entry points kept for backwards compatibility. They are thin wrappers
around the `oled_anim` package and still work:

```bash
python legacy/final.py --input samples/2560x1280.mp4 --fps 30 --seconds 10
python legacy/convert_gif_to_mask.py --input examples/input.gif --frames 30
python legacy/mp4_to_gif.py --input samples/2560x1280.mp4 --seconds 10
python legacy/mp4_cut.py --input samples/2560x1280.mp4 --width 1024 --height 512
```

They are **deprecated** in favour of the installed CLI:

```bash
oled-bootanim video --input samples/2560x1280.mp4 --fps 30 --seconds 10
oled-bootanim gif   --input examples/input.gif --frames 30
oled-bootanim mp4-to-gif --input samples/2560x1280.mp4 --seconds 10
oled-bootanim mp4-cut    --input samples/2560x1280.mp4 --width 1024 --height 512
```

This folder can be deleted once you no longer need the old script names.

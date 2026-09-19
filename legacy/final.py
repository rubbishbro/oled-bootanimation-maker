"""Legacy wrapper around ``oled_anim.video``.

Deprecated: prefer the installed command::

    oled-bootanim video --input samples/2560x1280.mp4 --fps 30 --seconds 10
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from oled_anim.video import main  # noqa: E402

if __name__ == "__main__":
    main()

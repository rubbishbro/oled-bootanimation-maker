"""Legacy wrapper around ``oled_anim.gif``.

Deprecated: prefer the installed command::

    oled-bootanim gif --input examples/input.gif --frames 30
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from oled_anim.gif import main  # noqa: E402

if __name__ == "__main__":
    main()

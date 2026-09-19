"""Ensure the repository root is importable when running pytest without an
editable install."""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

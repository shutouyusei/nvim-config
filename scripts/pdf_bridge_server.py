#!/usr/bin/env python3
"""Executable CLI entrypoint for the local HTTP PDF bridge."""

from __future__ import annotations

import os
import sys

_ENTRYPOINT = os.path.realpath(__file__)
_SCRIPT_DIR = os.path.dirname(_ENTRYPOINT)
if _SCRIPT_DIR not in sys.path:
	sys.path.insert(0, _SCRIPT_DIR)

from pdf_server.cli import main  # noqa: E402

if __name__ == "__main__":
	main(entrypoint_script=_ENTRYPOINT)

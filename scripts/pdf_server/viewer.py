"""PDF viewer detection, configuration, and non-blocking launch."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys

from .config import SIOYEK_APP_BIN, SIOYEK_USER_PREFS_REL, SKIM_APP_DIR


def detect_viewer() -> tuple[str, str | None]:
	"""Detect the active PDF viewer name and optional binary path."""
	override = os.environ.get("NVIM_PDF_VIEWER", "").strip().lower()
	sioyek_bin = SIOYEK_APP_BIN if os.access(SIOYEK_APP_BIN, os.X_OK) else shutil.which("sioyek")

	if override == "sioyek" and sioyek_bin:
		return "sioyek", sioyek_bin
	if override == "skim" and sys.platform == "darwin" and os.path.isdir(SKIM_APP_DIR):
		return "skim", None
	if override == "open" and sys.platform == "darwin":
		return "open", None
	if override == "xdg-open" and shutil.which("xdg-open"):
		return "xdg-open", None

	if sioyek_bin:
		return "sioyek", sioyek_bin
	if sys.platform == "darwin" and os.path.isdir(SKIM_APP_DIR):
		return "skim", None
	if sys.platform == "darwin":
		return "open", None
	if shutil.which("xdg-open"):
		return "xdg-open", None
	return "none", None


def ensure_sioyek_prefs() -> bool:
	"""Ensure Sioyek's user config enables new windows without duplicating open files."""
	prefs_path = os.path.expanduser(SIOYEK_USER_PREFS_REL)
	try:
		existing = ""
		if os.path.isfile(prefs_path):
			with open(prefs_path, "r", encoding="utf-8", errors="replace") as handle:
				existing = handle.read()
			for line in existing.splitlines():
				if re.match(r"^\s*should_launch_new_window\b", line):
					return False

		os.makedirs(os.path.dirname(prefs_path), exist_ok=True)
		prefix = "\n" if existing and not existing.endswith("\n") else ""
		with open(prefs_path, "a", encoding="utf-8") as handle:
			handle.write(f"{prefix}should_launch_new_window 1\n")
		return True
	except OSError:
		return False


def build_viewer_command(viewer: str, viewer_bin: str | None, pdf_path: str, should_open: bool) -> list[str] | None:
	"""Build the viewer command line for opening or reloading a PDF."""
	if viewer == "sioyek" and viewer_bin:
		if should_open:
			return [viewer_bin, pdf_path]
		return [viewer_bin, "--reuse-window", "--nofocus", "--execute-command", "reload"]
	if viewer == "skim":
		return ["open", "-a", "Skim", pdf_path] if should_open else ["open", "-g", "-a", "Skim", pdf_path]
	if viewer == "open":
		return ["open", pdf_path] if should_open else ["open", "-g", pdf_path]
	if viewer == "xdg-open" and should_open:
		return ["xdg-open", pdf_path]
	return None


def launch_viewer(viewer: str, viewer_bin: str | None, pdf_path: str, should_open: bool) -> None:
	"""Open or reload the PDF viewer asynchronously without blocking."""
	if viewer == "sioyek" and viewer_bin and should_open:
		ensure_sioyek_prefs()

	cmd = build_viewer_command(viewer, viewer_bin, pdf_path, should_open)
	if not cmd:
		return

	subprocess.Popen(
		cmd,
		stdin=subprocess.DEVNULL,
		stdout=subprocess.DEVNULL,
		stderr=subprocess.DEVNULL,
		start_new_session=True,
	)

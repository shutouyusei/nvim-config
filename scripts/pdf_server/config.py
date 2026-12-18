"""Configuration and path sanitization helpers for the local PDF bridge."""

from __future__ import annotations

import os
import re

DEFAULT_PORT = 8766
MAX_PDF_BYTES = 100 * 1024 * 1024
PDF_DIR = "/tmp/nvim-remote-pdf"
LAUNCHD_LABEL = "com.shutouyusei.nvim-pdf-bridge"
SIOYEK_APP_BIN = "/Applications/sioyek.app/Contents/MacOS/sioyek"
SKIM_APP_DIR = "/Applications/Skim.app"
SIOYEK_USER_PREFS_REL = "~/.config/sioyek/prefs_user.config"


def get_port(explicit_port: int | None = None) -> int:
	"""Resolve the bridge listen port."""
	if explicit_port is not None:
		return explicit_port
	raw = os.environ.get("NVIM_PDF_BRIDGE_PORT", "").strip()
	if raw.isdigit():
		port = int(raw)
		if 1 <= port <= 65535:
			return port
	return DEFAULT_PORT


def sanitize_key(raw: str | None) -> str:
	"""Sanitize document key to safe filename characters."""
	cleaned = re.sub(r"[^A-Za-z0-9_-]", "", raw or "")[:32]
	return cleaned or "doc"


def sanitize_stem(raw: str | None) -> str:
	"""Sanitize requested filename to a safe basename stem."""
	base = os.path.basename((raw or "").replace("\\", "/"))
	if base.lower().endswith(".pdf"):
		base = base[:-4]
	cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base).strip("._")[:80]
	return cleaned or "document"


def pdf_target_path(stem: str, key: str, pdf_dir: str = PDF_DIR) -> str:
	"""Build the local temporary PDF file path for a document stem and key."""
	return os.path.join(pdf_dir, f"{stem}_{key}.pdf")

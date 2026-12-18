"""Safe temporary directory setup and in-place PDF storage."""

from __future__ import annotations

import os
import threading

from .config import PDF_DIR

_WRITE_LOCKS_GUARD = threading.Lock()
_WRITE_LOCKS: dict[str, threading.Lock] = {}


def ensure_pdf_dir(pdf_dir: str = PDF_DIR) -> None:
	"""Ensure the temporary PDF directory exists safely with 0700 permissions."""
	if os.path.islink(pdf_dir):
		raise RuntimeError(f"Refusing symlink directory: {pdf_dir}")
	os.makedirs(pdf_dir, mode=0o700, exist_ok=True)
	if os.path.islink(pdf_dir) or not os.path.isdir(pdf_dir):
		raise RuntimeError(f"Invalid PDF directory: {pdf_dir}")
	os.chmod(pdf_dir, 0o700)


def write_pdf_in_place(target_path: str, data: bytes) -> None:
	"""Write PDF bytes in-place when possible to preserve the file inode."""
	with _WRITE_LOCKS_GUARD:
		lock = _WRITE_LOCKS.setdefault(target_path, threading.Lock())
	with lock:
		if os.path.islink(target_path):
			raise RuntimeError(f"Refusing symlink target: {target_path}")
		if os.path.isfile(target_path):
			with open(target_path, "r+b") as handle:
				handle.write(data)
				handle.truncate()
				handle.flush()
		else:
			with open(target_path, "wb") as handle:
				handle.write(data)
				handle.flush()

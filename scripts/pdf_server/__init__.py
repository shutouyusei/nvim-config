"""Modular local HTTP PDF bridge package for Neovim SSH hot-reload previews."""

from __future__ import annotations

from .cli import main
from .config import DEFAULT_PORT, MAX_PDF_BYTES, PDF_DIR, get_port, pdf_target_path, sanitize_key, sanitize_stem
from .http_server import LocalPdfBridgeServer, PdfBridgeHandler, serve
from .launchd import install_launchd, uninstall_launchd
from .storage import ensure_pdf_dir, write_pdf_in_place
from .viewer import build_viewer_command, detect_viewer, ensure_sioyek_prefs, launch_viewer

__all__ = [
	"DEFAULT_PORT",
	"MAX_PDF_BYTES",
	"PDF_DIR",
	"LocalPdfBridgeServer",
	"PdfBridgeHandler",
	"build_viewer_command",
	"detect_viewer",
	"ensure_pdf_dir",
	"ensure_sioyek_prefs",
	"get_port",
	"install_launchd",
	"launch_viewer",
	"main",
	"pdf_target_path",
	"sanitize_key",
	"sanitize_stem",
	"serve",
	"uninstall_launchd",
	"write_pdf_in_place",
]

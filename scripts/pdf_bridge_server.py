#!/usr/bin/env python3
"""Local HTTP bridge for remote-SSH hot-reload PDF previews in Neovim."""

from __future__ import annotations

import argparse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import plistlib
import re
import shutil
import subprocess
import sys
import threading
from urllib.parse import parse_qs, urlparse

DEFAULT_PORT = 8766
MAX_PDF_BYTES = 100 * 1024 * 1024
PDF_DIR = "/tmp/nvim-remote-pdf"
LAUNCHD_LABEL = "com.shutouyusei.nvim-pdf-bridge"
SIOYEK_APP_BIN = "/Applications/sioyek.app/Contents/MacOS/sioyek"
SKIM_APP_DIR = "/Applications/Skim.app"

_WRITE_LOCKS_GUARD = threading.Lock()
_WRITE_LOCKS: dict[str, threading.Lock] = {}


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


def ensure_pdf_dir() -> None:
	"""Ensure the temporary PDF directory exists safely with 0700 permissions."""
	if os.path.islink(PDF_DIR):
		raise RuntimeError(f"Refusing symlink directory: {PDF_DIR}")
	os.makedirs(PDF_DIR, mode=0o700, exist_ok=True)
	if os.path.islink(PDF_DIR) or not os.path.isdir(PDF_DIR):
		raise RuntimeError(f"Invalid PDF directory: {PDF_DIR}")
	os.chmod(PDF_DIR, 0o700)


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


def ensure_sioyek_prefs() -> bool:
	"""Ensure Sioyek's user config enables new windows without duplicating open files."""
	prefs_path = os.path.expanduser("~/.config/sioyek/prefs_user.config")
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


def launch_viewer(viewer: str, viewer_bin: str | None, pdf_path: str, should_open: bool) -> None:
	"""Open or reload the PDF viewer asynchronously without blocking."""
	cmd: list[str] | None = None
	if viewer == "sioyek" and viewer_bin:
		if should_open:
			ensure_sioyek_prefs()
			cmd = [viewer_bin, pdf_path]
		else:
			cmd = [viewer_bin, "--reuse-window", "--nofocus", "--execute-command", "reload"]
	elif viewer == "skim":
		cmd = ["open", "-a", "Skim", pdf_path] if should_open else ["open", "-g", "-a", "Skim", pdf_path]
	elif viewer == "open":
		cmd = ["open", pdf_path] if should_open else ["open", "-g", pdf_path]
	elif viewer == "xdg-open" and should_open:
		cmd = ["xdg-open", pdf_path]

	if not cmd:
		return

	subprocess.Popen(
		cmd,
		stdin=subprocess.DEVNULL,
		stdout=subprocess.DEVNULL,
		stderr=subprocess.DEVNULL,
		start_new_session=True,
	)


class PdfBridgeHandler(BaseHTTPRequestHandler):
	"""HTTP handler for /health and /pdf endpoints."""

	server_version = "NvimPdfBridge/1.0"

	def log_message(self, format: str, *args: object) -> None:
		sys.stderr.write(f"[pdf-bridge] {format % args}\n")

	def send_json(self, status: int, payload: dict[str, object]) -> None:
		body = (json.dumps(payload) + "\n").encode("utf-8")
		self.send_response(status)
		self.send_header("Content-Type", "application/json")
		self.send_header("Content-Length", str(len(body)))
		self.end_headers()
		self.wfile.write(body)

	def do_GET(self) -> None:
		parsed = urlparse(self.path)
		if parsed.path != "/health":
			self.send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "not found"})
			return
		viewer, _ = detect_viewer()
		self.send_json(
			HTTPStatus.OK,
			{
				"service": "nvim-pdf-bridge",
				"viewer": viewer,
				"port": self.server.server_port,
			},
		)

	def do_POST(self) -> None:
		parsed = urlparse(self.path)
		if parsed.path != "/pdf":
			self.send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "not found"})
			return

		raw_len = self.headers.get("Content-Length")
		if raw_len is None:
			self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "missing Content-Length"})
			return
		try:
			content_length = int(raw_len)
		except ValueError:
			self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "invalid Content-Length"})
			return

		if content_length <= 0:
			self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "empty body"})
			return
		if content_length > MAX_PDF_BYTES:
			self.send_json(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"ok": False, "error": "payload exceeds 100MB limit"})
			return

		data = self.rfile.read(content_length)
		if len(data) != content_length:
			self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "incomplete request body"})
			return
		if not data.startswith(b"%PDF-"):
			self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "payload is not a PDF"})
			return

		query = parse_qs(parsed.query, keep_blank_values=True)
		key = sanitize_key(query.get("key", [None])[0])
		stem = sanitize_stem(query.get("name", [None])[0])
		should_open = query.get("open", ["1"])[0] != "0"
		dry_run = query.get("dry_run", ["0"])[0] == "1"

		target_path = os.path.join(PDF_DIR, f"{stem}_{key}.pdf")
		viewer, viewer_bin = detect_viewer()

		try:
			ensure_pdf_dir()
			write_pdf_in_place(target_path, data)
			if not dry_run:
				launch_viewer(viewer, viewer_bin, target_path, should_open)
		except Exception as exc:
			self.send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(exc)})
			return

		self.send_json(
			HTTPStatus.OK,
			{
				"ok": True,
				"path": target_path,
				"viewer": viewer,
				"bytes": len(data),
			},
		)


class LocalPdfBridgeServer(ThreadingHTTPServer):
	allow_reuse_address = True
	daemon_threads = True


def launchd_paths() -> tuple[str, str]:
	plist_path = os.path.expanduser(f"~/Library/LaunchAgents/{LAUNCHD_LABEL}.plist")
	log_path = os.path.expanduser("~/Library/Logs/nvim-pdf-bridge.log")
	return plist_path, log_path


def install_launchd(port: int) -> None:
	"""Write and load the macOS LaunchAgent for the PDF bridge server."""
	if sys.platform != "darwin":
		raise SystemExit("--install-launchd is only supported on macOS")

	ensure_sioyek_prefs()
	plist_path, log_path = launchd_paths()
	os.makedirs(os.path.dirname(plist_path), exist_ok=True)
	os.makedirs(os.path.dirname(log_path), exist_ok=True)

	script_path = os.path.realpath(__file__)
	plist_data = {
		"Label": LAUNCHD_LABEL,
		"ProgramArguments": [sys.executable, script_path, "--port", str(port)],
		"RunAtLoad": True,
		"KeepAlive": True,
		"StandardOutPath": log_path,
		"StandardErrorPath": log_path,
	}
	with open(plist_path, "wb") as handle:
		plistlib.dump(plist_data, handle)

	domain = f"gui/{os.getuid()}"
	subprocess.run(["launchctl", "bootout", domain, plist_path], capture_output=True, text=True)
	res = subprocess.run(["launchctl", "bootstrap", domain, plist_path], capture_output=True, text=True)
	if res.returncode != 0:
		raise SystemExit(f"launchctl bootstrap failed ({res.returncode}): {res.stderr.strip() or res.stdout.strip()}")

	print(f"Installed and started LaunchAgent: {plist_path}")


def uninstall_launchd() -> None:
	"""Unload and remove the macOS LaunchAgent."""
	if sys.platform != "darwin":
		raise SystemExit("--uninstall-launchd is only supported on macOS")

	plist_path, _ = launchd_paths()
	domain = f"gui/{os.getuid()}"
	subprocess.run(["launchctl", "bootout", domain, plist_path], capture_output=True, text=True)
	if os.path.exists(plist_path):
		os.remove(plist_path)
	print(f"Uninstalled LaunchAgent: {plist_path}")


def main() -> None:
	parser = argparse.ArgumentParser(description="Local HTTP PDF bridge for Neovim over SSH RemoteForward.")
	parser.add_argument("--port", type=int, default=None, help=f"Port to listen on (default: {DEFAULT_PORT})")
	parser.add_argument("--install-launchd", action="store_true", help="Install and start the macOS LaunchAgent")
	parser.add_argument("--uninstall-launchd", action="store_true", help="Stop and remove the macOS LaunchAgent")
	args = parser.parse_args()

	port = get_port(args.port)
	if args.install_launchd:
		install_launchd(port)
		return
	if args.uninstall_launchd:
		uninstall_launchd()
		return

	server = LocalPdfBridgeServer(("127.0.0.1", port), PdfBridgeHandler)
	try:
		server.serve_forever()
	except KeyboardInterrupt:
		pass
	finally:
		server.server_close()


if __name__ == "__main__":
	main()

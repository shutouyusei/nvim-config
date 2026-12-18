"""HTTP server and request handler for the local PDF bridge."""

from __future__ import annotations

from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import sys
from urllib.parse import parse_qs, urlparse

from .config import MAX_PDF_BYTES, pdf_target_path, sanitize_key, sanitize_stem
from .storage import ensure_pdf_dir, write_pdf_in_place
from .viewer import detect_viewer, launch_viewer


class PdfBridgeHandler(BaseHTTPRequestHandler):
	"""HTTP handler for /health and /pdf endpoints."""

	server_version = "NvimPdfBridge/1.0"

	def log_message(self, format: str, *args: object) -> None:
		sys.stderr.write(f"[pdf-bridge] {format % args}\n")

	def send_json(self, status: int, payload: dict[str, object]) -> None:
		"""Serialize and send a JSON response."""
		body = (json.dumps(payload) + "\n").encode("utf-8")
		self.send_response(status)
		self.send_header("Content-Type", "application/json")
		self.send_header("Content-Length", str(len(body)))
		self.end_headers()
		self.wfile.write(body)

	def _read_pdf_payload(self) -> tuple[bytes | None, tuple[HTTPStatus, str] | None]:
		"""Read and validate the incoming PDF request body."""
		raw_len = self.headers.get("Content-Length")
		if raw_len is None:
			return None, (HTTPStatus.BAD_REQUEST, "missing Content-Length")
		try:
			content_length = int(raw_len)
		except ValueError:
			return None, (HTTPStatus.BAD_REQUEST, "invalid Content-Length")

		if content_length <= 0:
			return None, (HTTPStatus.BAD_REQUEST, "empty body")
		if content_length > MAX_PDF_BYTES:
			return None, (HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "payload exceeds 100MB limit")

		data = self.rfile.read(content_length)
		if len(data) != content_length:
			return None, (HTTPStatus.BAD_REQUEST, "incomplete request body")
		if not data.startswith(b"%PDF-"):
			return None, (HTTPStatus.BAD_REQUEST, "payload is not a PDF")
		return data, None

	def do_GET(self) -> None:
		"""Handle health-check GET requests."""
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
		"""Handle PDF upload and viewer open/reload POST requests."""
		parsed = urlparse(self.path)
		if parsed.path != "/pdf":
			self.send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "not found"})
			return

		data, err = self._read_pdf_payload()
		if err is not None or data is None:
			status, message = err or (HTTPStatus.BAD_REQUEST, "invalid payload")
			self.send_json(status, {"ok": False, "error": message})
			return

		query = parse_qs(parsed.query, keep_blank_values=True)
		key = sanitize_key(query.get("key", [None])[0])
		stem = sanitize_stem(query.get("name", [None])[0])
		should_open = query.get("open", ["1"])[0] != "0"
		dry_run = query.get("dry_run", ["0"])[0] == "1"

		target_path = pdf_target_path(stem, key)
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
	"""Threaded HTTP server bound to localhost."""

	allow_reuse_address = True
	daemon_threads = True


def serve(port: int) -> None:
	"""Start the localhost PDF bridge HTTP server."""
	server = LocalPdfBridgeServer(("127.0.0.1", port), PdfBridgeHandler)
	try:
		server.serve_forever()
	except KeyboardInterrupt:
		pass
	finally:
		server.server_close()

"""CLI argument parsing and dispatch for the local PDF bridge."""

from __future__ import annotations

import argparse
import os

from .config import DEFAULT_PORT, get_port
from .http_server import serve
from .launchd import install_launchd, uninstall_launchd


def build_parser() -> argparse.ArgumentParser:
	"""Build the CLI argument parser."""
	parser = argparse.ArgumentParser(description="Local HTTP PDF bridge for Neovim over SSH RemoteForward.")
	parser.add_argument("--port", type=int, default=None, help=f"Port to listen on (default: {DEFAULT_PORT})")
	parser.add_argument("--install-launchd", action="store_true", help="Install and start the macOS LaunchAgent")
	parser.add_argument("--uninstall-launchd", action="store_true", help="Stop and remove the macOS LaunchAgent")
	return parser


def main(entrypoint_script: str | None = None) -> None:
	"""CLI entrypoint for the PDF bridge server."""
	args = build_parser().parse_args()
	port = get_port(args.port)
	entrypoint = entrypoint_script or os.path.realpath(os.path.join(os.path.dirname(__file__), "..", "pdf_bridge_server.py"))

	if args.install_launchd:
		install_launchd(port, entrypoint)
		return
	if args.uninstall_launchd:
		uninstall_launchd()
		return

	serve(port)

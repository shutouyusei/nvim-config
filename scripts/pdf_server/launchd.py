"""macOS LaunchAgent installation and removal helpers."""

from __future__ import annotations

import os
import plistlib
import subprocess
import sys

from .config import LAUNCHD_LABEL
from .viewer import ensure_sioyek_prefs


def launchd_paths() -> tuple[str, str]:
	"""Return the LaunchAgent plist path and log file path."""
	plist_path = os.path.expanduser(f"~/Library/LaunchAgents/{LAUNCHD_LABEL}.plist")
	log_path = os.path.expanduser("~/Library/Logs/nvim-pdf-bridge.log")
	return plist_path, log_path


def install_launchd(port: int, entrypoint_script: str) -> None:
	"""Write and load the macOS LaunchAgent for the PDF bridge server."""
	if sys.platform != "darwin":
		raise SystemExit("--install-launchd is only supported on macOS")

	ensure_sioyek_prefs()
	plist_path, log_path = launchd_paths()
	os.makedirs(os.path.dirname(plist_path), exist_ok=True)
	os.makedirs(os.path.dirname(log_path), exist_ok=True)

	script_path = os.path.realpath(entrypoint_script)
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

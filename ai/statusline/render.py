#!/usr/bin/env python3
"""Unified status line renderer for Claude Code and Antigravity (agy).

Reads session JSON from stdin and prints a compact 1-2 line status bar
(adapting to narrow terminals). Uses only the Python 3 standard library.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

CACHE_FILE = Path("/tmp/claude-usage-cache.json")
CACHE_TTL = 360
JST = timezone(timedelta(hours=9))

NO_COLOR = bool(os.environ.get("NO_COLOR"))
TEAL = "" if NO_COLOR else "\033[38;2;42;157;143m"
AMBER = "" if NO_COLOR else "\033[38;2;217;119;6m"
RED = "" if NO_COLOR else "\033[38;2;220;38;38m"
GRAY = "" if NO_COLOR else "\033[38;2;120;130;140m"
RESET = "" if NO_COLOR else "\033[0m"


def color_for_pct(pct: int) -> str:
	if pct >= 80:
		return RED
	if pct >= 50:
		return AMBER
	return TEAL


def progress_bar(pct: int, segments: int = 10) -> str:
	clamped = max(0, min(100, pct))
	filled = round(clamped * segments / 100)
	if clamped > 0 and filled == 0:
		filled = 1
	return "▰" * filled + "▱" * (segments - filled)


def fmt_tokens(n: int | float | None) -> str:
	if n is None or n < 0:
		return ""
	val = float(n)
	if val >= 1_000_000:
		s = f"{val / 1_000_000:.1f}"
		return f"{s[:-2] if s.endswith('.0') else s}M"
	if val >= 1_000:
		return f"{int(round(val / 1_000))}k"
	return str(int(val))


def fmt_duration(seconds: int | float) -> str:
	sec = max(0, int(seconds))
	if sec >= 86400:
		d, rem = divmod(sec, 86400)
		h = rem // 3600
		return f"{d}d{h}h" if h else f"{d}d"
	if sec >= 3600:
		h, rem = divmod(sec, 3600)
		m = rem // 60
		return f"{h}h{m}m" if m else f"{h}h"
	m = max(1, sec // 60) if sec > 0 else 0
	return f"{m}m"


def fmt_iso_jst(iso: str | None, kind: str) -> str:
	if not iso or iso == "null":
		return "--"
	try:
		if isinstance(iso, (int, float)):
			dt = datetime.fromtimestamp(float(iso), tz=timezone.utc).astimezone(JST)
		else:
			norm = str(iso).replace("Z", "+00:00")
			dt = datetime.fromisoformat(norm)
			if dt.tzinfo is None:
				dt = dt.replace(tzinfo=timezone.utc)
			dt = dt.astimezone(JST)
	except Exception:
		return "--"
	hour12 = dt.strftime("%I").lstrip("0") or "12"
	ampm = dt.strftime("%p").lower()
	if kind == "5h":
		return f"{hour12}{ampm}"
	month = dt.strftime("%b")
	return f"{month} {dt.day} {hour12}{ampm}"


def fetch_claude_usage_to_cache(timeout: float = 4.0) -> dict[str, Any] | None:
	token = ""
	try:
		if sys.platform == "darwin":
			proc = subprocess.run(
				["security", "find-generic-password", "-s", "Claude Code-credentials", "-w"],
				capture_output=True,
				text=True,
				timeout=2.0,
			)
			if proc.returncode == 0 and proc.stdout.strip():
				cred = json.loads(proc.stdout.strip())
				token = str(cred.get("claudeAiOauth", {}).get("accessToken") or "")
		else:
			cred_file = Path.home() / ".claude" / ".credentials.json"
			if cred_file.is_file():
				cred = json.loads(cred_file.read_text(encoding="utf-8"))
				token = str(cred.get("claudeAiOauth", {}).get("accessToken") or "")
	except Exception:
		return None

	if not token:
		return None

	req = urllib.request.Request(
		"https://api.anthropic.com/api/oauth/usage",
		headers={
			"Authorization": f"Bearer {token}",
			"Content-Type": "application/json",
			"User-Agent": "claude-code/2.1.76",
			"anthropic-beta": "oauth-2025-04-20",
		},
	)
	try:
		with urllib.request.urlopen(req, timeout=timeout) as resp:
			data = json.loads(resp.read().decode("utf-8"))
		if isinstance(data, dict) and "five_hour" in data:
			data["cached_at"] = int(time.time())
			tmp = CACHE_FILE.with_suffix(".json.tmp")
			tmp.write_text(json.dumps(data), encoding="utf-8")
			tmp.replace(CACHE_FILE)
			return data
	except Exception:
		return None
	return None


def spawn_claude_cache_refresh() -> None:
	try:
		subprocess.Popen(
			[sys.executable, str(Path(__file__).resolve()), "--refresh-claude-cache"],
			stdin=subprocess.DEVNULL,
			stdout=subprocess.DEVNULL,
			stderr=subprocess.DEVNULL,
			start_new_session=True,
		)
	except Exception:
		pass


def read_claude_cache(allow_blocking: bool = True) -> dict[str, Any] | None:
	now = time.time()
	cached: dict[str, Any] | None = None
	if CACHE_FILE.is_file():
		try:
			cached = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
		except Exception:
			cached = None

	if cached is not None:
		ts = float(cached.get("cached_at") or 0)
		if now - ts >= CACHE_TTL:
			spawn_claude_cache_refresh()
		return cached

	if allow_blocking:
		return fetch_claude_usage_to_cache(timeout=2.0)
	return None


def get_git_info(data: dict[str, Any], cwd: str) -> tuple[str, bool]:
	vcs = data.get("vcs")
	if isinstance(vcs, dict) and vcs.get("branch"):
		return str(vcs["branch"]), bool(vcs.get("dirty"))

	if not cwd or not os.path.isdir(cwd):
		return "", False

	branch = ""
	dirty = False
	try:
		proc = subprocess.run(
			["git", "-C", cwd, "rev-parse", "--abbrev-ref", "HEAD"],
			capture_output=True,
			text=True,
			timeout=1.0,
		)
		if proc.returncode == 0:
			branch = proc.stdout.strip()
	except Exception:
		return "", False

	if branch:
		try:
			st = subprocess.run(
				["git", "-C", cwd, "status", "--porcelain", "-uno"],
				capture_output=True,
				text=True,
				timeout=1.0,
			)
			if st.returncode == 0 and st.stdout.strip():
				dirty = True
		except Exception:
			pass
	return branch, dirty


def parse_autoresearch_badge(cwd: str) -> str:
	if not cwd:
		return ""
	tsv = Path(cwd) / "results.tsv"
	if not tsv.is_file():
		return ""
	try:
		lines = [ln for ln in tsv.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip()]
	except Exception:
		return ""
	if len(lines) < 2:
		return ""

	keeps = 0
	discards = 0
	crashes = 0
	total = 0
	last_keep_metric = ""
	for line in lines[1:]:
		parts = line.split("\t")
		if len(parts) < 3:
			continue
		total += 1
		metric = parts[1].strip()
		status = parts[2].strip().lower()
		if status in ("keep", "baseline"):
			if status == "keep":
				keeps += 1
			if metric and metric != "-":
				last_keep_metric = metric
		elif status == "discard":
			discards += 1
		elif status == "crash":
			crashes += 1

	if total == 0:
		return ""
	badge = f"🔬 {total} ({keeps}✓ {discards}✗ {crashes}!)"
	if last_keep_metric:
		badge += f" last:{last_keep_metric}"
	return badge


def extract_context(data: dict[str, Any]) -> tuple[int, str]:
	ctx = data.get("context_window")
	if not isinstance(ctx, dict):
		return 0, ""

	used_pct = ctx.get("used_percentage")
	if used_pct is None:
		rem = ctx.get("remaining_percentage")
		used_pct = (100.0 - float(rem)) if rem is not None else 0.0
	try:
		pct_int = int(round(float(used_pct)))
	except Exception:
		pct_int = 0
	pct_int = max(0, min(100, pct_int))

	cur_tokens: int | None = None
	cu = ctx.get("current_usage")
	if isinstance(cu, (int, float)):
		cur_tokens = int(cu)
	elif isinstance(cu, dict):
		total = 0
		for key in ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"):
			v = cu.get(key)
			if isinstance(v, (int, float)):
				total += int(v)
		if total > 0:
			cur_tokens = total

	if cur_tokens is None:
		in_t = ctx.get("total_input_tokens")
		out_t = ctx.get("total_output_tokens")
		if isinstance(in_t, (int, float)) or isinstance(out_t, (int, float)):
			cur_tokens = int(in_t or 0) + int(out_t or 0)

	win_size = ctx.get("context_window_size")
	tok_str = ""
	if cur_tokens is not None and isinstance(win_size, (int, float)) and win_size > 0:
		tok_str = f"{fmt_tokens(cur_tokens)}/{fmt_tokens(win_size)}"
	elif cur_tokens is not None and cur_tokens > 0:
		tok_str = fmt_tokens(cur_tokens)
	return pct_int, tok_str


def shorten_bucket_label(name: str) -> tuple[str, str]:
	low = name.lower()
	if "5h" in low or "five" in low:
		return "⏱", "5h"
	if "week" in low or "7d" in low or "seven" in low:
		return "📅", "7d"
	cleaned = low.replace("gemini-", "").replace("claude-", "").replace("openai-", "")
	return "⏱", cleaned[:8]


def extract_quotas(data: dict[str, Any], model_name: str) -> list[tuple[str, str, int, str]]:
	"""Return list of (icon, label, used_pct, reset_str)."""
	items: list[tuple[str, str, int, str]] = []

	# 1. Antigravity (agy) quota map
	quota = data.get("quota")
	if isinstance(quota, dict) and quota:
		def sort_key(k: str) -> tuple[int, str]:
			lk = k.lower()
			if "5h" in lk:
				return (0, lk)
			if "week" in lk or "7d" in lk:
				return (1, lk)
			return (2, lk)

		for key in sorted(quota.keys(), key=sort_key):
			entry = quota.get(key)
			if not isinstance(entry, dict):
				continue
			rem = entry.get("remaining_fraction")
			if not isinstance(rem, (int, float)):
				continue
			used_pct = int(round((1.0 - max(0.0, min(1.0, float(rem)))) * 100))
			reset_sec = entry.get("reset_in_seconds")
			reset_str = fmt_duration(reset_sec) if isinstance(reset_sec, (int, float)) else "--"
			icon, label = shorten_bucket_label(key)
			items.append((icon, label, used_pct, reset_str))
		if items:
			return items

	# 2. Claude Code native rate_limits in stdin JSON
	rate_limits = data.get("rate_limits")
	if isinstance(rate_limits, dict):
		for key, icon, label, kind in (
			("five_hour", "⏱", "5h", "5h"),
			("seven_day", "📅", "7d", "7d"),
		):
			bucket = rate_limits.get(key)
			if isinstance(bucket, dict):
				used = bucket.get("used_percentage")
				if used is None and isinstance(bucket.get("utilization"), (int, float)):
					used = bucket["utilization"]
				if isinstance(used, (int, float)):
					reset_str = fmt_iso_jst(bucket.get("resets_at"), kind)
					items.append((icon, label, int(round(float(used))), reset_str))
		if items:
			return items

	# 3. Claude Code fallback via OAuth usage cache
	is_claude = (
		"cost" in data
		or "session_id" in data
		or "claude" in model_name.lower()
	)
	if is_claude:
		cached = read_claude_cache(allow_blocking=True)
		if isinstance(cached, dict):
			for key, icon, label, kind in (
				("five_hour", "⏱", "5h", "5h"),
				("seven_day", "📅", "7d", "7d"),
			):
				bucket = cached.get(key)
				if isinstance(bucket, dict) and isinstance(bucket.get("utilization"), (int, float)):
					reset_str = fmt_iso_jst(bucket.get("resets_at"), kind)
					items.append((icon, label, int(round(float(bucket["utilization"]))), reset_str))
	return items


def render(raw: str) -> str:
	data: dict[str, Any] = {}
	if raw.strip():
		try:
			parsed = json.loads(raw)
			if isinstance(parsed, dict):
				data = parsed
		except Exception:
			data = {}

	model_obj = data.get("model")
	if isinstance(model_obj, dict):
		model = str(model_obj.get("display_name") or model_obj.get("id") or "AI")
	elif isinstance(model_obj, str) and model_obj:
		model = model_obj
	else:
		model = "AI"

	pct_int, tok_str = extract_context(data)
	ctx_color = color_for_pct(pct_int)

	ws = data.get("workspace")
	cwd = ""
	if isinstance(ws, dict):
		cwd = str(ws.get("current_dir") or "")
	if not cwd:
		cwd = str(data.get("cwd") or os.getcwd())
	dir_name = Path(cwd).name or cwd

	branch, dirty = get_git_info(data, cwd)
	git_part = f" ({branch}{'*' if dirty else ''})" if branch else ""

	cost = data.get("cost")
	diff_part = ""
	if isinstance(cost, dict) and ("total_lines_added" in cost or "total_lines_removed" in cost):
		added = int(cost.get("total_lines_added") or 0)
		removed = int(cost.get("total_lines_removed") or 0)
		diff_part = f" +{added}/-{removed}"

	sep = f" {GRAY}│{RESET} "

	ctx_seg = f"📊 {ctx_color}{pct_int}%{RESET}"
	if tok_str:
		ctx_seg += f" {GRAY}({tok_str}){RESET}"

	line1_parts = [f"🤖 {model}", ctx_seg, f"📁 {dir_name}{git_part}{diff_part}"]
	badge = parse_autoresearch_badge(cwd)
	if badge:
		line1_parts.append(badge)
	lines = [sep.join(line1_parts)]

	term_width = data.get("terminal_width")
	narrow = isinstance(term_width, (int, float)) and 0 < int(term_width) < 95
	segments = 5 if narrow else 10

	quotas = extract_quotas(data, model)
	if quotas:
		formatted = []
		for icon, label, used_pct, reset_str in quotas:
			qcolor = color_for_pct(used_pct)
			bar = progress_bar(used_pct, segments=segments)
			formatted.append(f"{icon} {label} {qcolor}{bar} {used_pct}%{RESET} {GRAY}({reset_str}){RESET}")
		if narrow:
			lines.extend(formatted)
		else:
			lines.append(sep.join(formatted))

	return "\n".join(lines) + "\n"


def main() -> int:
	if "--refresh-claude-cache" in sys.argv[1:]:
		fetch_claude_usage_to_cache(timeout=5.0)
		return 0
	raw = sys.stdin.read()
	sys.stdout.write(render(raw))
	return 0


if __name__ == "__main__":
	raise SystemExit(main())

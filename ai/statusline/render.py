#!/usr/bin/env python3
"""Unified Catppuccin-themed Research Dashboard status line for Claude Code & Antigravity (agy).

Reads session JSON from stdin and prints:
- Default (`visual`): crisp, high-contrast 4-row Research Dashboard + 18x8px (4-row)
  AI-colored Token Campfire (Claude terracotta/gold, Gemini cyan/lavender)
- Fallback / narrow / ASCII / NO_COLOR: compact 2-row HUD with brand animation

Environment knobs:
- NO_COLOR=1
- NVIM_ASCII=1 or STATUSLINE_ASCII=1
- STATUSLINE_COMPANION=visual|brand|cat|wave|off (default: visual)

Uses only the Python 3 standard library.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
import unicodedata
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
	sys.path.insert(0, _SCRIPT_DIR)
import visuals  # noqa: E402

CACHE_FILE = Path("/tmp/claude-usage-cache.json")
CACHE_TTL = 360
JST = timezone(timedelta(hours=9))

NO_COLOR = bool(os.environ.get("NO_COLOR"))
ASCII_MODE = bool(os.environ.get("NVIM_ASCII") == "1" or os.environ.get("STATUSLINE_ASCII") == "1")
COMPANION_MODE = os.environ.get("STATUSLINE_COMPANION", "visual").strip().lower()
ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def _fg(r: int, g: int, b: int) -> str:
	return "" if NO_COLOR else f"\033[38;2;{r};{g};{b}m"


def _bg(r: int, g: int, b: int) -> str:
	return "" if NO_COLOR else f"\033[48;2;{r};{g};{b}m"


RESET = "" if NO_COLOR else "\033[0m"
BOLD = "" if NO_COLOR else "\033[1m"
FG_DEFAULT = "" if NO_COLOR else "\033[39m"
FG_WHITE = _fg(255, 255, 255)

# Catppuccin-inspired semantic palette (high contrast on both Latte light & Mocha dark)
TEAL = _fg(23, 146, 153)       # #179299 (<50%)
AMBER = _fg(223, 142, 29)      # #df8e1d (50-79%)
CRIMSON = _fg(210, 15, 57)     # #d20f39 (>=80% / -lines / crash / bypass)
GREEN = _fg(64, 160, 43)       # #40a02b (+lines / keep / accept-edits)
MAUVE = _fg(136, 57, 239)      # #8839ef (git branch / vim / idle cat)
LAVENDER = _fg(114, 135, 253)  # #7287fd (working cat / Gemini comet)
SKY = _fg(4, 165, 229)         # #04a5e5 (Gemini secondary star)
TERRACOTTA = _fg(217, 119, 87) # #d97757 (Claude Mini-Clawd)
PEACH = _fg(254, 100, 11)      # #fe640b (dirty dot / auto / tool cat)
SAPPHIRE = _fg(32, 159, 181)   # #209fb5 (folder / research / plan / review)
OVERLAY1 = _fg(140, 143, 161)  # #8c8fa1 (separators / muted labels)
OVERLAY0 = _fg(156, 160, 176)  # #9ca0b0 (empty progress bar track)

# Brand pill colors (fg matches bg for rounded caps)
BRAND_CLAUDE = ((217, 119, 87), "✻")    # Anthropic terracotta #d97757
BRAND_GEMINI = ((114, 135, 253), "✦")   # Catppuccin lavender #7287fd
BRAND_OTHER = ((136, 57, 239), "◆")     # Catppuccin mauve #8839ef

# Mode pill colors (rgb, 1-col Nerd Font icon, label)
MODE_PILLS: dict[str, tuple[tuple[int, int, int], str, str]] = {
	"auto": ((254, 100, 11), "\uf0e7", "AUTO"),    # 
	"plan": ((32, 159, 181), "❖", "PLAN"),
	"edit": ((64, 160, 43), "✎", "EDIT"),
	"bypass": ((210, 15, 57), "\uf071", "BYPASS"), # 
}

# Nerd Font glyphs (fall back cleanly when ASCII_MODE is set)
CAP_LEFT = "" if ASCII_MODE else "\ue0b6"          # 
CAP_RIGHT = "" if ASCII_MODE else "\ue0b4"         # 
ICON_FOLDER = "/" if ASCII_MODE else "\ue5ff"      #  (matches lua/plugins/ui.lua)
ICON_BRANCH = "git:" if ASCII_MODE else "\ue725"   # 
ICON_DIRTY = "*" if ASCII_MODE else "\u25cf"       # ●
ICON_LAB = "exp:" if ASCII_MODE else "\uf0c3"      # 
ICON_SHIELD = "sbx" if ASCII_MODE else "\uf132"    # 
ICON_OK = "+" if ASCII_MODE else "✓"
ICON_FAIL = "x" if ASCII_MODE else "✗"
ICON_CRASH = "!"
TREE_CORNER = "`-" if ASCII_MODE else "╰─"
SEP_BAR = "|" if ASCII_MODE else "│"
MID_DOT = " " if ASCII_MODE else "·"

# 8-step fractional block elements for smooth progress bars
FRACTION_BLOCKS = ("", "▏", "▎", "▍", "▌", "▋", "▊", "▉")
SPINNER_FRAMES = ("|", "/", "-", "\\") if ASCII_MODE else ("⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏")
WAVE_CHARSET = "._-=^*" if ASCII_MODE else "▁▂▃▅▇▅▃▂"


def color_for_pct(pct: int) -> str:
	if pct >= 80:
		return CRIMSON
	if pct >= 50:
		return AMBER
	return TEAL


def visible_width(text: str) -> int:
	plain = ANSI_RE.sub("", text)
	total = 0
	for ch in plain:
		if unicodedata.combining(ch):
			continue
		ea = unicodedata.east_asian_width(ch)
		total += 2 if ea in ("W", "F") else 1
	return total


def truncate_visible(text: str, max_w: int) -> str:
	if max_w <= 0:
		return ""
	if visible_width(text) <= max_w:
		return text
	target = max(1, max_w - 1)
	out: list[str] = []
	cur_w = 0
	pos = 0
	had_ansi = False
	for match in ANSI_RE.finditer(text):
		chunk = text[pos : match.start()]
		for ch in chunk:
			cw = 0 if unicodedata.combining(ch) else (2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1)
			if cur_w + cw > target:
				out.append("…")
				if had_ansi:
					out.append(RESET)
				return "".join(out)
			out.append(ch)
			cur_w += cw
		out.append(match.group(0))
		had_ansi = True
		pos = match.end()
	for ch in text[pos:]:
		cw = 0 if unicodedata.combining(ch) else (2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1)
		if cur_w + cw > target:
			out.append("…")
			if had_ansi:
				out.append(RESET)
			return "".join(out)
		out.append(ch)
		cur_w += cw
	return "".join(out)


def compact_model_name(model: str) -> str:
	name = model.strip()
	for prefix in ("Gemini 4 ", "Gemini 3 ", "Gemini 2.5 ", "Gemini ", "Claude "):
		if name.startswith(prefix) and len(name) > len(prefix) + 2:
			return name[len(prefix) :]
	return name


def render_pill(rgb: tuple[int, int, int], text: str, ascii_text: str | None = None) -> str:
	if ASCII_MODE:
		return f"[{ascii_text if ascii_text is not None else text}]"
	if NO_COLOR:
		return f"[{text}]"
	cap_fg = _fg(*rgb)
	pill_bg = _bg(*rgb)
	return f"{cap_fg}{CAP_LEFT}{pill_bg}{FG_WHITE}{BOLD}{text}{RESET}{cap_fg}{CAP_RIGHT}{RESET}"


def smooth_bar(pct: int | float, width: int = 10, color: str | None = None) -> str:
	clamped = max(0.0, min(100.0, float(pct)))
	bar_color = color if color is not None else color_for_pct(int(round(clamped)))
	if ASCII_MODE:
		filled = int(round(clamped * width / 100.0))
		if clamped > 0 and filled == 0:
			filled = 1
		return f"{bar_color}{'#' * filled}{OVERLAY0}{'-' * (width - filled)}{RESET}"

	total_eighths = int(round(clamped * width * 8 / 100.0))
	if clamped > 0 and total_eighths == 0:
		total_eighths = 1
	full, rem = divmod(total_eighths, 8)
	if full >= width:
		full, rem = width, 0
	empty = width - full - (1 if rem > 0 else 0)
	filled_str = "█" * full + FRACTION_BLOCKS[rem]
	empty_str = "░" * max(0, empty)
	if empty_str:
		return f"{bar_color}{filled_str}{OVERLAY0}{empty_str}{RESET}"
	return f"{bar_color}{filled_str}{RESET}"


def detect_brand(data: dict[str, Any], model: str) -> str:
	model_low = model.lower()
	is_claude = "claude" in model_low or "sonnet" in model_low or "opus" in model_low or "haiku" in model_low or "cost" in data
	is_gemini = any(tok in model_low for tok in ("gemini", "orchestrator", "neon", "carbon", "hydrogen", "argon"))
	if is_claude and not is_gemini:
		return "claude"
	if is_gemini:
		return "gemini"
	return "other"


def _ping_pong(tick: int, span: int) -> tuple[int, bool]:
	if span <= 0:
		return 0, True
	period = 2 * span
	phase = tick % period
	if phase <= span:
		return phase, True
	return period - phase, False


def _render_track(track_width: int, sprite: str, sprite_len: int, tick: int, going_right: bool | None = None, sparkle: str = "", trail: str = "") -> tuple[int, str]:
	span = max(0, track_width - sprite_len)
	pos, auto_right = _ping_pong(tick, span)
	if going_right is None:
		going_right = auto_right

	dot = "." if ASCII_MODE else "·"
	left_pad = list(dot * pos)
	right_pad = list(dot * max(0, span - pos))

	# Subtle twinkling dot on idle starry track
	if sparkle:
		total_pad = len(left_pad) + len(right_pad)
		if total_pad > 0:
			si = (tick * 3 + 2) % total_pad
			if si < len(left_pad):
				left_pad[si] = sparkle
			else:
				right_pad[si - len(left_pad)] = sparkle

	if trail:
		if going_right and left_pad:
			left_pad[-1] = trail
		elif not going_right and right_pad:
			right_pad[0] = trail

	left_str = f"{OVERLAY0}{''.join(left_pad)}{RESET}" if left_pad else ""
	right_str = f"{OVERLAY0}{''.join(right_pad)}{RESET}" if right_pad else ""
	return pos, f"{left_str}{sprite}{right_str}"


def render_brand_pill(data: dict[str, Any], model: str) -> str:
	brand = detect_brand(data, model)
	if brand == "claude":
		rgb, icon = BRAND_CLAUDE
		ascii_icon = "+"
	elif brand == "gemini":
		rgb, icon = BRAND_GEMINI
		ascii_icon = "*"
	else:
		rgb, icon = BRAND_OTHER
		ascii_icon = "-"

	return render_pill(rgb, f"{icon} {model}", ascii_text=f"{ascii_icon} {model}")


def extract_mode(data: dict[str, Any]) -> str:
	for key in ("cycle_mode", "permission_mode", "permissionMode", "mode"):
		val = data.get(key)
		if isinstance(val, str) and val.strip():
			return val.strip()
	for bool_key in ("auto_mode", "autoMode"):
		if data.get(bool_key) is True:
			return "auto"
	return ""


def render_mode_segment(data: dict[str, Any], model: str) -> str:
	parts: list[str] = []

	raw_mode = extract_mode(data)
	if raw_mode:
		norm = raw_mode.lower().replace("_", "-")
		if norm in ("auto", "auto-mode"):
			rgb, icon, label = MODE_PILLS["auto"]
			parts.append(render_pill(rgb, f"{icon} {label}", ascii_text=label))
		elif norm in ("plan", "plan-mode"):
			rgb, icon, label = MODE_PILLS["plan"]
			parts.append(render_pill(rgb, f"{icon} {label}", ascii_text=label))
		elif norm in ("accept-edits", "acceptedits", "accept-edit"):
			rgb, icon, label = MODE_PILLS["edit"]
			parts.append(render_pill(rgb, f"{icon} {label}", ascii_text=label))
		elif norm in ("bypass", "bypass-permissions", "bypasspermissions", "yolo"):
			rgb, icon, label = MODE_PILLS["bypass"]
			parts.append(render_pill(rgb, f"{icon} {label}", ascii_text=label))
		elif norm in ("default", "ask", "review", "normal"):
			parts.append(f"{OVERLAY1}ASK{RESET}")
		else:
			parts.append(f"{OVERLAY1}{raw_mode.upper()[:10]}{RESET}")

	# Optional effort modifier (only if not already inside model display name)
	effort = ""
	model_obj = data.get("model")
	if isinstance(model_obj, dict) and isinstance(model_obj.get("effort"), str):
		effort = model_obj["effort"].strip().lower()
	if not effort:
		eff_obj = data.get("effort")
		if isinstance(eff_obj, dict) and isinstance(eff_obj.get("level"), str):
			effort = eff_obj["level"].strip().lower()
		elif isinstance(eff_obj, str):
			effort = eff_obj.strip().lower()
	if effort and effort not in model.lower():
		parts.append(f"{OVERLAY1}{effort}{RESET}")

	# Fast mode
	if data.get("fast_mode") is True:
		fast_txt = "fast" if ASCII_MODE else "⚡fast"
		parts.append(f"{AMBER}{BOLD}{fast_txt}{RESET}")

	# Vim mode
	vim_obj = data.get("vim")
	if isinstance(vim_obj, dict) and isinstance(vim_obj.get("mode"), str) and vim_obj["mode"].strip():
		vm = vim_obj["mode"].strip().upper()
		if vm.startswith("VISUAL"):
			vlabel = "V"
		elif vm.startswith("INSERT"):
			vlabel = "I"
		elif vm.startswith("NORMAL"):
			vlabel = "N"
		else:
			vlabel = vm[0]
		parts.append(f"{MAUVE}[{vlabel}]{RESET}")

	# Sandbox indicator (when provided, e.g., agy)
	sandbox = data.get("sandbox")
	if isinstance(sandbox, dict) and "enabled" in sandbox:
		if sandbox.get("enabled"):
			parts.append(f"{TEAL}{ICON_SHIELD}{RESET}")
		else:
			parts.append(f"{AMBER}!sbx{RESET}")

	return " ".join(parts)


def _render_brand_stage(brand: str, state: str, pct_int: int, last_exp_status: str, narrow: bool, term_width: int, tick: int) -> str:
	spin = SPINNER_FRAMES[tick % len(SPINNER_FRAMES)]
	alt = tick % 2 == 0
	if term_width == 0 or term_width >= 130:
		track_w = 14
	elif term_width >= 95:
		track_w = 10
	else:
		track_w = 0

	if brand == "claude":
		body = "▐▛▀▜▌" if alt else "▗▛▀▜▖"
		if ASCII_MODE:
			body = "<o_o>" if alt else "^o_o^"

		if state == "error":
			err_s = "x_x" if ASCII_MODE else "▐▛×▜▌"
			return f"{CRIMSON}{BOLD}{err_s}{RESET}" if narrow else f"{CRIMSON}{BOLD}{err_s} err{RESET}"

		if pct_int >= 80:
			warn_s = "<;_;>!" if ASCII_MODE else "▐▛▄▜▌!"
			return f"{CRIMSON}{warn_s}{RESET}" if narrow else f"{CRIMSON}{warn_s} compact?{RESET}"

		if last_exp_status == "keep":
			if ASCII_MODE:
				win = f"* {body} * keep!" if not narrow else f"{body} keep!"
			else:
				l_sp, note = ("✻", "♪") if alt else ("✦", "♫")
				win = f"{GREEN}{l_sp}{RESET} {TERRACOTTA}{body}{RESET} {GREEN}{l_sp} {note} keep!{RESET}" if not narrow else f"{TERRACOTTA}{body}{RESET} {GREEN}keep!{RESET}"
			return f"{GREEN}{win}{RESET}" if ASCII_MODE else win

		if state in ("working", "thinking", "initializing", "authenticating"):
			sprite_len = 5
			if narrow or track_w == 0:
				return f"{TERRACOTTA}{spin} {body}{RESET}"
			spark_raw = "*" if ASCII_MODE else "✻"
			_, track = _render_track(track_w, f"{TERRACOTTA}{body}{RESET}", sprite_len, tick, trail=f"{AMBER}{spark_raw}{OVERLAY0}")
			return f"{TERRACOTTA}{spin}{RESET} {track} {OVERLAY1}{state}{RESET}"

		if state == "tool_use":
			if ASCII_MODE:
				sym = "*" if alt else "+"
				return f"{PEACH}{spin} {body}{sym}{RESET}" if narrow else f"{PEACH}{spin} {body}{sym} {OVERLAY1}tool{RESET}"
			sym = "⚡" if alt else "✻"
			return f"{PEACH}{spin}{RESET} {TERRACOTTA}{body}{RESET}{AMBER}{sym}{RESET}" if narrow else f"{PEACH}{spin}{RESET} {TERRACOTTA}{body}{RESET}{AMBER}{sym}{RESET} {OVERLAY1}tool{RESET}"

		if state == "reviewing":
			eye = "[O_O]" if ASCII_MODE else "▐▛◉▜▌"
			if narrow or track_w == 0:
				return f"{SAPPHIRE}{spin} {eye}{RESET}"
			_, track = _render_track(track_w, f"{TERRACOTTA}{eye}{RESET}", 5, tick)
			return f"{SAPPHIRE}{spin}{RESET} {track} {OVERLAY1}review{RESET}"

		# Idle walking Mini-Clawd
		if narrow or track_w == 0:
			return f"{TERRACOTTA}{body}{RESET}"
		sparkle = "" if ASCII_MODE else f"{AMBER}✻{OVERLAY0}" if tick % 3 == 0 else ""
		_, track = _render_track(track_w, f"{TERRACOTTA}{body}{RESET}", 5, tick, sparkle=sparkle)
		return track

	if brand == "gemini":
		if state == "error":
			err_s = "*x+" if ASCII_MODE else "✦×✧"
			return f"{CRIMSON}{BOLD}{err_s}{RESET}" if narrow else f"{CRIMSON}{BOLD}{err_s} err{RESET}"

		if pct_int >= 80:
			warn_s = "*! +!" if ASCII_MODE else "✦! ✧!"
			return f"{CRIMSON}{warn_s}{RESET}" if narrow else f"{CRIMSON}{warn_s} compact?{RESET}"

		if last_exp_status == "keep":
			if ASCII_MODE:
				return f"{GREEN}* + * keep!{RESET}" if not narrow else f"{GREEN}*+* keep!{RESET}"
			pat = f"{SKY}✧ {LAVENDER}✦ {GREEN}★ {LAVENDER}✦ {SKY}✧{RESET}" if alt else f"{LAVENDER}✦ {SKY}✧ {GREEN}★ {SKY}✧ {LAVENDER}✦{RESET}"
			return f"{pat} {GREEN}keep!{RESET}" if not narrow else f"{SKY}✧{GREEN}★{LAVENDER}✦ {GREEN}keep!{RESET}"

		span_base = max(0, track_w - 3)
		_, going_right = _ping_pong(tick, span_base)

		if state in ("working", "thinking", "initializing", "authenticating"):
			if ASCII_MODE:
				comet = "~*+>" if going_right else "<+*~"
			else:
				comet = f"{SKY}∘{SAPPHIRE}✧{LAVENDER}✦»{RESET}" if going_right else f"{LAVENDER}«✦{SAPPHIRE}✧{SKY}∘{RESET}"
			if narrow or track_w == 0:
				return f"{LAVENDER}{spin}{RESET} {comet}"
			_, track = _render_track(track_w, comet, 4, tick, going_right=going_right)
			return f"{LAVENDER}{spin}{RESET} {track} {OVERLAY1}{state}{RESET}"

		if state == "tool_use":
			if ASCII_MODE:
				core = "<*>" if alt else "<+>"
				return f"{PEACH}{spin} {core}{RESET}" if narrow else f"{PEACH}{spin} {core} {OVERLAY1}tool{RESET}"
			core = f"{SAPPHIRE}✧⟨{LAVENDER}✦{SAPPHIRE}⟩{AMBER}⚡{RESET}" if alt else f"{LAVENDER}✦⟨{SKY}✧{LAVENDER}⟩{AMBER}⚡{RESET}"
			return f"{PEACH}{spin}{RESET} {core}" if narrow else f"{PEACH}{spin}{RESET} {core} {OVERLAY1}tool{RESET}"

		if state == "reviewing":
			radar = "(+*+)" if ASCII_MODE else f"{SAPPHIRE}✧({LAVENDER}✦{SAPPHIRE})✧{RESET}"
			if narrow or track_w == 0:
				return f"{SAPPHIRE}{spin}{RESET} {radar}"
			_, track = _render_track(track_w, radar, 5, tick)
			return f"{SAPPHIRE}{spin}{RESET} {track} {OVERLAY1}review{RESET}"

		# Idle Zero-G Twin-Star Comet
		if ASCII_MODE:
			comet = "~*+" if going_right else "+*~"
		else:
			comet = f"{SKY}∘{SAPPHIRE}✧{LAVENDER}✦{RESET}" if going_right else f"{LAVENDER}✦{SAPPHIRE}✧{SKY}∘{RESET}"
		if narrow or track_w == 0:
			return comet
		sparkle = "" if ASCII_MODE else (f"{SKY}∘{OVERLAY0}" if tick % 2 == 0 else "")
		_, track = _render_track(track_w, comet, 3, tick, going_right=going_right, sparkle=sparkle)
		return track

	# Other / fallback brand: orbital diamond
	if state == "error":
		return f"{CRIMSON}{BOLD}×{RESET}" if narrow else f"{CRIMSON}{BOLD}× err{RESET}"
	if pct_int >= 80:
		return f"{CRIMSON}!{RESET}" if narrow else f"{CRIMSON}! compact?{RESET}"
	if last_exp_status == "keep":
		return f"{GREEN}◆ keep!{RESET}"
	orb = "o#" if ASCII_MODE else f"{MAUVE}∘◆{RESET}"
	if narrow or track_w == 0:
		return f"{MAUVE}{spin}{RESET} {orb}" if state in ("working", "thinking", "tool_use", "reviewing") else orb
	_, track = _render_track(track_w, orb, 2, tick)
	return f"{MAUVE}{spin}{RESET} {track} {OVERLAY1}{state}{RESET}" if state in ("working", "thinking", "tool_use", "reviewing") else track


def render_companion(data: dict[str, Any], model: str, pct_int: int, last_exp_status: str, narrow: bool, term_width: int) -> str:
	if COMPANION_MODE == "off":
		return ""
	if narrow and 0 < term_width < 70:
		return ""

	tick = int(time.time() * 4)
	state = str(data.get("agent_state") or "").strip().lower()

	if COMPANION_MODE in ("brand", "visual"):
		brand = detect_brand(data, model)
		return _render_brand_stage(brand, state, pct_int, last_exp_status, narrow, term_width, tick)

	if COMPANION_MODE == "wave":
		n = len(WAVE_CHARSET)
		wave = "".join(WAVE_CHARSET[(tick + i) % n] for i in range(6))
		if state == "error":
			return f"{CRIMSON}{wave} err{RESET}"
		if state in ("working", "thinking", "tool_use", "reviewing", "initializing", "authenticating"):
			return f"{LAVENDER}{wave}{RESET}"
		if last_exp_status == "keep":
			return f"{GREEN}{wave} keep!{RESET}"
		if pct_int >= 80:
			return f"{AMBER}{wave}{RESET}"
		return f"{OVERLAY1}{wave}{RESET}"

	spin = SPINNER_FRAMES[tick % len(SPINNER_FRAMES)]
	alt = tick % 2 == 0

	if state == "error":
		return f"{CRIMSON}{BOLD}(=x_x=){RESET}" if narrow else f"{CRIMSON}{BOLD}(=x_x=) err{RESET}"

	if state in ("working", "thinking", "initializing", "authenticating"):
		if ASCII_MODE:
			face = f"{spin} (=^.^=) {state if not narrow else ''}".rstrip()
		else:
			spark = "✧" if alt else "✦"
			face = f"{spin} (=•̀ω•́=){spark}" if narrow else f"{spin} (=•̀ω•́=){spark} {state}"
		return f"{LAVENDER}{face}{RESET}"

	if state == "tool_use":
		if ASCII_MODE:
			face = f"{spin} (=^o^=) tool" if not narrow else f"{spin} (=^o^=)"
		else:
			sym = "✎" if alt else "⚡"
			face = f"{spin} (=^･o･^=){sym}" if narrow else f"{spin} (=^･o･^=){sym} tool"
		return f"{PEACH}{face}{RESET}"

	if state == "reviewing":
		if ASCII_MODE:
			face = f"{spin} (=o.o=) review" if not narrow else f"{spin} (=o.o=)"
		else:
			sym = "⌕" if alt else "✧"
			face = f"{spin} (=ΦωΦ=){sym}" if narrow else f"{spin} (=ΦωΦ=){sym} review"
		return f"{SAPPHIRE}{face}{RESET}"

	if pct_int >= 80:
		if ASCII_MODE:
			return f"{CRIMSON}(=;w;=) compact?{RESET}" if not narrow else f"{CRIMSON}(=;w;=){RESET}"
		return f"{CRIMSON}(=;ω;=) compact?{RESET}" if not narrow else f"{CRIMSON}(=;ω;=){RESET}"

	if last_exp_status == "keep":
		if ASCII_MODE:
			return f"{GREEN}* (=^v^=) keep!{RESET}" if not narrow else f"{GREEN}(=^v^=) keep!{RESET}"
		lead = "✧" if alt else "✦"
		note = "♪" if alt else "♫"
		return f"{GREEN}{lead} (=^▽^=) {note} keep!{RESET}" if not narrow else f"{GREEN}(=^▽^=) keep!{RESET}"

	# Gentle idle blink cycle
	if ASCII_MODE:
		idle_frames = ("(=^.^=)", "(=^.^=)", "(=-.-=)", "(=^.^=)")
	else:
		idle_frames = ("(=^･ω･^=)", "(=^･ω･^=)", "(=^-ω-^=)", "(=^･ｪ･^=)")
	return f"{MAUVE}{idle_frames[tick % len(idle_frames)]}{RESET}"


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


def parse_autoresearch_badge(cwd: str) -> tuple[str, str, list[tuple[float | None, str]]]:
	"""Return (formatted_badge, last_row_status, runs[(metric_float_or_None, status)])."""
	if not cwd:
		return "", "", []
	tsv = Path(cwd) / "results.tsv"
	if not tsv.is_file():
		return "", "", []
	try:
		lines = [ln for ln in tsv.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip()]
	except Exception:
		return "", "", []
	if len(lines) < 2:
		return "", "", []

	keeps = 0
	discards = 0
	crashes = 0
	total = 0
	last_keep_metric = ""
	last_status = ""
	runs: list[tuple[float | None, str]] = []
	for line in lines[1:]:
		parts = line.split("\t")
		if len(parts) < 3:
			continue
		total += 1
		metric = parts[1].strip()
		status = parts[2].strip().lower()
		last_status = status
		metric_val: float | None = None
		if metric and metric != "-":
			try:
				metric_val = float(metric)
			except ValueError:
				metric_val = None
		runs.append((metric_val, status))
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
		return "", "", []

	stats = (
		f"{GREEN}{keeps}{ICON_OK}{RESET} "
		f"{OVERLAY1}{discards}{ICON_FAIL}{RESET} "
		f"{CRIMSON}{crashes}{ICON_CRASH}{RESET}"
	)
	badge = f"{SAPPHIRE}{ICON_LAB}{RESET} {BOLD}{FG_DEFAULT}{total}{RESET} {OVERLAY1}({RESET}{stats}{OVERLAY1}){RESET}"
	if last_keep_metric:
		badge += f" {TEAL}{BOLD}{last_keep_metric}{RESET}"
	return badge, last_status, runs


def extract_context(data: dict[str, Any]) -> tuple[float, str]:
	ctx = data.get("context_window")
	if not isinstance(ctx, dict):
		return 0.0, ""

	used_pct = ctx.get("used_percentage")
	if used_pct is None:
		rem = ctx.get("remaining_percentage")
		used_pct = (100.0 - float(rem)) if rem is not None else 0.0
	try:
		pct_val = max(0.0, min(100.0, float(used_pct)))
	except Exception:
		pct_val = 0.0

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
	return pct_val, tok_str


def shorten_bucket_label(name: str) -> str:
	low = name.lower()
	if "5h" in low or "five" in low:
		return "5h"
	if "week" in low or "7d" in low or "seven" in low:
		return "7d"
	cleaned = low.replace("gemini-", "").replace("claude-", "").replace("openai-", "")
	return cleaned[:8]


def extract_quotas(data: dict[str, Any], model_name: str) -> list[tuple[str, float, str]]:
	"""Return list of (label, used_pct_float, reset_str)."""
	items: list[tuple[str, float, str]] = []

	# 1. Antigravity (agy) quota map — active model pool only, skip disabled
	quota = data.get("quota")
	if isinstance(quota, dict) and quota:
		enabled: dict[str, dict[str, Any]] = {}
		for key, entry in quota.items():
			if not isinstance(entry, dict) or entry.get("disabled"):
				continue
			rem = entry.get("remaining_fraction")
			if not isinstance(rem, (int, float)):
				continue
			enabled[key] = entry

		if enabled:
			model_obj = data.get("model")
			model_parts = [model_name]
			if isinstance(model_obj, dict):
				for field in ("id", "display_name"):
					val = model_obj.get(field)
					if isinstance(val, str):
						model_parts.append(val)
			model_str = " ".join(model_parts).lower()
			is_gemini_pool = any(tok in model_str for tok in ("gemini", "orchestrator", "neon", "carbon", "hydrogen", "argon"))
			preferred_prefix = "gemini-" if is_gemini_pool else "3p-"

			matched_keys = [k for k in enabled if k.lower().startswith(preferred_prefix)]
			selected_keys = matched_keys if matched_keys else list(enabled.keys())

			prefixes = {k.split("-", 1)[0].lower() for k in selected_keys if "-" in k}
			show_prefix = len(prefixes) > 1

			def sort_key(k: str) -> tuple[str, int, str]:
				lk = k.lower()
				pool = lk.split("-", 1)[0] if "-" in lk else ""
				if "5h" in lk:
					win = 0
				elif "week" in lk or "7d" in lk:
					win = 1
				else:
					win = 2
				return (pool, win, lk)

			for key in sorted(selected_keys, key=sort_key):
				entry = enabled[key]
				rem = float(entry["remaining_fraction"])
				used_pct = (1.0 - max(0.0, min(1.0, rem))) * 100.0
				reset_sec = entry.get("reset_in_seconds")
				reset_str = fmt_duration(reset_sec) if isinstance(reset_sec, (int, float)) else "--"
				label = shorten_bucket_label(key)
				if show_prefix and "-" in key:
					pref = key.split("-", 1)[0].lower()
					pref_short = "gem" if pref == "gemini" else pref
					label = f"{pref_short} {label}"
				items.append((label, used_pct, reset_str))
			if items:
				return items

	# 2. Claude Code native rate_limits in stdin JSON
	rate_limits = data.get("rate_limits")
	if isinstance(rate_limits, dict):
		for key, label, kind in (
			("five_hour", "5h", "5h"),
			("seven_day", "7d", "7d"),
		):
			bucket = rate_limits.get(key)
			if isinstance(bucket, dict):
				used = bucket.get("used_percentage")
				if used is None and isinstance(bucket.get("utilization"), (int, float)):
					used = bucket["utilization"]
				if isinstance(used, (int, float)):
					reset_str = fmt_iso_jst(bucket.get("resets_at"), kind)
					items.append((label, float(used), reset_str))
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
			for key, label, kind in (
				("five_hour", "5h", "5h"),
				("seven_day", "7d", "7d"),
			):
				bucket = cached.get(key)
				if isinstance(bucket, dict) and isinstance(bucket.get("utilization"), (int, float)):
					reset_str = fmt_iso_jst(bucket.get("resets_at"), kind)
					items.append((label, float(bucket["utilization"]), reset_str))
	return items


def extract_session_telemetry(data: dict[str, Any]) -> str:
	cost = data.get("cost")
	if not isinstance(cost, dict):
		return ""
	parts: list[str] = []
	usd = cost.get("total_cost_usd")
	if isinstance(usd, (int, float)) and usd > 0:
		parts.append(f"${float(usd):.2f}")
	dur_ms = cost.get("total_duration_ms")
	if isinstance(dur_ms, (int, float)) and dur_ms >= 60_000:
		parts.append(fmt_duration(float(dur_ms) / 1000.0))
	elif isinstance(dur_ms, (int, float)) and dur_ms >= 1_000:
		parts.append(f"{int(dur_ms // 1000)}s")
	if not parts:
		return ""
	return f"{OVERLAY1}{f' {MID_DOT} '.join(parts)}{RESET}"


def _state_caption(state: str, pct_int: int, last_exp_status: str, tick: int) -> str:
	spin = SPINNER_FRAMES[tick % len(SPINNER_FRAMES)]
	if state == "error":
		return f"{CRIMSON}{BOLD}err{RESET}"
	if pct_int >= 80:
		return f"{CRIMSON}compact?{RESET}"
	if last_exp_status == "keep":
		spark = "✦" if tick % 2 == 0 else "✧"
		return f"{GREEN}{spark} keep!{RESET}"
	if state in ("working", "thinking", "initializing", "authenticating"):
		return f"{LAVENDER}{spin} {state}{RESET}"
	if state == "tool_use":
		return f"{PEACH}{spin} tool{RESET}"
	if state == "reviewing":
		return f"{SAPPHIRE}{spin} review{RESET}"
	return f"{OVERLAY1}ready{RESET}"


def _render_dashboard(
	data: dict[str, Any],
	model: str,
	pct_val: float,
	pct_int: int,
	tok_str: str,
	loc_parts: list[str],
	badge: str,
	last_exp_status: str,
	exp_runs: list[tuple[float | None, str]],
	quotas: list[tuple[str, float, str]],
	telemetry: str,
	term_width: int,
) -> str:
	tick = int(time.time() * 4)
	brand = detect_brand(data, model)
	state = str(data.get("agent_state") or "").strip().lower()

	# 3 responsive tiers so the campfire stays visible even inside Neovim vertical splits
	if term_width == 0 or term_width >= 105:
		tier = "wide"
		stage_w = 18
		ctx_bar_w = 12
		q_bar_w = 8
		divider = f"  {OVERLAY0}{SEP_BAR}{RESET}  "
		div_w = 5
		disp_model = model
		sep = f"  {OVERLAY1}{SEP_BAR}{RESET}  "
		show_clock = True
		show_q_bars = True
		show_q_reset = True
	elif term_width >= 76:
		tier = "medium"
		stage_w = 14
		ctx_bar_w = 8
		q_bar_w = 5
		divider = f" {OVERLAY0}{SEP_BAR}{RESET} "
		div_w = 3
		disp_model = compact_model_name(model)
		sep = f" {OVERLAY1}{SEP_BAR}{RESET} "
		show_clock = True
		show_q_bars = False
		show_q_reset = True
	else:
		tier = "compact"
		stage_w = 12
		ctx_bar_w = 5
		q_bar_w = 0
		divider = f" {OVERLAY0}{SEP_BAR}{RESET} "
		div_w = 3
		disp_model = compact_model_name(model)
		sep = f" {OVERLAY1}{SEP_BAR}{RESET} "
		show_clock = False
		show_q_bars = False
		show_q_reset = False

	# Row 1: Brand Pill + Mode Pill + Modifiers + Live State (+ JST Clock)
	pill = render_brand_pill(data, disp_model)
	mode_seg = render_mode_segment(data, disp_model)
	r1_left = f"{pill} {mode_seg}" if mode_seg else pill
	caption = _state_caption(state, pct_int, last_exp_status, tick)
	r1_parts = [r1_left]
	if tier != "compact" or state in ("working", "thinking", "tool_use", "reviewing", "error") or last_exp_status == "keep" or pct_int >= 80:
		r1_parts.append(caption)
	if show_clock:
		r1_parts.append(f"{FG_DEFAULT}{datetime.now(tz=JST).strftime('%H:%M')}{RESET}")
	row1 = sep.join(r1_parts)

	# Row 2: Project Folder (bold) + Git Branch/Dirty + Diff + Autoresearch + Cost/Duration
	loc_block = ("  " if tier == "wide" else " ").join(loc_parts)
	r2_groups = [loc_block]
	if badge:
		r2_groups.append(badge)
	if telemetry and tier != "compact":
		r2_groups.append(telemetry.replace(OVERLAY1, FG_DEFAULT))
	row2 = sep.join(r2_groups)

	# Row 3: High-contrast CTX bar (bold label + semantic colored % + crisp default fg tokens)
	ctx_color = color_for_pct(pct_int)
	row3 = f"{BOLD}{FG_DEFAULT}CTX{RESET}  {smooth_bar(pct_val, width=ctx_bar_w, color=ctx_color)}  {ctx_color}{BOLD}{pct_int:3d}%{RESET}"
	if tok_str:
		row3 += f"  {FG_DEFAULT}{tok_str}{RESET}"

	# Row 4: High-contrast side-by-side 5h & 7d quotas
	def fmt_q(item: tuple[str, float, str]) -> str:
		label, used_val, reset_str = item
		used_int = int(round(used_val))
		qcolor = color_for_pct(used_int)
		if show_q_bars:
			return f"{BOLD}{FG_DEFAULT}{label}{RESET}  {smooth_bar(used_val, width=q_bar_w, color=qcolor)}  {qcolor}{BOLD}{used_int:3d}%{RESET} {FG_DEFAULT}({reset_str}){RESET}"
		if show_q_reset:
			return f"{BOLD}{FG_DEFAULT}{label}{RESET} {qcolor}{BOLD}{used_int}%{RESET} {FG_DEFAULT}({reset_str}){RESET}"
		return f"{BOLD}{FG_DEFAULT}{label}{RESET} {qcolor}{BOLD}{used_int}%{RESET}"

	if len(quotas) >= 2:
		row4 = f"{fmt_q(quotas[0])}{sep}{fmt_q(quotas[1])}"
	elif len(quotas) == 1:
		row4 = fmt_q(quotas[0])
	else:
		row4 = f"{BOLD}{FG_DEFAULT}quota{RESET}  {FG_DEFAULT}--{RESET}"

	left_rows = [row1, row2, row3, row4]
	panel_rows = visuals.render_visual_panel(brand, state, pct_int, last_exp_status, exp_runs, tick, width=stage_w)

	max_left = max(visible_width(r) for r in left_rows)
	if term_width > 0:
		max_allowed = max(20, term_width - div_w - stage_w)
		left_w = min(max_left, max_allowed)
	else:
		left_w = max_left

	out_lines: list[str] = []
	for lr, pr in zip(left_rows, panel_rows):
		fitted = truncate_visible(lr, left_w)
		pad = max(0, left_w - visible_width(fitted))
		out_lines.append(f"{fitted}{' ' * pad}{divider}{pr}")
	return "\n".join(out_lines) + "\n"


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

	raw_width = data.get("terminal_width")
	term_width = int(raw_width) if isinstance(raw_width, (int, float)) and int(raw_width) > 0 else 0
	if term_width == 0:
		env_cols = os.environ.get("COLUMNS", "")
		if env_cols.isdigit() and int(env_cols) > 0:
			term_width = int(env_cols)
	narrow = 0 < term_width < 95
	ctx_width = 5 if narrow else 8
	quota_width = 6 if narrow else 10

	# Context segment
	pct_val, tok_str = extract_context(data)
	pct_int = int(round(pct_val))

	# Workspace + Git + Diff segment
	ws = data.get("workspace")
	cwd = ""
	if isinstance(ws, dict):
		cwd = str(ws.get("current_dir") or "")
	if not cwd:
		cwd = str(data.get("cwd") or os.getcwd())
	dir_name = Path(cwd).name or cwd

	loc_parts = [f"{SAPPHIRE}{ICON_FOLDER}{RESET} {BOLD}{FG_DEFAULT}{dir_name}{RESET}"]
	branch, dirty = get_git_info(data, cwd)
	if branch:
		b_str = f"{MAUVE}{ICON_BRANCH} {branch}{RESET}"
		if dirty:
			b_str += f" {PEACH}{ICON_DIRTY}{RESET}"
		loc_parts.append(b_str)

	cost = data.get("cost")
	if isinstance(cost, dict) and ("total_lines_added" in cost or "total_lines_removed" in cost):
		added = int(cost.get("total_lines_added") or 0)
		removed = int(cost.get("total_lines_removed") or 0)
		if added > 0 or removed > 0:
			loc_parts.append(f"{GREEN}+{added}{OVERLAY1}/{CRIMSON}-{removed}{RESET}")

	badge, last_exp_status, exp_runs = parse_autoresearch_badge(cwd)
	quotas = extract_quotas(data, model)
	telemetry = extract_session_telemetry(data)

	# High-contrast 4-row dashboard + responsive AI-colored Token Campfire (down to 54 cols for Neovim splits)
	can_show_dashboard = (
		COMPANION_MODE == "visual"
		and not ASCII_MODE
		and not NO_COLOR
		and (term_width == 0 or term_width >= 54)
	)
	if can_show_dashboard:
		return _render_dashboard(
			data, model, pct_val, pct_int, tok_str,
			loc_parts, badge, last_exp_status, exp_runs,
			quotas, telemetry, term_width,
		)

	ctx_color = color_for_pct(pct_int)
	ctx_seg = f"{OVERLAY1}ctx{RESET} {smooth_bar(pct_val, width=ctx_width, color=ctx_color)} {ctx_color}{BOLD}{pct_int}%{RESET}"
	if tok_str:
		ctx_seg += f" {OVERLAY1}{tok_str}{RESET}"

	sep = f"  {OVERLAY1}{SEP_BAR}{RESET}  "
	pill = render_brand_pill(data, model)
	mode_seg = render_mode_segment(data, model)
	lead = f"{pill} {mode_seg}" if mode_seg else pill
	line1_parts = [f"{lead}  {ctx_seg}", " ".join(loc_parts)]

	if badge:
		line1_parts.append(badge)

	lines = [sep.join(line1_parts)]

	# Line 2: Quotas + Brand Character Stage + Cost/Duration + JST Clock
	companion = render_companion(data, model, pct_int, last_exp_status, narrow=narrow, term_width=term_width)
	clock_str = "" if narrow else f"{OVERLAY1}{datetime.now(tz=JST).strftime('%H:%M')}{RESET}"

	if narrow:
		if quotas:
			formatted = []
			for label, used_val, reset_str in quotas:
				used_int = int(round(used_val))
				qcolor = color_for_pct(used_int)
				bar = smooth_bar(used_val, width=quota_width, color=qcolor)
				formatted.append(
					f"{OVERLAY1}{label}{RESET} {bar} {qcolor}{BOLD}{used_int}%{RESET} {OVERLAY1}{MID_DOT} {reset_str}{RESET}"
				)
			if companion:
				lines.append(f"{OVERLAY1}{TREE_CORNER}{RESET} {formatted[0]}  {companion}")
			else:
				lines.append(f"{OVERLAY1}{TREE_CORNER}{RESET} {formatted[0]}")
			indent = " " * (len(TREE_CORNER) + 1)
			for extra in formatted[1:]:
				lines.append(f"{indent}{extra}")
			if telemetry:
				lines.append(f"{indent}{telemetry}")
		else:
			tail_bits = [x for x in (companion, telemetry) if x]
			if tail_bits:
				lines.append(f"{OVERLAY1}{TREE_CORNER}{RESET} {f'  {OVERLAY1}{SEP_BAR}{RESET}  '.join(tail_bits)}")
	else:
		line2_parts: list[str] = []
		for label, used_val, reset_str in quotas:
			used_int = int(round(used_val))
			qcolor = color_for_pct(used_int)
			bar = smooth_bar(used_val, width=quota_width, color=qcolor)
			line2_parts.append(
				f"{OVERLAY1}{label}{RESET} {bar} {qcolor}{BOLD}{used_int}%{RESET} {OVERLAY1}{MID_DOT} {reset_str}{RESET}"
			)
		if companion:
			line2_parts.append(companion)
		if telemetry:
			line2_parts.append(telemetry)
		if clock_str:
			line2_parts.append(clock_str)
		if line2_parts:
			quota_sep = f"  {OVERLAY1}{SEP_BAR}{RESET}  "
			lines.append(f"{OVERLAY1}{TREE_CORNER}{RESET} {quota_sep.join(line2_parts)}")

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

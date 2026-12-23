#!/usr/bin/env python3
"""Transparent-background Half-Block (18x8px -> 4 terminal rows) Token Campfire.

Each AI burns tokens in its own signature flame palette:
- Claude: warm white-gold -> amber -> Anthropic terracotta -> deep ember
- Gemini / Antigravity: ice-white -> electric cyan -> sapphire -> lavender -> indigo
- Autoresearch `keep!`: emerald-teal magic fire with gold sparks
- High context (>=80%) / error: flaring crimson outer tips

Pure Python 3 standard library.
"""

from __future__ import annotations

import math
from typing import TypeAlias

RGB: TypeAlias = tuple[int, int, int]
Canvas: TypeAlias = list[list[RGB | None]]

RESET = "\033[0m"
STAGE_W = 18
STAGE_H = 8

# Wood logs
WOOD_DARK: RGB = (92, 58, 36)
WOOD_MID: RGB = (136, 88, 52)
WOOD_ASH: RGB = (74, 62, 58)

# Flame heat ramps: (core_hot, inner, mid, outer, tip_cool)
RAMP_CLAUDE: tuple[RGB, RGB, RGB, RGB, RGB] = (
	(255, 244, 180),  # White-gold core
	(253, 210, 72),   # Bright gold
	(245, 130, 32),   # Flame orange
	(217, 100, 62),   # Anthropic terracotta
	(185, 48, 36),    # Deep ember
)
RAMP_GEMINI: tuple[RGB, RGB, RGB, RGB, RGB] = (
	(224, 247, 255),  # Ice-white core
	(56, 189, 248),   # Electric cyan
	(59, 130, 246),   # Sapphire
	(139, 124, 248),  # Gemini lavender
	(91, 60, 210),    # Deep indigo
)
RAMP_OTHER: tuple[RGB, RGB, RGB, RGB, RGB] = (
	(245, 208, 254),
	(216, 180, 254),
	(168, 85, 247),
	(126, 34, 206),
	(88, 28, 135),
)
RAMP_KEEP: tuple[RGB, RGB, RGB, RGB, RGB] = (
	(209, 250, 229),  # Mint-white core
	(110, 231, 183),  # Bright mint
	(16, 185, 129),   # Emerald
	(20, 184, 166),   # Teal
	(251, 191, 36),   # Gold tips
)
RAMP_ALERT_TIP: RGB = (225, 29, 72)


def _fg(rgb: RGB) -> str:
	return f"\033[38;2;{rgb[0]};{rgb[1]};{rgb[2]}m"


def _bg(rgb: RGB) -> str:
	return f"\033[48;2;{rgb[0]};{rgb[1]};{rgb[2]}m"


def _lerp_rgb(c1: RGB, c2: RGB, t: float) -> RGB:
	k = max(0.0, min(1.0, t))
	return (
		int(round(c1[0] + (c2[0] - c1[0]) * k)),
		int(round(c1[1] + (c2[1] - c1[1]) * k)),
		int(round(c1[2] + (c2[2] - c1[2]) * k)),
	)


def _heat_color(heat: float, ramp: tuple[RGB, RGB, RGB, RGB, RGB], alert: bool) -> RGB:
	"""Map heat in [0.0 (cool tip) .. 1.0 (white-hot core)] to RGB."""
	h = max(0.0, min(1.0, heat))
	c_core, c_in, c_mid, c_out, c_tip = ramp
	if alert and h < 0.35:
		return _lerp_rgb(RAMP_ALERT_TIP, c_out, h / 0.35)
	if h >= 0.80:
		return _lerp_rgb(c_in, c_core, (h - 0.80) / 0.20)
	if h >= 0.55:
		return _lerp_rgb(c_mid, c_in, (h - 0.55) / 0.25)
	if h >= 0.28:
		return _lerp_rgb(c_out, c_mid, (h - 0.28) / 0.27)
	return _lerp_rgb(c_tip, c_out, h / 0.28)


def render_halfblock_canvas(canvas: Canvas, width: int = STAGE_W) -> list[str]:
	rows: list[str] = []
	for y in range(0, STAGE_H, 2):
		top_row = canvas[y]
		bot_row = canvas[y + 1]
		buf: list[str] = []
		for x in range(width):
			tc = top_row[x]
			bc = bot_row[x]
			if tc is None and bc is None:
				buf.append(" ")
			elif tc is not None and bc is None:
				buf.append(f"{_fg(tc)}▀{RESET}")
			elif tc is None and bc is not None:
				buf.append(f"{_fg(bc)}▄{RESET}")
			elif tc == bc:
				buf.append(f"{_fg(tc)}█{RESET}")
			else:
				buf.append(f"{_fg(tc)}{_bg(bc)}▀{RESET}")
		rows.append("".join(buf))
	return rows


def render_campfire(brand: str, state: str, pct_int: int, last_exp_status: str, tick: int, width: int = STAGE_W) -> list[str]:
	"""Render a width x 8px (4 rows x width cols) AI-colored Token Campfire.

	Scales cleanly for Neovim vertical splits (10..18 cols wide) with stark
	contrast between cozy `idle` flame and roaring 3-tongue active blaze.
	"""
	w = max(10, min(STAGE_W, int(width)))
	canvas: Canvas = [[None for _ in range(w)] for _ in range(STAGE_H)]

	if last_exp_status == "keep":
		ramp = RAMP_KEEP
	elif brand == "claude":
		ramp = RAMP_CLAUDE
	elif brand == "gemini":
		ramp = RAMP_GEMINI
	else:
		ramp = RAMP_OTHER

	active = state in ("working", "thinking", "tool_use", "reviewing", "initializing", "authenticating")
	alert = state == "error" or pct_int >= 80
	blazing = active or alert or last_exp_status == "keep"
	pct_boost = max(0.0, min(1.0, pct_int / 100.0))

	center_x = (w - 1) / 2.0
	scale = w / float(STAGE_W)

	if blazing:
		# Dramatic roaring blaze: 3 leaping flame tongues + wide ember bed + spark shower
		sway_speed = 1.45
		phase = tick * sway_speed
		spark_count = 12 if state == "tool_use" else max(7, int(round(10 * scale)))

		# 1. Wide glowing ember bed & charred log tips (y = 6..7)
		log_start = max(0, int(round(2 * scale)))
		log_end = min(w - 1, w - 1 - log_start)
		for x in (log_start, log_start + 1, log_end - 1, log_end):
			if 0 <= x < w:
				canvas[6][x] = WOOD_MID if x in (log_start + 1, log_end - 1) else WOOD_DARK
		for x in range(log_start, log_end + 1):
			if x in (log_start, log_start + 1, log_end - 1, log_end):
				canvas[7][x] = WOOD_DARK if x in (log_start, log_end) else WOOD_MID
			else:
				glow = 0.65 + 0.30 * (0.5 + 0.5 * math.sin(phase * 1.6 + x * 0.85)) + 0.15 * pct_boost
				canvas[7][x] = _heat_color(glow, ramp, alert)

		# 2. Three roaring jagged flame tongues (central pillar + left/right leaping flames)
		left_cx = center_x - 3.5 * scale + 0.7 * scale * math.sin(phase * 1.1)
		right_cx = center_x + 3.5 * scale + 0.7 * scale * math.cos(phase * 1.25)
		mid_cx = center_x + 0.5 * scale * math.sin(phase * 0.9)

		left_peak = 5.6 + 1.4 * (0.5 + 0.5 * math.sin(phase * 1.3 + 0.4))
		right_peak = 5.4 + 1.6 * (0.5 + 0.5 * math.cos(phase * 1.5 - 0.6))
		mid_peak = 7.4 + 0.8 * math.sin(phase * 1.8) + 0.4 * pct_boost

		mid_r = max(2.2, 3.9 * scale)
		side_r = max(1.6, 2.9 * scale)
		fx_start = max(0, log_start - 1)
		fx_end = min(w, log_end + 2)

		for x in range(fx_start, fx_end):
			h_mid = mid_peak * max(0.0, 1.0 - (abs(x - mid_cx) / mid_r) ** 1.6)
			h_left = left_peak * max(0.0, 1.0 - (abs(x - left_cx) / side_r) ** 1.5)
			h_right = right_peak * max(0.0, 1.0 - (abs(x - right_cx) / side_r) ** 1.5)
			col_h = max(h_mid, h_left, h_right)
			if col_h <= 0.3:
				continue
			turb = 0.75 * math.sin(x * 1.7 + phase * 1.3) + 0.45 * math.cos(x * 2.3 - phase * 1.6)
			top_h = int(round(max(0.0, min(7.9, col_h + turb * 0.65))))
			if top_h <= 0:
				continue

			for i in range(top_h):
				y = 6 - i
				if y < 0:
					continue
				lean = int(round(math.sin(phase * 1.2 + i * 0.7 + x * 0.35) * (0.65 * scale if i >= 3 else 0.0)))
				px = x + lean
				if not (0 <= px < w):
					continue

				v_cool = i / max(1.0, float(top_h))
				h_cool = min(1.0, abs(x - center_x) / max(2.5, 6.2 * scale))
				core_bonus = 0.32 if (i <= 2 and abs(x - center_x) <= 3.5 * scale) else 0.0
				flicker = 0.10 * math.sin(phase * 2.3 + x * 1.4 + i * 0.8)
				heat = 1.08 + core_bonus - (0.66 * v_cool + 0.32 * h_cool) + flicker
				canvas[y][px] = _heat_color(heat, ramp, alert)

		# 3. Dense shower of fast-rising white-hot & brand-colored sparks (y = 0..5)
		for s_idx in range(spark_count):
			speed = 1.15 if s_idx % 2 == 0 else 0.85
			prog = (tick * speed + s_idx * (6.2 / spark_count)) % 6.2
			sy = int(5 - prog)
			if not (0 <= sy <= 5):
				continue
			spread = ((s_idx % 7) - 3.0) * 2.35 * scale
			sx = int(round(center_x + spread + math.sin(prog * 1.8 + s_idx * 1.9) * 1.6 * scale))
			if not (0 <= sx < w):
				continue
			if canvas[sy][sx] is None:
				if last_exp_status == "keep" and s_idx % 2 == 0:
					canvas[sy][sx] = (251, 191, 36)
				elif s_idx % 3 == 0 and sy <= 2:
					canvas[sy][sx] = ramp[0]
				else:
					spark_heat = max(0.25, 1.0 - (prog / 6.2) * 0.72)
					canvas[sy][sx] = _heat_color(spark_heat, ramp, alert)

		return render_halfblock_canvas(canvas, width=w)

	# Cozy compact idle campfire (stark contrast against blazing active state)
	base_height = 4.6 + 0.6 * pct_boost
	sway_speed = 0.40
	spark_count = 4
	phase = tick * sway_speed

	# 1. Crossed wood logs & gentle pulsing ember bed (y = 6..7)
	log_start = max(0, int(round(4 * scale)))
	log_end = min(w - 1, w - 1 - log_start)
	ember_start = log_start + 2
	ember_end = log_end - 2
	for x in (log_start, log_start + 1, log_end - 1, log_end):
		if 0 <= x < w:
			canvas[6][x] = WOOD_MID if x in (log_start + 1, log_end - 1) else WOOD_DARK
	for x in range(log_start, log_end + 1):
		if x in (log_start, log_start + 1, log_end - 1, log_end):
			canvas[7][x] = WOOD_DARK if x in (log_start, log_end) else WOOD_MID
		elif ember_start <= x <= ember_end:
			glow = 0.35 + 0.25 * (0.5 + 0.5 * math.sin(phase * 1.2 + x * 0.9)) + 0.15 * pct_boost
			canvas[7][x] = _heat_color(glow, ramp, alert)
		else:
			canvas[7][x] = WOOD_ASH

	# 2. Compact cozy single teardrop flame
	flame_r = max(2.0, 3.2 * scale)
	fx_start = max(0, int(math.floor(center_x - flame_r)))
	fx_end = min(w, int(math.ceil(center_x + flame_r)) + 1)
	for x in range(fx_start, fx_end):
		dx = x - center_x
		radial = abs(dx) / flame_r
		if radial > 1.0:
			continue
		profile = max(0.0, 1.0 - radial * radial)
		tongue_wave = 0.55 * math.sin(x * 1.05 + phase) + 0.30 * math.cos(x * 1.6 - phase * 1.2)
		top_h = int(round(max(0.0, min(6.0, (base_height * profile) + (tongue_wave * profile * 0.65)))))
		if top_h <= 0:
			continue

		for i in range(top_h):
			y = 6 - i
			if y < 0:
				continue
			lean = int(round(math.sin(phase + i * 0.5) * (0.35 if i >= 3 else 0.0)))
			px = x + lean
			if not (0 <= px < w):
				continue
			v_cool = i / max(1.0, float(top_h))
			h_cool = min(1.0, abs(dx) / flame_r)
			heat = 0.95 - (0.68 * v_cool + 0.32 * h_cool)
			canvas[y][px] = _heat_color(heat, ramp, alert)

	# 3. A few slow gentle sparks drifting up
	for s_idx in range(spark_count):
		prog = (tick * 0.32 + s_idx * 1.5) % 6.0
		sy = int(5 - prog)
		if not (0 <= sy <= 5):
			continue
		drift_base = (-2.0 if s_idx % 2 == 0 else 2.0) * scale
		sx = int(round(center_x + drift_base + math.sin(prog * 1.3 + s_idx * 2.0) * 1.1 * scale))
		if 0 <= sx < w and canvas[sy][sx] is None:
			spark_heat = max(0.18, 0.85 - (prog / 6.0) * 0.70)
			canvas[sy][sx] = _heat_color(spark_heat, ramp, alert)

	return render_halfblock_canvas(canvas, width=w)


def render_visual_panel(
	brand: str,
	state: str,
	pct_int: int,
	last_exp_status: str,
	exp_runs: list[tuple[float | None, str]],
	tick: int,
	width: int = STAGE_W,
) -> list[str]:
	"""Return exact 4 terminal lines (width visible cols wide) of the AI-colored Token Campfire."""
	del exp_runs  # Signature preserved for render.py compatibility
	return render_campfire(brand, state, pct_int, last_exp_status, tick, width=width)

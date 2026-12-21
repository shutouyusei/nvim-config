#!/usr/bin/env bash
set -euo pipefail

CONFIG_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
AI_DIR="$CONFIG_DIR/ai"
CHECK_ONLY=0
STATUS=0

usage() {
	cat <<'EOF'
Usage: sync_ai.sh [--check]

Idempotently symlink shared AI rules (AGENTS.md) and skills (ai/skills/*)
into Claude Code (~/.claude) and Antigravity/Gemini (~/.gemini) directories.

Options:
  --check   Verify symlinks without modifying anything (exit 0 if healthy)
  -h, --help Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
	case "$1" in
		--check) CHECK_ONLY=1 ;;
		-h|--help)
			usage
			exit 0
			;;
		*)
			echo "Unknown option: $1" >&2
			usage >&2
			exit 1
			;;
	esac
	shift
done

log() { printf '[ai-sync] %s\n' "$*"; }
warn() { printf '[ai-sync] WARN: %s\n' "$*" >&2; }

if [[ ! -f "$AI_DIR/AGENTS.md" ]]; then
	warn "Missing $AI_DIR/AGENTS.md"
	exit 1
fi

timestamp="$(date +%Y%m%d%H%M%S)"

ensure_link() {
	local src="$1"
	local dst="$2"
	local current=""

	if [[ -L "$dst" ]]; then
		current="$(readlink "$dst")"
		if [[ "$current" == "$src" ]]; then
			return 0
		fi
	fi

	if [[ "$CHECK_ONLY" -eq 1 ]]; then
		if [[ -L "$dst" ]]; then
			warn "Outdated link: $dst -> $current (expected $src)"
		elif [[ -e "$dst" ]]; then
			warn "Unlinked existing path: $dst (expected symlink -> $src)"
		else
			warn "Missing link: $dst -> $src"
		fi
		STATUS=1
		return 0
	fi

	mkdir -p "$(dirname "$dst")"

	if [[ -L "$dst" || -e "$dst" ]]; then
		local backup="${dst}.bak.${timestamp}"
		mv "$dst" "$backup"
		log "Backed up existing $dst -> $backup"
	fi

	ln -s "$src" "$dst"
	log "Linked $dst -> $src"
}

prune_dangling_managed_links() {
	local dir="$1"
	local prefix="$AI_DIR/skills/"

	if [[ ! -d "$dir" ]]; then
		return 0
	fi

	local entry target
	for entry in "$dir"/*; do
		[[ -L "$entry" ]] || continue
		target="$(readlink "$entry")"
		if [[ "$target" == "$prefix"* && ! -e "$entry" ]]; then
			if [[ "$CHECK_ONLY" -eq 1 ]]; then
				warn "Dangling managed link: $entry -> $target"
				STATUS=1
			else
				rm "$entry"
				log "Removed dangling managed link: $entry"
			fi
		fi
	done
}

# Rule symlinks (single source of truth: $AI_DIR/AGENTS.md)
RULE_TARGETS=(
	"$HOME/.claude/CLAUDE.md"
	"$HOME/.gemini/config/rules/AGENTS.md"
	"$HOME/.gemini/GEMINI.md"
)

for dst in "${RULE_TARGETS[@]}"; do
	ensure_link "$AI_DIR/AGENTS.md" "$dst"
done

# Skill symlinks (per-skill so unrelated user skills remain untouched)
SKILL_ROOTS=(
	"$HOME/.claude/skills"
	"$HOME/.gemini/config/skills"
	"$HOME/.gemini/skills"
)

if [[ -d "$AI_DIR/skills" ]]; then
	for skill_dir in "$AI_DIR/skills"/*; do
		[[ -d "$skill_dir" && -f "$skill_dir/SKILL.md" ]] || continue
		skill_name="$(basename "$skill_dir")"
		for root in "${SKILL_ROOTS[@]}"; do
			ensure_link "$skill_dir" "$root/$skill_name"
		done
	done
fi

for root in "${SKILL_ROOTS[@]}"; do
	prune_dangling_managed_links "$root"
done

# Status line symlinks (unified Claude Code & Antigravity status line)
if [[ -f "$AI_DIR/statusline/statusline.sh" ]]; then
	ensure_link "$AI_DIR/statusline/statusline.sh" "$HOME/.claude/statusline-command.sh"
	ensure_link "$AI_DIR/statusline/statusline.sh" "$HOME/.gemini/statusline.sh"
fi

if [[ "$CHECK_ONLY" -eq 1 ]]; then
	if [[ "$STATUS" -eq 0 ]]; then
		log "All AI rules and skills symlinks are up to date."
	fi
	exit "$STATUS"
fi

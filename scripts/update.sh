#!/usr/bin/env bash
set -euo pipefail

CONFIG_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOCAL_BIN="$HOME/.local/bin"
export PATH="$LOCAL_BIN:$PATH"

SYNC_ONLY=0
SKIP_NVIM=0

usage() {
	cat <<'EOF'
Usage: update.sh [OPTIONS]

Upgrade or sync Neovim, vim.pack plugins, Treesitter parsers, and Mason tools.

Options:
  --sync-only   Safe multi-PC sync: pulls fast-forward only when repo is clean and restores nvim-pack-lock.json
  --skip-nvim   Skip upgrading the Neovim binary (maintainer mode only)
  -h, --help    Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
	case "$1" in
		--sync-only) SYNC_ONLY=1 ;;
		--skip-nvim) SKIP_NVIM=1 ;;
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

log() { printf '[nvim-update] %s\n' "$*"; }
warn() { printf '[nvim-update] WARN: %s\n' "$*" >&2; }
have() { command -v "$1" >/dev/null 2>&1; }

upgrade_nvim_if_needed() {
	local os
	os="$(uname -s)"
	if [[ "$os" == "Darwin" ]]; then
		if have brew; then
			log "Upgrading Neovim via Homebrew..."
			brew update >/dev/null
			brew upgrade neovim || true
		fi
	elif [[ "$os" == "Linux" ]]; then
		local raw_arch arch current latest asset tmp
		raw_arch="$(uname -m)"
		case "$raw_arch" in
			arm64|aarch64) arch="arm64" ;;
			x86_64|amd64) arch="x86_64" ;;
			*)
				warn "Unsupported architecture: $raw_arch"
				return
				;;
		esac
		current="0.0.0"
		if have nvim; then
			current="$(nvim --version | head -n1 | sed -E 's/^NVIM v([0-9]+\.[0-9]+\.[0-9]+).*/\1/')"
		fi
		latest="$(curl -fsSL https://api.github.com/repos/neovim/neovim/releases/latest | sed -nE 's/.*"tag_name": *"v([^"]+)".*/\1/p' | head -n1)"
		if [[ -n "$latest" ]] && [[ "$current" != "$latest" ]]; then
			asset="nvim-linux-${arch}.tar.gz"
			tmp="$(mktemp -d)"
			log "Upgrading Neovim $current -> $latest ($asset)..."
			curl -fsSL "https://github.com/neovim/neovim/releases/download/v${latest}/${asset}" -o "$tmp/$asset"
			rm -rf "$HOME/.local/nvim"
			mkdir -p "$HOME/.local/nvim" "$LOCAL_BIN"
			tar -xzf "$tmp/$asset" -C "$HOME/.local/nvim" --strip-components=1
			ln -sf "$HOME/.local/nvim/bin/nvim" "$LOCAL_BIN/nvim"
			rm -rf "$tmp"
		else
			log "Neovim $current is up to date."
		fi
	fi
}

sync_only() {
	if [[ -n "$(git -C "$CONFIG_DIR" status --porcelain)" ]]; then
		log "Working tree has local modifications; skipping auto-sync so nothing is overwritten."
		exit 0
	fi

	log "Pulling upstream config (ff-only)..."
	git -C "$CONFIG_DIR" pull --ff-only

	if [[ -f "$CONFIG_DIR/scripts/sync_ai.sh" ]]; then
		log "Syncing shared AI rules and skills symlinks..."
		bash "$CONFIG_DIR/scripts/sync_ai.sh" || warn "Failed to sync AI symlinks."
	fi

	log "Restoring vim.pack plugins to nvim-pack-lock.json..."
	nvim --headless "+lua vim.pack.update(nil, { target = 'lockfile', force = true })" +PackClean +qa
	log "Sync complete."
}

maintainer_upgrade() {
	log "Pulling latest config..."
	git -C "$CONFIG_DIR" pull --rebase --autostash

	if [[ -f "$CONFIG_DIR/scripts/sync_ai.sh" ]]; then
		log "Syncing shared AI rules and skills symlinks..."
		bash "$CONFIG_DIR/scripts/sync_ai.sh" || warn "Failed to sync AI symlinks."
	fi

	if [[ "$SKIP_NVIM" -eq 0 ]]; then
		upgrade_nvim_if_needed
	fi

	log "Updating vim.pack plugins and Treesitter parsers..."
	nvim --headless "+lua vim.pack.update(nil, { force = true })" +PackClean +TSUpdate +qa

	log "Updating Mason tools..."
	nvim --headless +MasonUpdate +MasonEnsureInstalled +qa

	echo ""
	git -C "$CONFIG_DIR" status -sb
	if git -C "$CONFIG_DIR" diff --quiet nvim-pack-lock.json 2>/dev/null; then
		log "Lockfile unchanged."
	else
		git -C "$CONFIG_DIR" diff --stat nvim-pack-lock.json
		log "Test nvim, then commit and push nvim-pack-lock.json so other machines sync identically."
	fi
}

if [[ "$SYNC_ONLY" -eq 1 ]]; then
	sync_only
else
	maintainer_upgrade
fi

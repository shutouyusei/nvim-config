#!/usr/bin/env bash
set -euo pipefail

REPO_URL="${NVIM_CONFIG_REPO:-https://github.com/shutouyusei/NvimLazy.git}"
CONFIG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/nvim"
LOCAL_BIN="$HOME/.local/bin"

AUTO_SYNC=0
WITH_WEZTERM=0
SKIP_NVIM=0
SKIP_DEPS=0

usage() {
	cat <<'EOF'
Usage: install.sh [OPTIONS]

Cross-platform bootstrapper for Neovim (>= 0.13.0) and this configuration.

Options:
  --auto-sync      Enable daily safe config + lockfile auto-sync (launchd on macOS, systemd --user on Linux)
  --with-wezterm   Symlink .wezterm.lua into ~/.wezterm.lua
  --skip-nvim      Skip installing/upgrading the Neovim binary
  --skip-deps      Skip installing OS packages and CLI dependencies
  -h, --help       Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
	case "$1" in
		--auto-sync) AUTO_SYNC=1 ;;
		--with-wezterm) WITH_WEZTERM=1 ;;
		--skip-nvim) SKIP_NVIM=1 ;;
		--skip-deps) SKIP_DEPS=1 ;;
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

log() { printf '[nvim-install] %s\n' "$*"; }
warn() { printf '[nvim-install] WARN: %s\n' "$*" >&2; }
have() { command -v "$1" >/dev/null 2>&1; }

OS="$(uname -s)"
RAW_ARCH="$(uname -m)"
case "$RAW_ARCH" in
	arm64|aarch64) NVIM_ARCH="arm64" ;;
	x86_64|amd64) NVIM_ARCH="x86_64" ;;
	*)
		warn "Unsupported CPU architecture: $RAW_ARCH"
		exit 1
		;;
esac

mkdir -p "$LOCAL_BIN"
ORIG_PATH="$PATH"
export PATH="$LOCAL_BIN:$PATH"

version_ge() {
	# Returns 0 if $1 >= $2 (major.minor.patch)
	printf '%s\n%s\n' "$2" "$1" | sort -V -C
}

get_nvim_version() {
	if ! have nvim; then
		echo "0.0.0"
		return
	fi
	nvim --version | head -n1 | sed -E 's/^NVIM v([0-9]+\.[0-9]+\.[0-9]+).*/\1/'
}

install_macos_deps() {
	if ! have brew; then
		warn "Homebrew is required on macOS: https://brew.sh"
		exit 1
	fi
	local formulae=(git curl ripgrep fd lazygit node unzip)
	for pkg in "${formulae[@]}"; do
		brew list --formula "$pkg" >/dev/null 2>&1 || brew install "$pkg"
	done
	if ! have tree-sitter; then
		brew install tree-sitter-cli || brew install tree-sitter || true
	fi
	if ! ls "$HOME/Library/Fonts"/*Nerd* /Library/Fonts/*Nerd* >/dev/null 2>&1; then
		log "Installing JetBrainsMono Nerd Font..."
		brew install --cask font-jetbrains-mono-nerd-font || true
	fi
}

install_linux_lazygit() {
	if have lazygit; then
		return
	fi
	log "Installing lazygit from GitHub releases..."
	local lg_arch="$NVIM_ARCH"
	local version
	version="$(curl -fsSL https://api.github.com/repos/jesseduffield/lazygit/releases/latest | sed -nE 's/.*"tag_name": *"v([^"]+)".*/\1/p' | head -n1)"
	if [[ -z "$version" ]]; then
		warn "Could not resolve latest lazygit version; skipping."
		return
	fi
	local tmp
	tmp="$(mktemp -d)"
	curl -fsSL "https://github.com/jesseduffield/lazygit/releases/download/v${version}/lazygit_${version}_Linux_${lg_arch}.tar.gz" -o "$tmp/lazygit.tar.gz"
	tar -xzf "$tmp/lazygit.tar.gz" -C "$tmp" lazygit
	install -m 755 "$tmp/lazygit" "$LOCAL_BIN/lazygit"
	rm -rf "$tmp"
}

install_linux_nerd_font() {
	if have fc-list && fc-list :family | grep -qi "nerd"; then
		return
	fi
	log "Installing JetBrainsMono Nerd Font into ~/.local/share/fonts..."
	local font_dir="$HOME/.local/share/fonts/JetBrainsMonoNerd"
	local tmp
	tmp="$(mktemp -d)"
	mkdir -p "$font_dir"
	if curl -fsSL "https://github.com/ryanoasis/nerd-fonts/releases/latest/download/JetBrainsMono.tar.xz" -o "$tmp/font.tar.xz"; then
		tar -xf "$tmp/font.tar.xz" -C "$font_dir"
		have fc-cache && fc-cache -f "$HOME/.local/share/fonts" || true
	else
		warn "Failed to download Nerd Font; icons may not render."
	fi
	rm -rf "$tmp"
}

install_linux_deps() {
	local sudo_cmd=""
	if [[ "$(id -u)" -ne 0 ]] && have sudo; then
		sudo_cmd="sudo"
	fi

	if have apt-get; then
		$sudo_cmd apt-get update
		$sudo_cmd apt-get install -y git curl ripgrep fd-find unzip tar xz-utils build-essential python3 python3-venv nodejs npm fontconfig
		if ! have fd && have fdfind; then
			ln -sf "$(command -v fdfind)" "$LOCAL_BIN/fd"
		fi
	elif have dnf; then
		$sudo_cmd dnf install -y git curl ripgrep fd-find unzip tar xz gcc gcc-c++ make python3 nodejs npm fontconfig
	elif have pacman; then
		$sudo_cmd pacman -Sy --noconfirm --needed git curl ripgrep fd unzip tar xz base-devel python nodejs npm fontconfig lazygit tree-sitter-cli
	else
		warn "Unsupported Linux package manager. Ensure git, curl, rg, fd, node, npm, unzip, and gcc are installed."
	fi

	install_linux_lazygit
	if ! have tree-sitter && have npm; then
		log "Installing tree-sitter-cli via npm into ~/.local..."
		npm install -g --prefix "$HOME/.local" tree-sitter-cli || warn "tree-sitter-cli install failed; install manually if needed."
	fi
	install_linux_nerd_font
}

install_or_upgrade_nvim() {
	local current
	current="$(get_nvim_version)"
	if version_ge "$current" "0.13.0"; then
		log "Neovim $current is already >= 0.13.0."
		return
	fi

	if [[ "$OS" == "Darwin" ]]; then
		log "Installing/upgrading Neovim via Homebrew..."
		if have nvim && brew list --formula neovim >/dev/null 2>&1; then
			brew upgrade neovim
		else
			brew install neovim
		fi
	elif [[ "$OS" == "Linux" ]]; then
		local asset="nvim-linux-${NVIM_ARCH}.tar.gz"
		local url="https://github.com/neovim/neovim/releases/latest/download/${asset}"
		local tmp
		tmp="$(mktemp -d)"
		log "Downloading Neovim ($asset)..."
		curl -fsSL "$url" -o "$tmp/$asset"
		rm -rf "$HOME/.local/nvim"
		mkdir -p "$HOME/.local/nvim"
		tar -xzf "$tmp/$asset" -C "$HOME/.local/nvim" --strip-components=1
		ln -sf "$HOME/.local/nvim/bin/nvim" "$LOCAL_BIN/nvim"
		rm -rf "$tmp"
		log "Installed $(get_nvim_version) to $LOCAL_BIN/nvim"
	else
		warn "Unsupported OS: $OS"
		exit 1
	fi
}

setup_config_repo() {
	local script_dir=""
	if [[ -n "${BASH_SOURCE[0]:-}" ]] && [[ -f "${BASH_SOURCE[0]}" ]]; then
		script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
	fi

	if [[ "$script_dir" == "$CONFIG_DIR" ]] && [[ -d "$CONFIG_DIR/.git" ]]; then
		log "Using existing config repository at $CONFIG_DIR"
		return
	fi

	if [[ -e "$CONFIG_DIR" ]] && [[ ! -d "$CONFIG_DIR/.git" ]]; then
		local backup="${CONFIG_DIR}.bak.$(date +%Y%m%d%H%M%S)"
		log "Backing up existing $CONFIG_DIR -> $backup"
		mv "$CONFIG_DIR" "$backup"
	fi

	if [[ ! -d "$CONFIG_DIR/.git" ]]; then
		log "Cloning $REPO_URL -> $CONFIG_DIR"
		mkdir -p "$(dirname "$CONFIG_DIR")"
		git clone "$REPO_URL" "$CONFIG_DIR"
	fi
}

setup_wezterm() {
	local src="$CONFIG_DIR/.wezterm.lua"
	local dst="$HOME/.wezterm.lua"
	if [[ ! -f "$src" ]]; then
		warn "No .wezterm.lua found in $CONFIG_DIR"
		return
	fi
	if [[ -e "$dst" ]] && [[ ! -L "$dst" ]]; then
		mv "$dst" "${dst}.bak.$(date +%Y%m%d%H%M%S)"
	fi
	ln -sf "$src" "$dst"
	log "Linked $dst -> $src"
}

bootstrap_neovim() {
	log "Bootstrapping vim.pack plugins..."
	if [[ -f "$CONFIG_DIR/nvim-pack-lock.json" ]]; then
		nvim --headless "+lua vim.pack.update(nil, { target = 'lockfile', force = true })" +qa
	else
		nvim --headless +qa
	fi

	log "Installing Treesitter parsers..."
	local ts_queries_dir="${XDG_DATA_HOME:-$HOME/.local/share}/nvim/site/queries"
	if [[ -d "$ts_queries_dir" ]]; then
		find "$ts_queries_dir" -type l ! -exec test -e {} \; -delete || true
	fi
	nvim --headless +TSEnsureInstalled +qa || warn "Some Treesitter parsers could not be installed headlessly."

	log "Installing Mason LSPs, formatters, and debuggers..."
	nvim --headless +MasonEnsureInstalled +qa || warn "Some Mason tools could not be installed headlessly."
}

setup_auto_sync() {
	local update_script="$CONFIG_DIR/scripts/update.sh"
	chmod +x "$update_script"

	if [[ "$OS" == "Darwin" ]]; then
		local plist_dir="$HOME/Library/LaunchAgents"
		local plist="$plist_dir/com.shutouyusei.nvim-sync.plist"
		mkdir -p "$plist_dir" "$HOME/Library/Logs"
		cat >"$plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
	<key>Label</key>
	<string>com.shutouyusei.nvim-sync</string>
	<key>ProgramArguments</key>
	<array>
		<string>/bin/bash</string>
		<string>${update_script}</string>
		<string>--sync-only</string>
	</array>
	<key>StartInterval</key>
	<integer>86400</integer>
	<key>RunAtLoad</key>
	<true/>
	<key>StandardOutPath</key>
	<string>${HOME}/Library/Logs/nvim-sync.log</string>
	<key>StandardErrorPath</key>
	<string>${HOME}/Library/Logs/nvim-sync.log</string>
</dict>
</plist>
EOF
		launchctl bootout "gui/$(id -u)" "$plist" >/dev/null 2>&1 || true
		launchctl bootstrap "gui/$(id -u)" "$plist" >/dev/null 2>&1 || launchctl load -w "$plist"
		log "Enabled daily macOS launchd auto-sync: $plist"
	elif [[ "$OS" == "Linux" ]]; then
		local unit_dir="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
		mkdir -p "$unit_dir"
		cat >"$unit_dir/nvim-sync.service" <<EOF
[Unit]
Description=Safe Neovim config and vim.pack lockfile sync

[Service]
Type=oneshot
ExecStart=/usr/bin/env bash ${update_script} --sync-only
EOF
		cat >"$unit_dir/nvim-sync.timer" <<EOF
[Unit]
Description=Daily Neovim config sync

[Timer]
OnCalendar=daily
Persistent=true

[Install]
WantedBy=timers.target
EOF
		if have systemctl && systemctl --user daemon-reload >/dev/null 2>&1; then
			systemctl --user enable --now nvim-sync.timer
			log "Enabled daily systemd user timer: nvim-sync.timer"
		else
			warn "systemd --user is unavailable; add a cron job instead: 0 9 * * * $update_script --sync-only"
		fi
	fi
}

main() {
	if [[ "$SKIP_DEPS" -eq 0 ]]; then
		if [[ "$OS" == "Darwin" ]]; then
			install_macos_deps
		elif [[ "$OS" == "Linux" ]]; then
			install_linux_deps
		fi
	fi

	if [[ "$SKIP_NVIM" -eq 0 ]]; then
		install_or_upgrade_nvim
	fi

	setup_config_repo

	if [[ "$WITH_WEZTERM" -eq 1 ]]; then
		setup_wezterm
	fi

	bootstrap_neovim

	if [[ "$AUTO_SYNC" -eq 1 ]]; then
		setup_auto_sync
	fi

	if [[ ":$ORIG_PATH:" != *":$LOCAL_BIN:"* ]]; then
		local rc_file="$HOME/.bashrc"
		if [[ "${SHELL:-}" == *zsh ]]; then
			rc_file="$HOME/.zshrc"
		fi
		log "Add $LOCAL_BIN to PATH before launching nvim:"
		printf '  echo '\''export PATH="$HOME/.local/bin:$PATH"'\'' >> "%s" && source "%s"\n' "$rc_file" "$rc_file"
	fi
	log "Done! Launch 'nvim' and run :ConfigDoctor."
}

main

#!/usr/bin/env bash
# Fast checks that change nothing: syntax, shell lint, and a status line smoke test.
set -uo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 1
export PYTHONDONTWRITEBYTECODE=1
FAILED=()

check() {
	local name="$1"
	shift
	if "$@"; then
		echo "ok    $name"
	else
		echo "FAIL  $name"
		FAILED+=("$name")
	fi
}

find_tool() {
	command -v "$1" && return
	local dir
	for dir in "${XDG_DATA_HOME:-$HOME/.local/share}"/nvim*/mason/bin; do
		[[ -x "$dir/$1" ]] && echo "$dir/$1" && return
	done
	return 1
}

shell_syntax() {
	local f rc=0
	for f in scripts/*.sh ai/statusline/*.sh; do bash -n "$f" || rc=1; done
	return "$rc"
}

python_syntax() {
	python3 - <<'PY'
import ast, pathlib
for root in ("scripts", "ai"):
    for path in pathlib.Path(root).rglob("*.py"):
        ast.parse(path.read_text(encoding="utf-8"), str(path))
PY
}

lua_syntax() {
	git ls-files -z '*.lua' | xargs -0 nvim --clean -l <(echo 'for _, f in ipairs(arg) do assert(loadfile(f)) end')
}

statusline_smoke() {
	local out
	out="$(echo '{"model":{"display_name":"Smoke"},"context_window":{"used_percentage":12},"rate_limits":{"five_hour":{"used_percentage":23,"resets_at":1798000000}}}' | COLUMNS=120 bash ai/statusline/statusline.sh)" || return 1
	[[ "$out" == *Smoke* && "$out" == *23%* ]]
}

check "shell syntax" shell_syntax
check "python syntax" python_syntax
check "status line" statusline_smoke
if command -v nvim >/dev/null; then check "lua syntax" lua_syntax; else echo "skip  lua syntax (nvim not found)"; fi
if sc="$(find_tool shellcheck)"; then check "shellcheck" "$sc" -S error scripts/*.sh ai/statusline/*.sh; else echo "skip  shellcheck (not found)"; fi

if [[ ${#FAILED[@]} -gt 0 ]]; then
	printf 'Failed: %s\n' "${FAILED[*]}"
	exit 1
fi

# Sourced by the other scripts: where the tools are
FW=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
TOOLS=${TEALIGHT_TOOLS:-$HOME/.local/share/tealight-tools}
if [ ! -d "$TOOLS/zephyr" ]; then
	echo "No tools in $TOOLS. Run firmware/setup.sh first." >&2
	exit 1
fi
. "$TOOLS/venv/bin/activate"
export ZEPHYR_BASE=$TOOLS/zephyr

# build <board> <folder>: quiet unless something goes wrong
build() {
	mkdir -p "$FW/build"
	if ! (cd "$TOOLS" && west build -p auto -b "$1" -d "$FW/build/$2" "$FW") \
		> "$FW/build/$2.log" 2>&1; then
		grep -E "error|undefined reference|overflowed" "$FW/build/$2.log" | head -20 >&2
		echo "Build failed, see firmware/build/$2.log" >&2
		return 1
	fi
}

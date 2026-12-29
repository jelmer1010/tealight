#!/bin/bash
# Installs the tools for the firmware, about 1.5 GB, without root.
# Needs git, curl and Python 3.12 or newer.
set -e
TOOLS=${TEALIGHT_TOOLS:-$HOME/.local/share/tealight-tools}
mkdir -p "$TOOLS"
cd "$TOOLS"
if [ ! -x venv/bin/pip ]; then
	# Debian leaves pip out of new environments, then fetch it
	python3 -m venv --clear venv 2> /dev/null || {
		python3 -m venv --clear --without-pip venv
		curl -sSf https://bootstrap.pypa.io/get-pip.py | venv/bin/python -
	}
fi
. venv/bin/activate
pip install west cmake ninja ziglang bumble unicorn pyelftools
[ -d zephyr ] || git clone --depth 1 -b v4.5.1 https://github.com/zephyrproject-rtos/zephyr
[ -d .west ] || west init -l zephyr
west update --narrow -o=--depth=1 hal_silabs cmsis cmsis_6 mbedtls tf-psa-crypto
pip install -r zephyr/scripts/requirements-base.txt
west sdk install -t arm-zephyr-eabi
west blobs fetch hal_silabs # the radio library of Silicon Labs
# the program that writes the firmware to the board
if [ ! -x probe-rs ]; then
	name=probe-rs-tools-x86_64-unknown-linux-gnu
	curl -sSfL -o probe-rs.tar.xz \
		https://github.com/probe-rs/probe-rs/releases/download/v0.32.0/$name.tar.xz
	echo "c2ccc46049e52a5d403ef212078cd637ecda55b662708327960558f83e851ff5  probe-rs.tar.xz" |
		sha256sum -c
	tar xf probe-rs.tar.xz --strip-components=1 $name/probe-rs
	rm probe-rs.tar.xz
fi

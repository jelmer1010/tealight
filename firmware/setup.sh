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

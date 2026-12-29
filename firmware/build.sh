#!/bin/bash
# Builds the candle firmware: build/candle/zephyr/zephyr.hex
. "$(dirname "$0")/tools.sh"
build tealight_candle candle || exit 1
grep -E "Region Size|FLASH:|RAM:" "$FW/build/candle.log"
ls "$FW/build/candle/zephyr/zephyr.hex"

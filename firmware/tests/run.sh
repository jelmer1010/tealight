#!/bin/bash
# All firmware tests, on a PC without hardware. Takes about a minute and a half after the builds.
#   logic      flame, PWM, supply and battery sums
#   pins       the finished firmware sets the pins the way the board is wired
#   memory     the real radio library starts within the memory reserved for it
#   emulator   the whole program with a simulated phone
. "$(dirname "$0")/../tools.sh"
T=$FW/tests
B=$FW/build
QEMU=$(find "$HOME"/zephyr-sdk-*/ "$TOOLS" -maxdepth 7 -name qemu-system-arm 2>/dev/null | head -1)

build tealight_candle candle & a=$!
build mps2/an521/cpu0 emulator & b=$!
wait $a || exit 1
wait $b || exit 1

python -m ziglang cc -Wall -Wextra -fsanitize=undefined -O1 -o "$B/logic" \
	"$T/test_logic.c" "$FW"/src/{flame,pwm,battery}.c -lm || exit 1
"$B/logic" > "$B/t1" 2>&1 & a=$!
python "$T/check_pins.py" "$B/candle/zephyr/zephyr.elf" > "$B/t2" 2>&1 & b=$!
python "$T/check_radio_memory.py" "$B/candle/zephyr/zephyr.elf" > "$B/t3" 2>&1 & c=$!
python "$T/emulator/run.py" "$B/emulator/zephyr/zephyr.elf" "$QEMU" > "$B/t4" 2>&1 & d=$!
bad=0
for job in $a $b $c $d; do
	wait $job || bad=1
done
cat "$B"/t[1234]
[ $bad = 0 ] && echo "ALL TESTS PASSED" || echo "TESTS FAILED"
exit $bad

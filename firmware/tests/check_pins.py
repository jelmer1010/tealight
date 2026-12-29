#!/usr/bin/env python3
"""Runs the pin and converter setup from the finished firmware in a processor emulator and
compares the registers with the nets in tealight/hardware/generator/design.py.

usage: check_pins.py zephyr.elf
"""
import re, struct, sys
from pathlib import Path
from elftools.elf.elffile import ELFFile
from unicorn import (UC_ARCH_ARM, UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MODE_MCLASS,
                     UC_MODE_THUMB, Uc)
from unicorn.arm_const import *

elf = ELFFile(open(sys.argv[1], 'rb'))
symbols = {s.name: s['st_value'] for s in elf.get_section_by_name('.symtab').iter_symbols()}
functions = {s.name: s['st_value'] & ~1 for s in elf.get_section_by_name('.symtab').iter_symbols()
             if s['st_info']['type'] == 'STT_FUNC'}
STACK, END = 0x20180000, 0xF0000
cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
cpu.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_M33)
for start, size in ((0, 0x100000), (0x0FE00000, 0x100000), (0x20000000, 0x200000),
                    (0x40000000, 0x20000000), (0xE0000000, 0x100000)):
    cpu.mem_map(start, size)
for part in elf.iter_segments():
    if part['p_type'] == 'PT_LOAD' and part['p_filesz']:
        cpu.mem_write(part['p_vaddr'], part.data())
cpu.mem_write(0xE000ED88, struct.pack('<I', 0xF << 20))

# Every register has set, clear and toggle twins at +0x1000, +0x2000 and +0x3000, and the
# secure addresses start with 4 instead of 5. Keep one copy of each register.
registers = {}


def base(address):
    return (address & 0x0FFFFFFF & ~0x3000), (address >> 12) & 3


def write(cpu, access, address, size, value, _):
    a, how = base(address)
    old = registers.get(a, 0)
    value &= 0xFFFFFFFF
    registers[a] = (value, old | value, old & ~value, old ^ value)[how]


def read(cpu, access, address, size, value, _):
    cpu.mem_write(address, struct.pack('<I', registers.get(base(address)[0], 0))[:size])


cpu.hook_add(UC_HOOK_MEM_WRITE, write, begin=0x40000000, end=0x5FFFFFFF)
cpu.hook_add(UC_HOOK_MEM_READ, read, begin=0x40000000, end=0x5FFFFFFF)

reg = cpu.reg_read


def leave(value=0):
    cpu.reg_write(UC_ARM_REG_R0, value)
    cpu.reg_write(UC_ARM_REG_PC, reg(UC_ARM_REG_LR) | 1)


def fake(cpu, address, size, what):
    leave(1 if 'is_ready' in what else 0)


FAKED = ('k_sem', 'z_impl_k_', 'k_mutex', 'z_impl_device_is_ready', 'pm_policy', 'sl_power_manager',
         'sli_power_manager', 'sl_sleeptimer', 'sli_sleeptimer', 'k_timer', 'k_busy')
for n, a in functions.items():
    if n.startswith(FAKED) and n != 'sl_power_manager_init':
        cpu.hook_add(UC_HOOK_CODE, fake, n, a, a + 1)


def call(function, *arguments):
    for r, v in zip((UC_ARM_REG_R0, UC_ARM_REG_R1), arguments):
        cpu.reg_write(r, v)
    cpu.reg_write(UC_ARM_REG_SP, STACK)
    cpu.reg_write(UC_ARM_REG_LR, END | 1)
    cpu.emu_start(functions[function] | 1, END, count=2_000_000)
    if reg(UC_ARM_REG_PC) & ~1 != END:
        near = max((a, n) for n, a in functions.items() if a <= reg(UC_ARM_REG_PC))
        sys.exit(f'pins: FAILED, {function} hangs in {near[1]}')
    return struct.unpack('<i', struct.pack('<I', reg(UC_ARM_REG_R0)))[0]


# --- Which nets are on which pins, according to the board ---
design = Path(__file__).resolve().parents[2] / 'tealight/hardware/generator/design.py'
nets = dict((net, int(pin)) for pin, net in re.findall(
    r"'(\d+)':'(\w+)'", re.search(r"^N\.update\((.*)\)", design.read_text(), re.M)[1]))
# Table 6.1 of the EFR32BG22C112 data sheet, revision 1.2
PORT_PIN = {1: ('C', 0), 2: ('C', 1), 4: ('C', 3), 32: ('D', 0), 21: ('A', 4), 22: ('A', 5)}
board = {net: PORT_PIN[nets[net]] for net in ('VSEL1', 'VSEL2', 'VBAT_S', 'ISENSE', 'DOCK', 'PWM')}

get = lambda a: registers.get(a, 0)


def mode(net):
    port, pin = board[net]
    word = GPIO + 'ABCD'.index(port) * 48 + (4 if pin < 8 else 12)
    return get(word) >> (pin % 8 * 4) & 15


def output(net):
    port, pin = board[net]
    return get(GPIO + 'ABCD'.index(port) * 48 + 16) >> pin & 1


failed = 0


def check(ok, text):
    global failed
    failed += not ok
    print(f"  {'ok  ' if ok else 'FAIL'} pins: {text}")


# --- Run the setup ---
GPIO = base(0x5003C000)[0]
LETIMER, IADC = base(0x5A000000)[0], base(0x5A004000)[0]
devices = {}
for n, a in symbols.items():
    if n.startswith('__device_dts_ord_'):
        text = bytes(cpu.mem_read(struct.unpack('<I', cpu.mem_read(a, 4))[0], 24))
        devices[text.split(b'\0')[0].decode()] = a
call('silabs_letimer_pwm_init', devices['pwm'])
call('iadc_init', devices['adc@5a004000'])
err = call('board_init', symbols['main'])
check(err == 0, f'board_init gives {err}')

PUSHPULL = 4
where = lambda net: 'P{}{:02d}'.format(*board[net])
for n in ('VSEL1', 'VSEL2', 'PWM'):
    check(mode(n) == PUSHPULL and output(n) == 0, f'{n} on {where(n)} is an output, low at the start')
check(mode('DOCK') in (1, 2), f"DOCK on {where('DOCK')} is an input")
for n in ('VBAT_S', 'ISENSE'):
    check(mode(n) == 0, f'{n} on {where(n)} is left to the converter')

connected = lambda: get(GPIO + 1200) & 1
check(not connected() and output('PWM') == 0, 'out: the timer is off the LED pin, and the pin is low')
call('board_led_peak_ua')
check(not connected() and output('PWM') == 0, 'and after a measurement too')
call('board_pwm_set', 60)
check(connected() and get(LETIMER + 28) == 60, 'lit: the timer drives the pin, on-time 60')
call('board_pwm_set', 0)
check(not connected() and get(LETIMER + 28) == 0, 'out again')
route = get(GPIO + 1200 + 4)
check((route & 3, route >> 16) == ('ABCD'.index(board['PWM'][0]), board['PWM'][1]),
      f"the LED timer is routed to {where('PWM')}")
check(get(LETIMER + 36) == 127 and get(LETIMER + 28) == 0 and get(LETIMER + 8) & 0x4C == 0x0C,
      'LED timer: 128 counts, starts dark, normal polarity')

# A programmer must be able to connect while the candle sleeps, also without the RST wire.
call('sl_power_manager_init')
check(get(base(0x50004000)[0] + 0x74) & 1, 'the programming connection stays on in sleep')

port, pin = board['DOCK']
slots = [i for i in range(4 * (pin // 4), 4 * (pin // 4) + 4)
         if get(GPIO + 1060) >> i & 1
         and get(GPIO + (1024 if i < 8 else 1028)) >> (i % 8 * 4) & 3 == 'ABCD'.index(port)
         and get(GPIO + (1032 if i < 8 else 1036)) >> (i % 8 * 4) & 3 == pin % 4]
check(any(get(GPIO + 1040) >> i & 1 and get(GPIO + 1044) >> i & 1 for i in slots),
      f"DOCK wakes the chip on both edges, line {slots}")

for step in range(4):
    call('board_supply', step)
    check((output('VSEL2'), output('VSEL1')) == (step >> 1, step & 1), f'supply step {step}: '
          f"VSEL2 VSEL1 = {output('VSEL2')}{output('VSEL1')}, {2600 + 100 * step} mV")

call('board_pwm_set', 60)
# Let each measurement run up to the wait for its result, then look at the setup.
for function, net, channel, gain in (('board_battery_mv', 'VBAT_S', 1, 1),
                                     ('board_led_peak_ua', 'ISENSE', 0, 2)):
    call(function)
    scan = get(IADC + 160 + 4 * channel)
    port, pin = board[net]
    # the port is 8 + number for ports A to D, see _IADC_SCAN_PORTPOS_PORTA
    check((scan >> 12 & 15, scan >> 8 & 15) == (8 + 'ABCD'.index(port), pin),
          f'{function} measures {where(net)}, the {net} net')
    bus = get(GPIO + 808) >> (16 if pin & 1 else 0) & 15
    check(bus == 1, f"  and the converter is connected to the {'odd' if pin & 1 else 'even'} pins of C and D")
    setup = get(IADC + 72 + 16 * (scan >> 16 & 1))
    check(setup >> 12 & 7 == gain, f'  with gain {[0, 0.5, 1][gain]}')
check(get(GPIO + 1200) & 1 and output('PWM') == 0, 'after measuring, the timer has the LED back')

print(f'pins: {failed} checks FAILED' if failed else 'pins: all checks passed')
sys.exit(failed != 0)

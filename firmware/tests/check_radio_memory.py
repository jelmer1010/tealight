#!/usr/bin/env python3
"""Runs the start-up of the Silicon Labs Bluetooth library from the finished firmware in a
processor emulator. The library takes its memory while it runs, so a shortage does not show
in the build. The radio hardware itself is faked: its functions simply report success.

usage: check_radio_memory.py zephyr.elf
"""
import bisect, os, struct, sys
from elftools.elf.elffile import ELFFile
from unicorn import (UC_ARCH_ARM, UC_HOOK_BLOCK, UC_HOOK_CODE, UC_MODE_MCLASS, UC_MODE_THUMB,
                     Uc, UcError)
from unicorn.arm_const import *

elf = ELFFile(open(sys.argv[1], 'rb'))
functions = {s.name: s['st_value'] & ~1 for s in elf.get_section_by_name('.symtab').iter_symbols()
             if s['st_info']['type'] == 'STT_FUNC'}
arena = int.from_bytes(next(s for s in elf.get_section_by_name('.symtab').iter_symbols()
                            if s.name == 'CONFIG_COMMON_LIBC_MALLOC_ARENA_SIZE')
                       ['st_value'].to_bytes(4, 'little'), 'little')
order = sorted((a, n) for n, a in functions.items())


def name(address):
    return order[max(0, bisect.bisect_right(order, (address & ~1, '~')) - 1)][1]


STACK, HEAP, END = 0x20180000, 0x20100000, 0xF0000
cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
cpu.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_M33)
for start, size in ((0, 0x100000), (0x0FE00000, 0x100000), (0x20000000, 0x200000),
                    (0x40000000, 0x20000000), (0xA0000000, 0x20000000), (0xE0000000, 0x100000)):
    cpu.mem_map(start, size)
for part in elf.iter_segments():
    if part['p_type'] == 'PT_LOAD' and part['p_filesz']:
        cpu.mem_write(part['p_vaddr'], part.data())
cpu.mem_write(0xE000ED88, struct.pack('<I', 0xF << 20))  # floating point on

reg = cpu.reg_read
heap, taken, lowest = HEAP, [], STACK


def leave(value=0):
    cpu.reg_write(UC_ARM_REG_R0, value)
    cpu.reg_write(UC_ARM_REG_PC, reg(UC_ARM_REG_LR) | 1)


def fake(cpu, address, size, what):
    global heap
    r0, r1, r2, r3 = map(reg, (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3))
    if what in ('malloc', 'calloc'):
        n = r0 * r1 if what == 'calloc' else r0
        taken.append(n)
        leave(heap)
        heap += (n + 15) & ~15
    elif what == 'mbedtls_psa_external_get_random':
        cpu.mem_write(r1, os.urandom(r2))
        cpu.mem_write(r3, struct.pack('<I', r2))
        leave()
    elif what == 'sl_rail_init':
        cpu.mem_write(r0, struct.pack('<I', 0x20110000))
        leave()
    elif 'accuracy' in what:
        leave(500)
    elif 'upports' in what:
        leave(1)
    else:
        leave()


FAKED = ('k_sem', 'z_impl_k_', 'k_mutex', 'sl_sleeptimer', 'sl_power_manager', 'sl_hfxo_manager',
         'sl_clock_manager', 'sl_rail_', 'RAIL_', 'malloc', 'calloc',
         'mbedtls_psa_external_get_random')
for n, a in functions.items():
    if n.startswith(FAKED) and 'util_pa' not in n:  # the amplifier setup is real
        cpu.hook_add(UC_HOOK_CODE, fake, n, a, a + 1)


def watch(cpu, address, size, _):
    global lowest
    lowest = min(lowest, reg(UC_ARM_REG_SP))


cpu.hook_add(UC_HOOK_BLOCK, watch)


def call(function, *arguments):
    for r, v in zip((UC_ARM_REG_R0, UC_ARM_REG_R1), arguments):
        cpu.reg_write(r, v)
    cpu.reg_write(UC_ARM_REG_SP, STACK)
    cpu.reg_write(UC_ARM_REG_LR, END | 1)
    try:
        cpu.emu_start(functions[function] | 1, END, count=5_000_000)
    except UcError as e:
        sys.exit(f'memory: FAILED, {function} stopped in {name(reg(UC_ARM_REG_PC))}: {e}')
    if reg(UC_ARM_REG_PC) & ~1 != END:
        sys.exit(f'memory: FAILED, {function} hangs in {name(reg(UC_ARM_REG_PC))}')
    return reg(UC_ARM_REG_R0)


call('sl_rail_util_pa_init')
status = call('sl_btctrl_init')
power = struct.unpack('<h', struct.pack('<H', call('BTLE_LL_SetMaxPower', 0) & 0xFFFF))[0] / 10
total = sum(n + 8 for n in taken) + 200  # administration of the memory pool, generous
print(f'  radio library: status {status}, takes {taken} bytes, {total} of {arena} reserved')
print(f'  its start-up uses {STACK - lowest} bytes of stack, transmit power {power:.0f} dBm')
ok = status == 0 and taken and total <= arena and power == 0
print('memory: all checks passed' if ok else 'memory: FAILED')
sys.exit(not ok)

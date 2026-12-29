#!/usr/bin/env python3
"""Runs the candle program in QEMU with a simulated Bluetooth controller, and acts as the
phone. Every scenario gets its own emulator; they run side by side.

usage: run.py zephyr.elf qemu-system-arm [scenario ...]
"""
import asyncio, logging, re, struct, sys, time
from bumble.controller import Controller
from bumble.core import UUID, AdvertisingData, ProtocolError
from bumble.device import Device, Peer
from bumble.host import Host
from bumble.link import LocalLink
from bumble.transport import open_transport
from bumble.transport.common import AsyncPipeSink

logging.disable(logging.CRITICAL)  # the simulated controller complains about harmless things
ELF, QEMU = sys.argv[1:3]
BASE = '7ea11e%02x-5c3b-4f6a-9d0e-3b1c5a9f2d4e'
SERVICE, FLAME, COMMAND, STATUS = (UUID(BASE % i) for i in range(4))
CHECK = 5.5  # CONFIG_CANDLE_CHECK_SECONDS in the emulator, which runs at 0.8 x real time
SAVE = 6.5  # CONFIG_CANDLE_SAVE_SECONDS, likewise
IDLE = 27.5  # CONFIG_CANDLE_IDLE_SECONDS, likewise
DOCKED, LOW, LED_FAULT, STORED, ON = 1, 2, 4, 8, 16


class Candle:
    def __init__(self, name, port):
        self.name, self.port, self.log, self.stacks = name, port, [], {}
        self.failed = 0

    def check(self, ok, text):
        if not ok:
            self.failed += 1
        print(f"  {'ok  ' if ok else 'FAIL'} {self.name}: {text}", flush=True)

    async def start(self):
        self.link = LocalLink()
        self.hci = await open_transport(f'tcp-server:127.0.0.1:{self.port}')
        self.controller = Controller('candle', host_source=self.hci.source,
                                     host_sink=self.hci.sink, link=self.link)
        # The simulated controller ignores a reset. A real one stops its radio.
        reset = self.controller.on_hci_reset_command

        def on_reset(command):
            self.controller.le_legacy_advertiser.stop()
            return reset(command)
        self.controller.on_hci_reset_command = on_reset

        # It takes the interval for milliseconds, but the unit is 0.625 ms.
        def fire():
            radio.send_advertising_data()
            radio.timer_handle = asyncio.get_running_loop().call_later(
                radio.advertising_interval_min * 0.625e-3, radio._on_timer_fired)
        radio = self.controller.le_legacy_advertiser
        radio._on_timer_fired = fire
        self.qemu = await asyncio.create_subprocess_exec(
            'setpriv', '--pdeathsig', 'KILL',  # don't stay behind when this test is stopped
            QEMU, '-cpu', 'cortex-m33', '-machine', 'mps2-an521', '-m', '16', '-display', 'none',
            '-monitor', 'none', '-serial', 'stdio', '-serial', f'tcp:127.0.0.1:{self.port}',
            '-kernel', ELF, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT)
        self.reader = asyncio.create_task(self.read())
        handle = self.controller.on_hci_command_packet

        def on_command(packet):
            self.last_command = time.monotonic()
            return handle(packet)
        self.controller.on_hci_command_packet = on_command
        controller = Controller('phone', link=self.link)
        self.phone = Device(name='phone', host=Host(controller, AsyncPipeSink(controller)))
        self.phone.host.controller = controller
        await self.phone.power_on()
        self.seen = None
        self.phone.on('advertisement', self.advertised)

    def advertised(self, adv):
        self.seen = adv
        self.count += 1

    async def read(self):
        while raw := await self.qemu.stdout.readline():
            text = raw.decode(errors='replace').strip()
            self.log.append(text)
            if m := re.search(r'(\S.*?)\s*: STACK: unused\s+(\d+) usage\s+(\d+) /\s+(\d+)', text):
                self.stacks[m[1]] = (int(m[3]), int(m[4]))

    def set(self, line):
        self.qemu.stdin.write((line + '\n').encode())

    async def report(self):
        n = len(self.log)
        self.set('?')
        for _ in range(100):
            await asyncio.sleep(0.02)
            for l in self.log[n:]:
                if 'REPORT' in l:
                    return {k: int(v) for k, v in re.findall(r'(\w+)=(\d+)', l)}
        raise RuntimeError('no report: ' + '\n'.join(self.log[-15:]))

    async def scan(self, seconds):
        self.seen, self.count = None, 0
        await self.phone.start_scanning(active=True)
        await asyncio.sleep(seconds)
        await self.phone.stop_scanning()
        return self.count

    async def heard(self, seconds=2.5):
        """The state from the broadcast, as Home Assistant reads it."""
        await self.scan(seconds)
        for uuid, data in self.seen.data.get_all(AdvertisingData.SERVICE_DATA_128_BIT_UUID):
            if uuid == SERVICE:
                return dict(zip(('version', 'flags', 'brightness', 'flicker', 'percent', 'battery',
                                 'led', 'reset'), struct.unpack('<BBBBBHHB', data)))
        raise RuntimeError(f'no state in {self.seen.data}')

    async def connect(self):
        await self.scan(2.5)
        if not self.seen:
            raise RuntimeError('not found: ' + '\n'.join(self.log[-15:]))
        self.connection = await asyncio.wait_for(self.phone.connect(self.seen.address), 10)
        self.gone = asyncio.Event()
        self.connection.on('disconnection', lambda *_: self.gone.set())
        peer = Peer(self.connection)
        await peer.discover_services()
        await peer.discover_characteristics()
        get = lambda u: peer.get_characteristics_by_uuid(u)[0]
        self.flame, self.command, self.status = get(FLAME), get(COMMAND), get(STATUS)
        self.battery = get(UUID.from_16_bits(0x2A19))

    async def state(self):
        v = await self.status.read_value()
        return dict(zip(('version', 'flags', 'battery', 'led', 'supply', 'reset', 'adc', 'up'),
                        struct.unpack('<BBHHHBBI', v)))

    async def write(self, *data):
        await self.flame.write_value(bytes(data), with_response=True)

    async def stop(self):
        self.qemu.kill()
        await self.qemu.wait()
        self.reader.cancel()


async def rejected(call):
    try:
        await call
    except ProtocolError:
        return True
    return False


async def basics(c):
    c.set('b3900')
    await c.scan(4.5)
    n = c.count / 2  # every broadcast comes with the name as a second message
    c.check(4 <= n <= 6, f'heard after the start: {n:.0f} times in 4.5 s')
    r = await c.report()
    c.check(r['mean'] > 0, f"burns without a connection, on-time {r['mean']}/128")
    await c.connect()
    notes = []
    await c.flame.subscribe(lambda v: notes.append(bytes(v)))
    c.check(await c.flame.read_value() == bytes([1, 230, 128]), 'default settings')
    s = await c.state()
    await c.report()  # starts a new average, without the fade-in
    await asyncio.sleep(10)
    ma = (await c.report())['mean'] / 128 * s['led'] / 1000
    # the flicker is random: samples of 10 s were 3.18 to 3.47
    c.check(3.1 < ma < 3.55, f'average LED current {ma:.2f} mA, the runtime estimate has 3.46')
    c.check(s['battery'] == 3900 and s['flags'] == 0 and s['reset'] == 1, f'status {s}')
    c.check((await c.battery.read_value())[0] == 66, 'battery level 66 % at 3.90 V')

    await c.write(1, 120, 0)
    c.check(await c.flame.read_value() == bytes([1, 120, 0]), 'new setting reads back')
    await asyncio.sleep(2)
    c.check(notes and notes[-1] == bytes([1, 120, 0]), 'new setting is notified')
    a = await c.report()
    await asyncio.sleep(1)
    b = await c.report()
    c.check(a['pwm'] == b['pwm'] and b['writes'] == 0, f"steady flame needs no work, on-time {b['pwm']}")
    await c.write(0)
    await asyncio.sleep(2)
    c.check((await c.report())['pwm'] == 0, 'off')
    c.check(await c.flame.read_value() == bytes([0, 120, 0]), 'off keeps the brightness')
    await c.write(1, 0, 200)
    c.check(await c.flame.read_value() == bytes([1, 120, 200]), 'brightness 0 keeps the brightness')
    c.check(await rejected(c.write(1, 2, 3, 4)), 'too long a setting is refused')
    c.check(await rejected(c.command.write_value(b'\x09', with_response=True)), 'unknown command is refused')

    for i in range(60):  # someone moves a slider
        await c.write(1, 20 + 3 * i, 128)
    c.check(await c.flame.read_value() == bytes([1, 197, 128]), 'last of 60 fast changes counts')
    a = await c.report()
    await asyncio.sleep(5)
    r = await c.report()
    rate = r['writes'] * 1000 / (r['ms'] - a['ms'])  # emulated time runs at 0.8 x real time
    c.check(62 < rate < 66, f"{rate:.1f} flame steps per second, written at count {r['from']}..{r['to']}")
    c.check(r['unsafe'] == 0, 'no write that would make the flame blink')

    await c.connection.disconnect()
    await asyncio.sleep(1)
    c.check((await c.report())['pwm'] > 0, 'keeps burning after the connection breaks')
    await c.scan(2.5)
    c.check(c.count > 0, 'can be found again')


async def dock(c):
    await c.connect()
    await c.write(0)
    await asyncio.sleep(1.5)
    c.set('d1')
    await asyncio.sleep(2)
    c.check((await c.state())['flags'] == DOCKED, 'status says docked')
    await c.write(1, 200, 128)
    await asyncio.sleep(1)
    c.check((await c.report())['pwm'] == 0, 'stays dark on the dock')
    await c.write(0)
    for _ in range(9):  # contacts bounce
        c.set('d0'); await asyncio.sleep(0.01); c.set('d1'); await asyncio.sleep(0.01)
    c.set('d0')
    await asyncio.sleep(2)
    c.check((await c.report())['pwm'] > 0, 'burns when lifted off')
    c.check((await c.flame.read_value())[0] == 1, 'and says so')
    await c.command.write_value(b'\x01', with_response=True)
    await asyncio.sleep(0.15)
    c.check((await c.report())['pwm'] == 0, 'flash command starts dark')
    await asyncio.sleep(4)
    c.check((await c.report())['pwm'] > 0, 'burns again after flashing')


async def broadcast(c):
    """Home Assistant reads the state without a connection."""
    s = await c.heard()
    c.check(s | {'led': 0} == {'version': 1, 'flags': ON, 'brightness': 230, 'flicker': 128,
                               'percent': 66, 'battery': 3900, 'led': 0, 'reset': 1}, f'state after the start {s}')
    await c.connect()
    led = (await c.state())['led']
    c.check(led > 1000 and abs(s['led'] - led) <= 50, f'LED current too: {led} uA')
    await c.write(0, 77, 5)
    await c.connection.disconnect()
    s = await c.heard()
    c.check((s['flags'], s['brightness'], s['flicker']) == (0, 77, 5), f'new setting {s}')
    c.set('d1')
    c.check((await c.heard())['flags'] == DOCKED, 'docked')
    c.set('d0')
    c.check((await c.heard())['flags'] == ON, 'lifted off, burning again')
    c.set('b3903')  # noise must not change the message
    await asyncio.sleep(CHECK)
    c.check((await c.heard())['battery'] == 3900, 'battery in steps of 10 mV')
    c.set('b3340')
    await asyncio.sleep(CHECK)
    s = await c.heard()
    c.check(s['flags'] == ON | LOW and s['battery'] == 3340 and s['percent'] < 20, f'battery low {s}')


async def idle(c):
    """A forgotten phone must not block Home Assistant."""
    await c.connect()
    await asyncio.sleep(0.6 * IDLE)
    await c.state()
    await asyncio.sleep(0.6 * IDLE)
    c.check(not c.gone.is_set(), 'a connection in use stays')
    await asyncio.wait_for(c.gone.wait(), 0.7 * IDLE)
    c.check((await c.heard())['flags'] == ON, 'a silent one is ended, and the broadcast is back')


async def store(c):
    await c.connect()
    await c.command.write_value(b'\x02', with_response=True)
    await c.connection.disconnect()
    s = await c.heard(1.7)
    c.check(s['flags'] & STORED, f'store: says so before it goes silent {s}')
    await asyncio.sleep(1.5)
    c.check((await c.report())['pwm'] == 0, 'store: dark')
    c.check(await c.scan(4) == 0, 'store: radio silent')
    await asyncio.sleep(CHECK)
    r = await c.report()
    c.check(r['fed'] > 0 and r['supply'] == 0, 'store: watchdog is fed, supply at 2.6 V')
    c.set('d1')
    await asyncio.sleep(1)
    c.check(await c.scan(2.5) > 0, 'dock wakes it')
    c.set('d0')
    await asyncio.sleep(2)
    c.check((await c.report())['pwm'] > 0, 'burns again after the dock')
    await c.connect()
    await c.command.write_value(b'\x02', with_response=True)
    await asyncio.wait_for(c.gone.wait(), 6)
    await asyncio.sleep(0.5)
    c.check(await c.scan(3) == 0, 'store: ends a connection and stays silent')
    c.set('d1')
    s = await c.heard()
    c.check(s['flags'] == DOCKED | ON, f'and wakes again {s}')
    await c.connect()
    c.set('d0')
    await asyncio.sleep(0.5)
    await c.command.write_value(b'\x02', with_response=True)
    await asyncio.sleep(0.5)
    c.set('d1')
    await asyncio.sleep(3)
    c.check((await c.state())['flags'] == DOCKED, 'docked just after the store command: stays awake')


async def empty(c):
    await c.connect()
    c.set('b3350')
    await asyncio.sleep(CHECK)
    s = await c.state()
    c.check(s['flags'] == LOW and s['battery'] == 3350, f'low battery warning {s}')
    c.set('b2950')
    await asyncio.sleep(CHECK)
    c.check((await c.report())['pwm'] > 0, 'one low reading is not enough')
    await asyncio.wait_for(c.gone.wait(), 4 * CHECK)
    await asyncio.sleep(1.5)
    c.check((await c.report())['pwm'] == 0 and await c.scan(3) == 0, 'empty battery: everything off')


async def led(c):
    """LEDs that need little, much, and too much voltage."""
    await c.connect()
    for mv, step, fault in ((2400, 0, 0), (2620, 2, 0), (2700, 3, 0), (2890, 3, LED_FAULT)):
        c.set(f'v{mv}')
        await c.write(0)
        await asyncio.sleep(CHECK)
        r = await c.report()
        c.check(r['supply'] == 0 and r['pwm'] == 0, 'supply rests at 2.6 V when out')
        await c.write(1, 230, 0)
        await asyncio.sleep(1.8)
        r, s = await c.report(), await c.state()
        ma = s['led'] / 1000 * r['pwm'] / 128
        c.check((s['flags'] & LED_FAULT) == fault, f"LED fault flag {fault}")
        c.check(r['supply'] == step, f"LED of {mv} mV: {2600 + 100 * r['supply']} mV, average {ma:.2f} mA")
        if not fault:
            c.check(abs(ma - 3.46) < 0.1 or r['pwm'] == 116, 'brightness is right')


async def interval(c):
    """The runtime depends on a slow connection: the candle must ask for it."""
    asked = []
    original = c.controller.on_hci_command_packet

    def spy(packet):
        if packet.name == 'HCI_LE_CONNECTION_UPDATE_COMMAND':
            asked.append((packet.connection_interval_min * 1.25, packet.max_latency))
        return original(packet)
    c.controller.on_hci_command_packet = spy
    manager = c.phone.l2cap_channel_manager
    answer = manager.on_l2cap_connection_parameter_update_request

    def request(connection, cid, r):
        asked.append((r.interval_min * 1.25, r.latency))
        return answer(connection, cid, r)
    manager.on_l2cap_connection_parameter_update_request = request
    await c.connect()
    await asyncio.sleep(9)
    c.check((1000.0, 0) in asked, f'asks for one radio moment per second: {asked}')


async def alone(c):
    """Nobody connects. Now the radio must rest: this decides the runtime."""
    sent = []
    original = c.controller.on_hci_command_packet

    def spy(packet):
        sent.append(packet.name)
        return original(packet)
    c.controller.on_hci_command_packet = spy
    radio = c.controller.le_legacy_advertiser

    def calm():
        return radio.enabled and radio.advertising_interval_min * 0.625 == 1000  # ms
    while not radio.enabled:  # it starts at a random moment, within a second
        await asyncio.sleep(0.05)
    await asyncio.sleep(0.2)
    c.check(calm(), 'one broadcast per second, also just after the start')
    sent.clear()
    await asyncio.sleep(9)
    c.check(not sent, f'and the radio is left alone: {len(sent)} commands in 9 s')
    c.set('d1')
    await asyncio.sleep(1)
    c.set('d0')
    await asyncio.sleep(9)
    c.check(calm() and len(sent) < 12, f'the dock only changes the message: {len(sent)} commands')
    await c.connect()
    await c.write(0)
    await c.connection.disconnect()
    await asyncio.sleep(2)  # it waits a random time, up to a second
    c.check(calm(), 'back after a connection')
    sent.clear()
    await asyncio.sleep(9)
    c.check(not sent, f'and left alone: {len(sent)} commands in 9 s')


async def restart(c):
    """What a watchdog reset, a crash or an exchanged battery leaves behind."""
    async def again(*lines):
        if not c.gone.is_set():
            await c.connection.disconnect()
        # Here the radio sits behind a serial line. An answer that is on its way during
        # the restart would confuse the next start, so wait for a quiet moment.
        await asyncio.sleep(1.2)
        while time.monotonic() - c.last_command < 0.3:
            await asyncio.sleep(0.05)
        n = len(c.log)
        c.set('r')
        while not any('main : STACK' in l for l in c.log[n:]):
            await asyncio.sleep(0.01)
        for l in lines:  # in time for the first battery measurement
            c.set(l)
        await asyncio.sleep(2.5)

    await c.connect()
    await c.write(1, 99, 7)
    await asyncio.sleep(SAVE)
    await again()
    await c.connect()
    c.check(await c.flame.read_value() == bytes([1, 99, 7]), 'settings survive a restart')
    c.check((await c.report())['pwm'] > 0, 'burns again by itself')

    await c.write(0)
    await asyncio.sleep(SAVE)
    await again()
    r = await c.report()
    await c.connect()
    c.check(await c.flame.read_value() == bytes([0, 99, 7]) and r['pwm'] == 0, 'off stays off')

    await c.command.write_value(b'\x02', with_response=True)
    await asyncio.sleep(4)
    await again()
    c.check((await c.report())['pwm'] == 0 and await c.scan(3) == 0, 'store survives a restart')
    c.set('d1')
    await asyncio.sleep(1)
    c.set('d0')
    await asyncio.sleep(2)
    c.check((await c.report())['pwm'] > 0, 'the dock ends it')

    await again('b2950')
    c.check((await c.report())['pwm'] == 0 and await c.scan(3) == 0, 'empty at the start: stays off')
    c.set('b3500')
    c.set('d1')
    await asyncio.sleep(1)
    c.check(await c.scan(2.5) > 0, 'and wakes up on the dock')
    await asyncio.sleep(CHECK)
    c.check((await c.report())['fed'] > 0, 'the watchdog is still fed')


SCENARIOS = {f.__name__: f for f in (basics, broadcast, idle, dock, store, empty, led, interval, alone, restart)}


async def one(name, port):
    c = Candle(name, port)
    try:
        await c.start()
        await asyncio.sleep(2)
        await SCENARIOS[name](c)
        await asyncio.sleep(0.2)
        c.check(not any('ASSERT' in l or 'FATAL' in l or 'overflow' in l for l in c.log), 'no crash')
    except Exception as e:
        c.check(False, f'stopped: {type(e).__name__} {e}')
    finally:
        await c.stop()
    return c


async def main():
    names = sys.argv[3:] or list(SCENARIOS)
    done = await asyncio.gather(*(one(n, 7700 + i) for i, n in enumerate(names)))
    stacks = {}
    for c in done:
        for k, (used, size) in c.stacks.items():
            stacks[k] = (max(used, stacks.get(k, (0, 0))[0]), size)
    for k, (used, size) in sorted(stacks.items()):
        print(f'  stack {k:28s}{used:5d} of {size}')
    failed = sum(c.failed for c in done)
    print(f'emulator: {failed} checks FAILED' if failed else 'emulator: all checks passed')
    return failed != 0


sys.exit(asyncio.run(main()))

"""Twenty candles with the real firmware in emulators, an ESP32 with real limits, and a
real Home Assistant. Only the radio waves are simulated.

Needs firmware/build/emulator, see run.sh.
"""
import asyncio
import os
from pathlib import Path
import random
import re
import socket
import time

from bleak_esphome import connect_scanner
from bumble.controller import Controller
from bumble.hci import Address, OwnAddressType
from bumble.transport import open_transport
import pytest

from esp32 import Air, ESP32, radio, to_int
from homeassistant.components.bluetooth import async_last_service_info, async_register_scanner
from homeassistant.config_entries import SOURCE_USER

FIRMWARE = Path(__file__).parents[2] / 'firmware/build/emulator/zephyr/zephyr.elf'
QEMU = next(Path.home().glob('zephyr-sdk-*/**/qemu-system-arm'), None)
COUNT = int(os.environ.get('COUNT', 20))
SETTLE = 2.5  # seconds until everyone has broadcast twice


class Candle:
    """An emulated candle."""

    def __init__(self, link, number):
        self.link, self.number, self.log = link, number, []
        self.address = f'AA:BB:CC:DD:{0x10 + number:02X}:01'
        self.entity = f'tealight_{0x10 + number:02x}01'

    async def start(self):
        with socket.socket() as s:  # a free port, so that tests can run side by side
            s.bind(('127.0.0.1', 0))
            port = s.getsockname()[1]
        self.hci = await open_transport(f'tcp-server:127.0.0.1:{port}')
        self.controller = Controller(
            self.entity, host_source=self.hci.source, host_sink=self.hci.sink, link=self.link,
            public_address=Address(self.address, Address.PUBLIC_DEVICE_ADDRESS))
        radio = self.controller.le_legacy_advertiser
        reset = self.controller.on_hci_reset_command

        def on_reset(command):  # the simulated controller ignores it
            radio.stop()
            return reset(command)
        self.controller.on_hci_reset_command = on_reset

        def fire():  # it takes the interval for milliseconds, but the unit is 0.625 ms
            radio.send_advertising_data()
            radio.timer_handle = asyncio.get_running_loop().call_later(
                radio.advertising_interval_min * 0.625e-3 + random.uniform(0, 0.01),
                radio._on_timer_fired)
        radio._on_timer_fired = fire

        self.reader = None
        self.qemu = await asyncio.create_subprocess_exec(
            'setpriv', '--pdeathsig', 'KILL',  # don't stay behind when this test is stopped
            QEMU, '-cpu', 'cortex-m33', '-machine', 'mps2-an521', '-m', '16', '-display', 'none',
            '-monitor', 'none', '-serial', 'stdio', '-serial', f'tcp:127.0.0.1:{port}',
            '-kernel', FIRMWARE, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT)
        self.reader = asyncio.create_task(self.read())

    async def read(self):
        while line := await self.qemu.stdout.readline():
            self.log.append(line.decode(errors='replace').strip())

    def set(self, line):
        self.qemu.stdin.write((line + '\n').encode())

    async def burns(self):
        """Is there current through the LED? This comes from the PWM, not from the radio."""
        n = len(self.log)
        self.set('?')
        while not (found := [m for x in self.log[n:] if (m := re.search(r'pwm=(\d+)', x))]):
            await asyncio.sleep(0.02)
        return int(found[-1][1]) > 0

    async def stop(self):
        if self.reader:
            self.reader.cancel()
        self.qemu.kill()
        await self.qemu.wait()
        self.controller.le_legacy_advertiser.stop()
        await self.hci.close()


@pytest.fixture
def expected_lingering_tasks():
    return True  # of the simulated radio


@pytest.fixture
def expected_lingering_timers():
    return True


@pytest.fixture
def link(socket_enabled):
    return Air()


@pytest.fixture
async def candles(link):
    all_ = [Candle(link, i) for i in range(COUNT)]
    try:
        for c in all_:
            await c.start()
        yield all_
    finally:
        await asyncio.gather(*(c.stop() for c in all_ if hasattr(c, 'reader')))


async def proxy(hass, link, **kw):
    esp = ESP32(link, **kw)
    await esp.start()
    data = connect_scanner(esp, esp.info, True)
    async_register_scanner(hass, data.scanner)
    data.scanner.async_setup()
    return esp


async def until(condition, seconds, what):
    """Wait for something, and tell how long it took."""
    start = time.monotonic()
    while not (result := condition()):
        if time.monotonic() - start > seconds:
            pytest.fail(f'{what}: not within {seconds} s')
        await asyncio.sleep(0.05)
    return time.monotonic() - start


async def add_all(hass, count=COUNT):
    """Wait until all are heard, then add them in one go, as in the user interface."""
    flows = hass.config_entries.flow
    await until(lambda: len(flows.async_progress()) == count, 20, f'{count} candles heard')
    form = await flows.async_init('tealight', context={'source': SOURCE_USER})
    choice = form['data_schema']({})  # everything is ticked
    assert len(choice['candles']) == count
    await flows.async_configure(form['flow_id'], choice)
    await until(lambda: len(hass.states.async_all('light')) == count, 10, 'lights added')
    await hass.async_block_till_done()


async def light(hass, service, entity='all', **data):
    await hass.services.async_call(
        'light', service, {'entity_id': entity, **data}, blocking=True)


def idle(hass):
    return all(not e.runtime_data._wanted and not e.runtime_data._lock.locked()
               for e in hass.config_entries.async_entries('tealight'))


def state(hass, candle):
    return hass.states.get(f'light.{candle.entity}')


async def check(hass, candles, burns, brightness=None):
    """The lamp, the broadcast and Home Assistant agree."""
    assert [await c.burns() for c in candles] == [burns] * len(candles)
    for c in candles:
        s = state(hass, c)
        assert s.state == ('on' if burns else 'off'), c.entity
        assert brightness is None or s.attributes['brightness'] == brightness, c.entity


async def test_twenty(hass, link, candles):
    esp = await proxy(hass, link)
    await add_all(hass)
    await check(hass, candles, True, 230)
    assert esp.connects == 0  # all of that without a connection

    await light(hass, 'turn_off')
    t = await until(lambda: idle(hass), 90, 'all off')
    print(f'\n  {COUNT} candles off, first time: {t:.1f} s')
    await asyncio.sleep(SETTLE)
    await check(hass, candles, False)
    assert esp.discoveries == COUNT

    await light(hass, 'turn_on', brightness=100)
    t = await until(lambda: idle(hass), 90, 'all on')
    print(f'  {COUNT} candles on: {t:.1f} s')
    await asyncio.sleep(SETTLE)
    await check(hass, candles, True, 100)

    one = candles[7]
    await light(hass, 'turn_off', f'light.{one.entity}')
    t = await until(lambda: idle(hass), 20, 'one off')
    print(f'  one candle off: {t:.1f} s')
    await asyncio.sleep(SETTLE)  # it fades out
    assert not await one.burns() and await candles[8].burns()
    assert esp.discoveries == COUNT  # only the first time
    assert esp.most <= 3 and not esp.connections and esp.failures == 0

    # The candle decides: lifted off the dock it lights itself
    candles[4].set('d1')
    dock = f'binary_sensor.{candles[4].entity}_dock'
    await until(lambda: hass.states.get(dock).state == 'on', 8, 'docked')
    candles[4].set('d0')
    await until(lambda: state(hass, candles[4]).state == 'on', 8, 'lifted off')
    assert await candles[4].burns()


async def test_trouble(hass, link, candles):
    """A bad connection, a candle that is gone, one held by a phone, and one put away."""
    esp = await proxy(hass, link, unlucky=0.25)
    await add_all(hass)
    gone, held, stored, rest = candles[0], candles[1], candles[2], candles[3:]

    esp.deaf_to.add(to_int(gone.address))
    phone = await radio('phone', '02:00:00:00:00:99', link)
    await hass.services.async_call('button', 'press', {
        'entity_id': f'button.{stored.entity}_store_until_docked'}, blocking=True)
    assert state(hass, stored).state == 'unavailable'
    await asyncio.sleep(11)  # longer than "heard lately"
    assert not await stored.burns()
    assert state(hass, stored).state == 'unavailable'

    await phone.connect(Address(held.address, Address.PUBLIC_DEVICE_ADDRESS),
                        own_address_type=OwnAddressType.PUBLIC)
    await light(hass, 'turn_off')
    entries = {e.unique_id: e.runtime_data
               for e in hass.config_entries.async_entries('tealight')}
    await asyncio.sleep(10)
    assert entries[held.address]._wanted and await held.burns()
    t = await until(lambda: not any(entries[c.address]._wanted for c in rest), 90, 'the others')
    print(f'\n  {len(rest)} candles off, {esp.failures} failed attempts: {t:.1f} s')
    assert esp.failures > 0
    await asyncio.sleep(SETTLE)
    assert [await c.burns() for c in rest] == [False] * len(rest)
    # The candle hangs up on a forgotten phone (after 22 s here, normally 2 minutes)
    await until(lambda: not entries[held.address]._wanted, 30, 'held by a phone')
    assert await gone.burns() and entries[gone.address]._wanted

    esp.deaf_to.clear()
    t = await until(lambda: idle(hass), 30, 'the last one')
    print(f'  back in reach: off after {t:.1f} s')
    await asyncio.sleep(SETTLE)
    assert not await gone.burns() and not await held.burns()

    stored.set('d1')
    await until(lambda: state(hass, stored).state == 'off', 8, 'back from storage')
    stored.set('d0')
    await until(lambda: state(hass, stored).state == 'on', 8, 'lit')


async def test_two_proxies(hass, link, candles):
    """Two ESP32s share the work, and a candle may move from one to the other."""
    near = await proxy(hass, link, rssi=-50)
    far = await proxy(hass, link, mac='02:00:00:00:00:02', rssi=-50)
    near.deaf_to = {to_int(c.address) for c in candles[10:]}
    far.deaf_to = {to_int(c.address) for c in candles[:10]}
    await add_all(hass)
    await light(hass, 'turn_off')
    t = await until(lambda: idle(hass), 90, 'all off')
    print(f'\n  {COUNT} candles off with two ESP32s, first time: {t:.1f} s')
    assert near.connects == far.connects == 10
    await asyncio.sleep(SETTLE)
    await check(hass, candles, False)

    near.deaf_to, far.deaf_to = {to_int(candles[0].address)}, set()
    await until(lambda: async_last_service_info(hass, candles[0].address, True).source
                == far.info.mac_address, 30, 'heard by the other one')
    await light(hass, 'turn_on', f'light.{candles[0].entity}')
    # Home Assistant may try the old one first, and that takes 20 s
    t = await until(lambda: idle(hass), 40, 'moved to another room')
    print(f'  moved to the other ESP32: on after {t:.1f} s')
    await asyncio.sleep(SETTLE)
    assert await candles[0].burns() and far.connects == 11

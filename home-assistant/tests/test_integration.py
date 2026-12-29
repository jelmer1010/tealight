"""The integration with made-up broadcasts and a made-up connection. Fast; the real
firmware is in test_candles.py."""
import asyncio
from datetime import timedelta
import struct
from time import monotonic
from unittest.mock import patch

from bleak.backends.device import BLEDevice
from bleak.backends.scanner import AdvertisementData
from bleak.exc import BleakError
from habluetooth import BluetoothServiceInfoBleak
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry, async_fire_time_changed)

from homeassistant.components.bluetooth import async_get_advertisement_callback
from homeassistant.config_entries import SOURCE_USER
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import device_registry as dr
import homeassistant.util.dt as dt_util

from custom_components.tealight import candle as candle_module
from custom_components.tealight.protocol import COMMAND, FLAME, SERVICE, flame, parse

A = 'AA:BB:CC:DD:12:34'
LIGHT, DOCK = 'light.tealight_1234', 'binary_sensor.tealight_1234_dock'
DOCKED, LOW, FAULT, STORED, ON = 1, 2, 4, 8, 16


def payload(flags=ON, brightness=230, flicker=128, percent=66, mv=3900, ua=9300, version=1):
    return struct.pack('<BBBBBHHB', version, flags, brightness, flicker, percent, mv, ua, 1)


def hear(hass, address=A, data=None, age=0, **kw):
    """A broadcast arrives through hci0, which only listens passively: no name."""
    data = payload(**kw) if data is None else data
    adv = AdvertisementData(None, {}, {SERVICE: data}, [], None, -60, ())
    async_get_advertisement_callback(hass)(BluetoothServiceInfoBleak(
        name=address, address=address, rssi=-60, manufacturer_data={}, service_data={SERVICE: data},
        service_uuids=[], source='local', device=BLEDevice(address, None, {}), advertisement=adv,
        connectable=True, time=monotonic() - age, tx_power=None))


class Radio:
    """Stands in for establish_connection and the client it returns."""

    def __init__(self):
        self.writes, self.open, self.most, self.fail, self.delay = [], 0, 0, 0, 0
        self.on_write, self.write_delay, self.connecting, self.order = None, 0, 0, []

    async def __call__(self, cls, device, name, **kw):
        self.open += 1
        self.most = max(self.most, self.open)
        self.order.append(device.address)
        assert not self.connecting, 'an ESP32 connects to one at a time'
        self.connecting += 1
        await asyncio.sleep(self.delay)
        self.connecting -= 1
        if self.fail:
            self.fail -= 1
            self.open -= 1
            raise BleakError('no luck')
        return Client(self, device.address)


class Client:
    def __init__(self, radio, address):
        self.radio, self.address = radio, address

    async def write_gatt_char(self, uuid, data, response):
        assert response
        await asyncio.sleep(self.radio.write_delay)
        self.radio.writes.append((self.address, uuid, bytes(data)))
        if self.radio.on_write:
            self.radio.on_write()

    async def clear_cache(self):
        return True

    async def disconnect(self):
        self.radio.open -= 1


@pytest.fixture
def radio():
    with patch.object(candle_module, 'establish_connection', Radio()) as r:
        yield r


@pytest.fixture
async def candle(hass, radio):
    hear(hass)
    return await add(hass, A)


async def add(hass, address):
    entry = MockConfigEntry(domain='tealight', unique_id=address, data={'address': address})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def call(hass, domain, service, entity, **data):
    await hass.services.async_call(domain, service, {'entity_id': entity, **data}, blocking=True)


async def sent(hass):
    await hass.async_block_till_done(wait_background_tasks=True)


def test_protocol():
    s = parse({SERVICE: payload(DOCKED | FAULT, 7, 9, 50, 3500, 1200)})
    assert (s.on, s.docked, s.led_fault, s.brightness, s.flicker, s.battery, s.battery_mv,
            s.led_ua) == (False, True, True, 7, 9, 50, 3500, 1200)
    assert parse({}) is parse({SERVICE: b'\1\2'}) is parse({SERVICE: payload(version=2)}) is None
    assert parse({SERVICE: payload() + b'later'}).on
    assert flame(False) == b'\0\0' and flame(True, 5) == b'\1\5' and flame(True, None, 0) == b'\1\0\0'


async def test_shows_the_broadcast(hass, candle):
    s = hass.states.get(LIGHT)
    assert s.state == 'on' and s.attributes['brightness'] == 230
    assert hass.states.get('number.tealight_1234_flicker').state == '50'
    assert hass.states.get('sensor.tealight_1234_battery').state == '66'
    assert hass.states.get('sensor.tealight_1234_battery_voltage').state == '3.9'
    assert hass.states.get('sensor.tealight_1234_led_current') is None  # off by default
    assert hass.states.get(DOCK).state == 'off'
    assert hass.states.get('binary_sensor.tealight_1234_led').state == 'off'
    hear(hass, flags=ON | DOCKED | FAULT, percent=70)
    await hass.async_block_till_done()
    assert hass.states.get(LIGHT).state == 'off'  # dark on the dock
    assert hass.states.get(DOCK).state == 'on'
    assert hass.states.get('binary_sensor.tealight_1234_led').state == 'on'
    assert [d.name for d in dr.async_entries_for_config_entry(
        dr.async_get(hass), candle.entry_id)] == ['Tealight 1234']


async def test_commands(hass, candle, radio):
    await call(hass, 'light', 'turn_on', LIGHT, brightness=99)
    assert hass.states.get(LIGHT).attributes['brightness'] == 99  # at once
    await sent(hass)
    await call(hass, 'light', 'turn_off', LIGHT)
    await sent(hass)
    await call(hass, 'number', 'set_value', 'number.tealight_1234_flicker', value=100)
    await sent(hass)
    await call(hass, 'light', 'turn_on', LIGHT)
    await sent(hass)
    assert [w[1:] for w in radio.writes] == [
        (FLAME, b'\1\x63'), (FLAME, b'\0\0'), (FLAME, b'\0\0\xff'), (FLAME, b'\1\0')]
    s = hass.states.get(LIGHT)
    assert s.state == 'on' and s.attributes['brightness'] == 99
    hear(hass, flags=0, brightness=12)  # the candle has the last word
    await hass.async_block_till_done()
    assert hass.states.get(LIGHT).state == 'off'
    assert radio.open == 0


async def test_slider(hass, candle, radio):
    """Of fifty quick changes only a few go out, and the last one always."""
    radio.delay = radio.write_delay = 0.05
    for b in range(10, 60):
        await call(hass, 'light', 'turn_on', LIGHT, brightness=b)
        await asyncio.sleep(0.002)
    await sent(hass)
    assert len(radio.writes) < 15 and radio.writes[-1][2] == bytes([1, 59])


async def test_change_during_the_write(hass, candle, radio):
    def meanwhile():
        radio.on_write = None
        candle.runtime_data.set_flame(on=False)
    radio.on_write = meanwhile
    await call(hass, 'light', 'turn_on', LIGHT, brightness=50)
    await sent(hass)
    assert [w[2] for w in radio.writes] == [b'\1\x32', b'\0\x32']
    assert hass.states.get(LIGHT).state == 'off' and radio.most == 1


async def test_retries(hass, candle, radio):
    radio.fail = 2
    await call(hass, 'light', 'turn_off', LIGHT)
    for _ in range(40):  # each new try waits until the candle is heard again
        await asyncio.sleep(0.1)
        hear(hass)
        if radio.writes:
            break
    await sent(hass)
    assert radio.writes == [(A, FLAME, b'\0\0')]
    assert hass.states.get(LIGHT).state == 'off'


async def test_out_of_reach(hass, radio):
    """Doesn't keep the proxy busy with a candle that is not there, but remembers."""
    hear(hass, age=60)
    await add(hass, A)
    await call(hass, 'light', 'turn_off', LIGHT)
    await asyncio.sleep(1.2)
    assert radio.most == 0 and hass.states.get(LIGHT).state == 'off'
    hear(hass)
    await sent(hass)
    assert radio.writes == [(A, FLAME, b'\0\0')]


async def test_gives_up(hass, radio, caplog):
    with patch.object(candle_module, 'KEEP', 0.5):
        hear(hass, age=60)
        await add(hass, A)
        await call(hass, 'light', 'turn_off', LIGHT)
        await sent(hass)
    assert 'could not be reached' in caplog.text and not radio.writes
    assert hass.states.get(LIGHT).state == 'on'  # what it really does


async def test_buttons(hass, candle, radio):
    await call(hass, 'button', 'press', 'button.tealight_1234_find')
    radio.fail = 1
    with pytest.raises(HomeAssistantError, match='could not be reached'):
        await call(hass, 'button', 'press', 'button.tealight_1234_find')
    hear(hass, flags=ON | DOCKED)
    await hass.async_block_till_done()
    with pytest.raises(ServiceValidationError, match='dock'):
        await call(hass, 'button', 'press', 'button.tealight_1234_store_until_docked')
    hear(hass)
    await hass.async_block_till_done()
    await call(hass, 'button', 'press', 'button.tealight_1234_store_until_docked')
    assert [w[1:] for w in radio.writes] == [(COMMAND, b'\1'), (COMMAND, b'\2')]
    assert hass.states.get(LIGHT).state == 'unavailable'
    hear(hass, flags=ON | STORED)
    await hass.async_block_till_done()
    assert hass.states.get(LIGHT).state == 'unavailable'
    hear(hass, flags=ON | DOCKED)
    await hass.async_block_till_done()
    assert hass.states.get(DOCK).state == 'on'


async def test_absent_at_the_start(hass, radio):
    entry = await add(hass, A)
    assert hass.states.get(LIGHT).state == 'unavailable'
    hear(hass, data=payload(version=9))
    await hass.async_block_till_done()
    assert hass.states.get(LIGHT).state == 'unavailable'
    hear(hass)
    await hass.async_block_till_done()
    assert hass.states.get(LIGHT).state == 'on'
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_removing_stops_the_work(hass, radio):
    hear(hass, age=60)
    entry = await add(hass, A)
    await call(hass, 'light', 'turn_off', LIGHT)
    assert await hass.config_entries.async_remove(entry.entry_id)
    hear(hass)
    await sent(hass)
    assert not radio.writes


async def test_goes_silent(hass, candle):
    with patch('habluetooth.manager.monotonic_time_coarse', return_value=monotonic() + 1000):
        async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=1000))
        await hass.async_block_till_done()
    assert hass.states.get(LIGHT).state == 'unavailable'
    hear(hass)
    await hass.async_block_till_done()
    assert hass.states.get(LIGHT).state == 'on'


async def test_discovery(hass, radio):
    hear(hass)
    await sent(hass)
    flows = hass.config_entries.flow.async_progress()
    assert [f['context']['title_placeholders']['name'] for f in flows] == ['Tealight 1234']
    result = await hass.config_entries.flow.async_configure(flows[0]['flow_id'], {})
    await hass.async_block_till_done()
    assert result['type'] == 'create_entry' and result['title'] == 'Tealight 1234'
    assert hass.states.get(LIGHT).state == 'on'
    hear(hass, brightness=3)
    await hass.async_block_till_done()
    assert not hass.config_entries.flow.async_progress()


async def test_add_all(hass, radio):
    """Twenty candles in one go, and three connections at a time."""
    addresses = [f'AA:BB:CC:DD:00:{i:02X}' for i in range(20)]
    for a in addresses:
        hear(hass, a)
    await sent(hass)
    assert len(hass.config_entries.flow.async_progress()) == 20
    start = lambda: hass.config_entries.flow.async_init('tealight', context={'source': SOURCE_USER})
    r = await start()
    r = await hass.config_entries.flow.async_configure(r['flow_id'], {'candles': []})
    assert r['errors'] == {'base': 'nothing_chosen'}
    r = await hass.config_entries.flow.async_configure(r['flow_id'], {'candles': addresses})
    await hass.async_block_till_done()
    assert r['type'] == 'create_entry'
    assert {e.unique_id for e in hass.config_entries.async_entries('tealight')} == set(addresses)
    assert not hass.config_entries.flow.async_progress()  # the separate questions are gone
    r = await start()
    assert r['reason'] == 'no_devices_found'
    radio.delay, radio.write_delay = 0.01, 0.05
    await call(hass, 'light', 'turn_off', 'all')
    await sent(hass)
    assert {w[0] for w in radio.writes} == set(addresses) and len(radio.writes) == 20
    assert radio.most == 3


async def test_next_broadcast_first(hass, radio):
    """Once per second each: connect to the one that is about to broadcast."""
    ages = {1: 3.9, 2: 0.3, 3: 2.6, 4: 1.75}  # so they are due in 0.1, 0.7, 0.4 and 0.25 s
    address = lambda i: f'AA:BB:CC:DD:00:{i:02X}'
    for i, age in ages.items():
        hear(hass, address(i), age=age)
        await add(hass, address(i))
        hear(hass, address(i), age=age)
    radio.delay = 0.02
    with patch.object(candle_module, 'HEAD_START', 0.05), \
            patch.object(candle_module, 'monotonic', return_value=monotonic()):
        first = hass.config_entries.async_entries('tealight')[1].runtime_data
        async with first._proxies['local'].place(first):  # keeps the radio busy
            await call(hass, 'light', 'turn_off', 'all')
            await asyncio.sleep(0.05)
            assert not radio.order
        await sent(hass)
    assert radio.order == [address(i) for i in (1, 4, 3, 2)]


async def test_cancelled_while_waiting(hass, candle):
    """Removing a candle that waits for its turn doesn't block the others."""
    proxy, c = candle_module.Proxy(), candle.runtime_data

    async def visit():
        async with proxy.place(c):
            await asyncio.sleep(10)
    tasks = [asyncio.create_task(visit()) for _ in range(3)]
    await asyncio.sleep(0)
    for t in reversed(tasks):
        t.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)
    assert not proxy._waiting and proxy._open == 0 and proxy._connecting is None
    async with asyncio.timeout(1):
        async with proxy.place(c):
            pass

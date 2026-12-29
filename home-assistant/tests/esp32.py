"""An ESP32 with ESPHome's Bluetooth proxy, as Home Assistant sees it.

Home Assistant's own code for ESPHome proxies (bleak_esphome) runs on top of this. Below
it is a simulated radio (bumble). It has the limits of the real thing: a few connections,
one attempt at a time, and no listening while it connects or disconnects.
"""
import asyncio
import random

from aioesphomeapi import APIVersion, BluetoothProxyFeature as F, DeviceInfo
from aioesphomeapi.api_pb2 import BluetoothLERawAdvertisementsResponse
from aioesphomeapi.core import BluetoothConnectionDroppedError
from aioesphomeapi.model import (
    BluetoothGATTCharacteristic, BluetoothGATTService, ESPHomeBluetoothGATTServices)
from bumble.controller import Controller
from bumble.device import Device, Peer
from bumble.hci import Address, OwnAddressType
from bumble.host import Host
from bumble.link import LocalLink
from bumble.transport.common import AsyncPipeSink

CONNECT_TIMEOUT = 20  # esp32_ble: connection_timeout
BROADCAST = 1.0  # CONFIG_CANDLE_BROADCAST_MS
# Estimates for the time on air: 7.5 to 11 ms per exchange, a few exchanges per step
SETUP, DISCOVERY, WRITE, HANG_UP = 0.08, 0.3, 0.03, 0.05


def to_int(address):
    return int(str(address).split('/')[0].replace(':', ''), 16)


class Air(LocalLink):
    """The simulated air. bumble sends data from the random address, also when the
    connection was made with the public one."""

    def send_acl_data(self, sender_controller, destination_address, transport, data):
        to = self.find_le_controller(destination_address)
        connection = sender_controller.le_connections.get(destination_address)
        if to and connection:
            asyncio.get_running_loop().call_soon(
                to.on_link_acl_data, connection.self_address, transport, data)


async def radio(name, address, link):
    """A simulated Bluetooth device that can listen and connect."""
    controller = Controller(
        name, link=link, public_address=Address(address, Address.PUBLIC_DEVICE_ADDRESS))
    device = Device(name=name, host=Host(controller, AsyncPipeSink(controller)))
    device.host.controller = controller
    await device.power_on()
    return device


class ESP32:
    api_version = APIVersion(1, 14)

    def __init__(self, link, mac='02:00:00:00:00:01', slots=5, rssi=-60, unlucky=0.0, listens=0.9):
        self.link, self.slots, self.rssi, self.unlucky = link, slots, rssi, unlucky
        self.listens = listens  # part of the time, while it connects
        self.info = DeviceInfo(
            name=f'proxy-{mac[-2:]}', mac_address=mac, bluetooth_mac_address=mac,
            esphome_version='2026.12.3', bluetooth_proxy_feature_flags=(
                F.PASSIVE_SCAN | F.ACTIVE_CONNECTIONS | F.REMOTE_CACHING | F.PAIRING
                | F.CACHE_CLEARING | F.RAW_ADVERTISEMENTS))
        self.connections = {}  # address: (connection, peer, state callback), None while busy
        self.radio = asyncio.Lock()
        self.deaf_to = set()
        self.most = self.connects = self.failures = self.discoveries = 0
        self.on_free = self.on_raw = lambda *_: None
        self.random = random.Random(1)
        self.batch, self.timer = [], None

    async def start(self):
        self.device = await radio('esp32', self.info.mac_address, self.link)
        self.device.on('advertisement', self.heard)
        await self.device.start_scanning(active=False)

    def heard(self, adv):
        if self.radio.locked() or to_int(adv.address) in self.deaf_to:
            return
        self.batch.append(adv)
        if self.timer is None:  # the proxy sends them on every 100 ms
            self.timer = asyncio.get_running_loop().call_later(0.1, self.flush)

    def flush(self):
        message = BluetoothLERawAdvertisementsResponse()
        for adv in self.batch:
            message.advertisements.add(
                address=to_int(adv.address), rssi=self.rssi, address_type=0,
                data=adv.data_bytes)
        self.batch, self.timer = [], None
        self.on_raw(message)

    # ---- what bleak_esphome calls ----
    def subscribe_bluetooth_connections_free(self, callback):
        self.on_free = callback
        self.count()
        return lambda: None

    def subscribe_bluetooth_le_raw_advertisements(self, callback):
        self.on_raw = callback
        return lambda: None

    def count(self):
        self.most = max(self.most, len(self.connections))
        self.on_free(self.slots - len(self.connections), self.slots, list(self.connections))

    async def bluetooth_device_connect(self, address, on_state, timeout, has_cache, **_):
        assert address not in self.connections, 'connected twice'
        if len(self.connections) >= self.slots:
            on_state(False, 0, 0)
            return lambda: None
        self.connections[address] = None
        self.count()
        try:
            async with self.radio:
                self.connects += 1
                target = Address(':'.join(f'{address:012X}'[i:i + 2] for i in range(0, 12, 2)),
                                 Address.PUBLIC_DEVICE_ADDRESS)
                if address in self.deaf_to:
                    await asyncio.sleep(CONNECT_TIMEOUT)
                    raise TimeoutError
                while self.random.random() > self.listens:
                    await asyncio.sleep(BROADCAST)  # missed it, wait for the next one
                connection = await self.device.connect(
                    target, own_address_type=OwnAddressType.PUBLIC, timeout=CONNECT_TIMEOUT)
                await asyncio.sleep(SETUP)
                if self.random.random() < self.unlucky:
                    await connection.disconnect()
                    raise TimeoutError
        except Exception:
            self.failures += 1
            del self.connections[address]
            self.count()
            on_state(False, 0, 0x3E)  # connection failed to be established
            return lambda: None
        self.connections[address] = connection, Peer(connection), on_state
        connection.on('disconnection', lambda *_: self.lost(address))
        if not has_cache:
            self.discoveries += 1
            await asyncio.sleep(DISCOVERY)
        on_state(True, 247, 0)
        return lambda: None

    def lost(self, address):
        if entry := self.connections.pop(address, None):
            self.count()
            entry[2](False, 0, 0)

    async def bluetooth_device_disconnect(self, address, timeout=5):
        if entry := self.connections.get(address):
            async with self.radio:
                await entry[0].disconnect()
                await asyncio.sleep(HANG_UP)
            self.lost(address)

    def bluetooth_device_disconnect_no_wait(self, address):
        self.task = asyncio.create_task(self.bluetooth_device_disconnect(address))

    async def bluetooth_device_clear_cache(self, address):
        return type('Response', (), {'success': True, 'error': 0})

    async def bluetooth_gatt_get_services(self, address):
        peer = self.connections[address][1]
        await peer.discover_services()
        await peer.discover_characteristics()
        return ESPHomeBluetoothGATTServices(address, [
            BluetoothGATTService(uuid=text(s.uuid), handle=s.handle, characteristics=[
                BluetoothGATTCharacteristic(uuid=text(c.uuid), handle=c.handle,
                                            properties=int(c.properties))
                for c in s.characteristics])
            for s in peer.services])

    async def bluetooth_gatt_write(self, address, handle, data, response, timeout=10):
        await asyncio.sleep(WRITE)
        if not (entry := self.connections.get(address)):
            raise BluetoothConnectionDroppedError('gone')
        await entry[1].write_value(handle, data, with_response=response)


def text(uuid):
    s = uuid.to_hex_str('-').lower()
    return s if len(s) == 36 else f'0000{s}-0000-1000-8000-00805f9b34fb'

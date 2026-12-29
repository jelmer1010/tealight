#include "ble.h"

#include <stdio.h>
#include <string.h>
#include <zephyr/bluetooth/bluetooth.h>
#include <zephyr/bluetooth/conn.h>
#include <zephyr/bluetooth/gatt.h>
#include <zephyr/bluetooth/services/bas.h>
#include <zephyr/bluetooth/uuid.h>
#include <zephyr/kernel.h>
#include <zephyr/settings/settings.h>

#define CANDLE_UUID(n) \
	BT_UUID_128_ENCODE(0x7ea11e00 + (n), 0x5c3b, 0x4f6a, 0x9d0e, 0x3b1c5a9f2d4eULL)
#define UUID_SERVICE BT_UUID_DECLARE_128(CANDLE_UUID(0))
#define UUID_FLAME BT_UUID_DECLARE_128(CANDLE_UUID(1))
#define UUID_COMMAND BT_UUID_DECLARE_128(CANDLE_UUID(2))
#define UUID_STATUS BT_UUID_DECLARE_128(CANDLE_UUID(3))

static const struct ble_events *events;
static struct ble_flame flame;
static struct ble_status status;
static K_MUTEX_DEFINE(lock);
static struct bt_conn *connection;
static bool enabled; /* advertise when not connected */
static bool ready;
static atomic_t lost; /* a connection ended, advertise again */

static ssize_t read_flame(struct bt_conn *conn, const struct bt_gatt_attr *attr, void *buf,
			  uint16_t len, uint16_t offset)
{
	struct ble_flame copy;

	k_mutex_lock(&lock, K_FOREVER);
	copy = flame;
	k_mutex_unlock(&lock);
	return bt_gatt_attr_read(conn, attr, buf, len, offset, &copy, sizeof(copy));
}

static ssize_t write_flame(struct bt_conn *conn, const struct bt_gatt_attr *attr, const void *buf,
			   uint16_t len, uint16_t offset, uint8_t flags)
{
	const uint8_t *data = buf;
	struct ble_flame copy;

	if (offset) {
		return BT_GATT_ERR(BT_ATT_ERR_INVALID_OFFSET);
	}
	if (len < 1 || len > sizeof(copy)) {
		return BT_GATT_ERR(BT_ATT_ERR_INVALID_ATTRIBUTE_LEN);
	}
	if (flags & BT_GATT_WRITE_FLAG_PREPARE) {
		return 0;
	}
	k_mutex_lock(&lock, K_FOREVER);
	copy = flame;
	k_mutex_unlock(&lock);

	copy.on = data[0] != 0;
	if (len > 1 && data[1]) { /* 0 keeps the brightness */
		copy.brightness = data[1];
	}
	if (len > 2) {
		copy.flicker = data[2];
	}
	/* at once, so a read straight after the write is right */
	k_mutex_lock(&lock, K_FOREVER);
	flame = copy;
	k_mutex_unlock(&lock);
	events->flame(&copy);
	return len;
}

static ssize_t write_command(struct bt_conn *conn, const struct bt_gatt_attr *attr,
			     const void *buf, uint16_t len, uint16_t offset, uint8_t flags)
{
	const uint8_t *data = buf;

	if (offset || len != 1) {
		return BT_GATT_ERR(BT_ATT_ERR_INVALID_ATTRIBUTE_LEN);
	}
	if (data[0] != COMMAND_FLASH && data[0] != COMMAND_STORE) {
		return BT_GATT_ERR(BT_ATT_ERR_VALUE_NOT_ALLOWED);
	}
	if (!(flags & BT_GATT_WRITE_FLAG_PREPARE)) {
		events->command(data[0]);
	}
	return len;
}

static ssize_t read_status(struct bt_conn *conn, const struct bt_gatt_attr *attr, void *buf,
			   uint16_t len, uint16_t offset)
{
	struct ble_status copy;

	k_mutex_lock(&lock, K_FOREVER);
	status.uptime_s = (uint32_t)(k_uptime_get() / 1000);
	copy = status;
	k_mutex_unlock(&lock);
	return bt_gatt_attr_read(conn, attr, buf, len, offset, &copy, sizeof(copy));
}

BT_GATT_SERVICE_DEFINE(candle,
	BT_GATT_PRIMARY_SERVICE(UUID_SERVICE),
	BT_GATT_CHARACTERISTIC(UUID_FLAME,
			       BT_GATT_CHRC_READ | BT_GATT_CHRC_WRITE |
			       BT_GATT_CHRC_WRITE_WITHOUT_RESP | BT_GATT_CHRC_NOTIFY,
			       BT_GATT_PERM_READ | BT_GATT_PERM_WRITE,
			       read_flame, write_flame, NULL),
	BT_GATT_CCC(NULL, BT_GATT_PERM_READ | BT_GATT_PERM_WRITE),
	BT_GATT_CHARACTERISTIC(UUID_COMMAND, BT_GATT_CHRC_WRITE, BT_GATT_PERM_WRITE,
			       NULL, write_command, NULL),
	BT_GATT_CHARACTERISTIC(UUID_STATUS, BT_GATT_CHRC_READ | BT_GATT_CHRC_NOTIFY,
			       BT_GATT_PERM_READ, read_status, NULL, NULL),
	BT_GATT_CCC(NULL, BT_GATT_PERM_READ | BT_GATT_PERM_WRITE),
);

/* ---- Advertising ---- */
static char name[sizeof("Tealight 0000")] = "Tealight";

static const struct bt_data adverts[] = {
	BT_DATA_BYTES(BT_DATA_FLAGS, BT_LE_AD_GENERAL | BT_LE_AD_NO_BREDR),
	BT_DATA_BYTES(BT_DATA_UUID128_ALL, CANDLE_UUID(0)),
};

static void advertise(bool fast)
{
	const struct bt_le_adv_param *param =
		fast ? BT_LE_ADV_PARAM(BT_LE_ADV_OPT_CONN, BT_GAP_MS_TO_ADV_INTERVAL(100),
				       BT_GAP_MS_TO_ADV_INTERVAL(150), NULL)
		     : BT_LE_ADV_PARAM(BT_LE_ADV_OPT_CONN, BT_GAP_MS_TO_ADV_INTERVAL(1000),
				       BT_GAP_MS_TO_ADV_INTERVAL(1100), NULL);
	const struct bt_data reply[] = {
		BT_DATA(BT_DATA_NAME_COMPLETE, name, strlen(name)),
	};

	bt_le_adv_stop();
	if (enabled && !connection) {
		bt_le_adv_start(param, adverts, ARRAY_SIZE(adverts), reply, ARRAY_SIZE(reply));
	}
}

static void slow_down(struct k_work *work)
{
	advertise(false);
}
static K_WORK_DELAYABLE_DEFINE(slow_work, slow_down);

static void speed_up(struct k_work *work)
{
	advertise(true);
	k_work_reschedule(&slow_work, K_SECONDS(CONFIG_CANDLE_FAST_SECONDS));
}
static K_WORK_DEFINE(fast_work, speed_up);

static void connected(struct bt_conn *conn, uint8_t err)
{
	if (!err) {
		connection = bt_conn_ref(conn);
	}
}

static void disconnected(struct bt_conn *conn, uint8_t reason)
{
	if (connection) {
		bt_conn_unref(connection);
		connection = NULL;
		atomic_set(&lost, 1);
	}
}

/* The connection object is free again, so advertising can start. This is also called
 * when advertising itself stops. Starting again then would never end. */
static void recycled(void)
{
	if (atomic_clear(&lost) && enabled) {
		k_work_submit(&fast_work);
	}
}

BT_CONN_CB_DEFINE(callbacks) = {
	.connected = connected,
	.disconnected = disconnected,
	.recycled = recycled,
};

int ble_start(const struct ble_events *ev)
{
	bt_addr_le_t address;
	size_t count = 1;
	int err;

	events = ev;
	err = bt_enable(NULL);
	if (err) {
		return err;
	}
	settings_load_subtree("bt");

	bt_id_get(&address, &count);
	if (count) {
		snprintf(name, sizeof(name), "Tealight %02X%02X", address.a.val[1],
			 address.a.val[0]);
		bt_set_name(name);
	}
	ready = true;
	return 0;
}

void ble_advertise(void)
{
	if (ready) {
		enabled = true;
		k_work_submit(&fast_work);
	}
}

void ble_stop(void)
{
	if (!ready) {
		return;
	}
	enabled = false;
	k_work_cancel_delayable(&slow_work);
	bt_le_adv_stop();
	if (connection) {
		bt_conn_disconnect(connection, BT_HCI_ERR_REMOTE_POWER_OFF);
	}
}

void ble_update_flame(const struct ble_flame *f)
{
	k_mutex_lock(&lock, K_FOREVER);
	flame = *f;
	k_mutex_unlock(&lock);
	if (ready) {
		bt_gatt_notify_uuid(NULL, UUID_FLAME, candle.attrs, f, sizeof(*f));
	}
}

void ble_update_status(const struct ble_status *s, uint8_t percent)
{
	struct ble_status copy = *s;

	copy.uptime_s = (uint32_t)(k_uptime_get() / 1000);
	k_mutex_lock(&lock, K_FOREVER);
	status = copy;
	k_mutex_unlock(&lock);
	if (ready) {
		bt_gatt_notify_uuid(NULL, UUID_STATUS, candle.attrs, &copy, sizeof(copy));
		if (bt_bas_get_battery_level() != percent) {
			bt_bas_set_battery_level(percent);
		}
	}
}

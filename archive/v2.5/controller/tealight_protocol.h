#pragma once
// Radio protocol and send queue for the LED tealights.
// Plain C++, no ESPHome types, so it can also be tested on a PC.
//
// One message: sync (3 units on, 3 off), start bit 1, 40 data bits, stop bit 1.
// One unit is 400 us. Bit 1 = on,off   bit 0 = off,on   highest bit first.
// Data: house | command (4 bits), channel (4 bits) | brightness | flicker | CRC-8.
// A candle listens once per second, so a message is repeated for 1.3 s.
#include <cmath>
#include <cstdint>
#include <vector>

namespace tealight {

enum Command : uint8_t { SET = 1, PAIR = 2, STORE = 3 };

static constexpr int32_t UNIT_US = 400;
static constexpr uint32_t REPEATS = 36;           // 36 x 36 ms = 1.3 s
static constexpr uint32_t SECOND_SEND_MS = 8000;  // SET and STORE are sent twice
static constexpr uint32_t BUDGET = 100;           // messages that may go out in a row
static constexpr uint32_t REFILL_MS = 21000;      // then one per 21 s: below 10 % air time per hour

struct Message {
  uint8_t channel, command, brightness, flicker;
};

inline uint8_t crc8(const uint8_t *data, int len) {
  uint8_t crc = 0xFF;
  while (len--) {
    crc ^= *data++;
    for (int i = 0; i < 8; i++)
      crc = (crc & 0x80) ? (crc << 1) ^ 0x07 : crc << 1;
  }
  return crc;
}

// On times are positive, off times negative, in microseconds.
inline std::vector<int32_t> encode(uint8_t house, const Message &m) {
  uint8_t data[5] = {house, static_cast<uint8_t>(m.command << 4 | (m.channel & 7)), m.brightness, m.flicker, 0};
  data[4] = crc8(data, 4);
  std::vector<int32_t> out;
  out.reserve(90);
  auto unit = [&out](bool on, int32_t n) {
    int32_t us = (on ? UNIT_US : -UNIT_US) * n;
    if (!out.empty() && (out.back() > 0) == on)
      out.back() += us;
    else
      out.push_back(us);
  };
  auto bit = [&unit](bool one) {
    unit(one, 1);
    unit(!one, 1);
  };
  unit(true, 3);
  unit(false, 3);
  bit(true);
  for (uint8_t byte : data)
    for (int i = 7; i >= 0; i--)
      bit(byte >> i & 1);
  bit(true);
  return out;
}

// Keeps only the newest setting per channel, so moving a slider never builds a backlog.
class Queue {
 public:
  void start(uint8_t house) {
    this->house_ = house;
    this->started_ = true;
  }
  bool started() const { return this->started_; }

  void brightness(uint8_t ch, float level) {
    uint8_t v = level <= 0.0f ? 0 : static_cast<uint8_t>(std::fmax(1.0f, std::round(level * 255.0f)));
    Channel &c = this->ch_[ch & 7];
    c.bri = v;
    const bool skip = v == 0 && c.skip_off;
    c.skip_off = false;
    if (skip)
      return;  // "store" switches the light entity off: the candle already knows
    if (!(this->mirror_ && v == this->ch_[0].bri))
      this->changed_(ch & 7);
  }
  void flicker(uint8_t ch, float percent) {
    Channel &c = this->ch_[ch & 7];
    c.flick = static_cast<uint8_t>(std::round(percent * 2.55f));
    if (c.bri != 0 && !(this->mirror_ && c.flick == this->ch_[0].flick))
      this->changed_(ch & 7);
  }
  void pair(uint8_t ch) {
    if (ch >= 1 && ch <= 7)
      this->ch_[ch].pair = true;
  }
  void store(uint8_t ch) {
    for (uint8_t i = 0; i < 8; i++) {
      if (ch == 0 || i == ch) {
        this->ch_[i].set = this->ch_[i].again = false;
        this->ch_[i].skip_off = true;
      }
    }
    this->ch_[ch & 7].store = true;
  }
  void resend() {
    for (uint8_t i = 1; i < 8; i++)
      this->ch_[i].set = true;
  }
  // While "all candles" copies its value to the other lights, do not send those copies.
  void mirror(bool on) { this->mirror_ = on; }

  // True when a message should go out now; pulses() then returns it.
  bool next(uint32_t now) {
    if (!this->started_)
      return false;
    if (this->busy_) {
      if (now - this->sent_at_ < 5000)
        return false;
      this->busy_ = false;  // transmitter never reported back
    }
    if (this->used_ == 0)
      this->refill_at_ = now;
    while (this->used_ > 0 && now - this->refill_at_ >= REFILL_MS) {
      this->refill_at_ += REFILL_MS;
      this->used_--;
    }
    if (this->used_ >= BUDGET)
      return false;

    for (uint8_t i = 1; i < 8; i++)
      if (this->ch_[i].pair) {
        this->ch_[i].pair = false;
        return this->send_(i, PAIR, now);  // sent once: a repeat could catch the next candle
      }
    for (uint8_t i = 0; i < 8; i++)
      if (this->ch_[i].store) {
        this->ch_[i].store = false;
        this->repeat_later_(i, STORE, now);
        return this->send_(i, STORE, now);
      }
    for (uint8_t n = 0; n < 8; n++) {
      uint8_t i = n == 0 ? 0 : 1 + (this->turn_ + n) % 7;  // broadcast first, then in turn
      if (this->ch_[i].set) {
        this->ch_[i].set = false;
        if (i != 0)
          this->turn_ = i - 1;
        this->repeat_later_(i, SET, now);
        return this->send_(i, SET, now);
      }
    }
    for (uint8_t i = 0; i < 8; i++)
      if (this->ch_[i].again && static_cast<int32_t>(now - this->ch_[i].again_at) >= 0) {
        this->ch_[i].again = false;
        return this->send_(i, this->ch_[i].again_cmd, now);
      }
    return false;
  }
  std::vector<int32_t> pulses() const { return encode(this->house_, this->msg_); }
  const Message &message() const { return this->msg_; }
  void done() { this->busy_ = false; }

 protected:
  struct Channel {
    uint8_t bri{0}, flick{128}, again_cmd{0};
    bool set{false}, pair{false}, store{false}, skip_off{false}, again{false};
    uint32_t again_at{0};
  };
  void changed_(uint8_t ch) {
    if (!this->started_)
      return;  // values restored at start-up are not sent
    if (ch == 0) {
      for (auto &c : this->ch_)
        c.set = c.again = false;  // replaced by the broadcast
    } else {
      this->ch_[0].again = false;  // a late repeat would undo this change
    }
    this->ch_[ch].set = true;
    this->ch_[ch].again = false;
  }
  void repeat_later_(uint8_t ch, uint8_t cmd, uint32_t now) {
    this->ch_[ch].again = true;
    this->ch_[ch].again_cmd = cmd;
    this->ch_[ch].again_at = now + SECOND_SEND_MS;
  }
  bool send_(uint8_t ch, uint8_t cmd, uint32_t now) {
    this->msg_ = {ch, cmd, cmd == SET ? this->ch_[ch].bri : uint8_t(0), cmd == SET ? this->ch_[ch].flick : uint8_t(0)};
    this->busy_ = true;
    this->sent_at_ = now;
    this->used_++;
    return true;
  }

  Channel ch_[8];
  Message msg_{};
  uint32_t sent_at_{0}, refill_at_{0}, used_{0};
  uint8_t house_{0}, turn_{0};
  bool started_{false}, busy_{false}, mirror_{false};
};

inline Queue queue;

}  // namespace tealight

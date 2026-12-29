// PC test of the controller's protocol and send queue.
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include "../controller/tealight_protocol.h"
using namespace tealight;
#define CHECK(x) do { n++; if (!(x)) { printf("FAILED line %d: %s\n", __LINE__, #x); bad++; } } while (0)
static int n, bad;
struct Air { uint32_t t0; Message m; };
static std::vector<Air> run(Queue &q, uint32_t &t, uint32_t ms) {
  std::vector<Air> v; uint32_t end = t + ms; static uint32_t busy;
  for (; (int32_t)(end - t) > 0; t += 50) {
    if (busy && (int32_t)(t - busy) >= 0) { q.done(); busy = 0; }
    if (q.next(t)) { v.push_back({t, q.message()}); busy = t + 1300; if (!busy) busy = 1; }
  }
  return v;
}
static bool is(const Air &a, int ch, int cmd, int bri = -1, int fl = -1) {
  return a.m.channel == ch && a.m.command == cmd && (bri < 0 || a.m.brightness == bri) && (fl < 0 || a.m.flicker == fl);
}
int main(int argc, char **argv) {
  if (argc == 6) {  // print one message for the simulator: house channel command brightness flicker
    for (int32_t p : encode(atoi(argv[1]), Message{(uint8_t)atoi(argv[2]), (uint8_t)atoi(argv[3]), (uint8_t)atoi(argv[4]), (uint8_t)atoi(argv[5])}))
      printf("%d\n", p);
    return 0;
  }
  for (int h = 0; h < 256; h += 15) for (int b = 0; b < 256; b += 17) {
    auto v = encode(h, Message{(uint8_t)(b % 8), SET, (uint8_t)b, (uint8_t)(255 - b)});
    int64_t sum = 0; bool alt = true;
    for (size_t i = 0; i < v.size(); i++) { sum += abs(v[i]); alt &= (v[i] > 0) == (i % 2 == 0); alt &= abs(v[i]) == 400 || abs(v[i]) == 800 || (i < 2 && abs(v[i]) == 1200); }
    CHECK(sum == 90 * 400); CHECK(alt); CHECK(v.size() % 2 == 0); CHECK(v.back() == -400);
  }
  uint32_t t = 1000;
  { Queue q; q.brightness(1, 1); q.flicker(1, 50); CHECK(run(q, t, 5000).empty()); q.start(0x5C); CHECK(run(q, t, 20000).empty()); }      // nothing at boot
  { Queue q; q.start(1); q.brightness(3, 0.5f); auto v = run(q, t, 30000);                                                               // sent twice
    CHECK(v.size() == 2); CHECK(is(v[0], 3, SET, 128)); CHECK(is(v[1], 3, SET, 128)); CHECK(v[1].t0 - v[0].t0 >= 8000 && v[1].t0 - v[0].t0 < 8200); }
  { Queue q; q.start(1); for (int i = 0; i <= 100; i++) { q.brightness(2, i / 100.0f); run(q, t, 50); } auto v = run(q, t, 30000);        // slider
    CHECK(v.size() <= 3); CHECK(is(v.back(), 2, SET, 255)); }
  { Queue q; q.start(1); q.brightness(1, 1); q.brightness(0, 0.2f); auto v = run(q, t, 30000); CHECK(v.size() == 2); CHECK(is(v[0], 0, SET, 51)); }  // broadcast replaces
  { Queue q; q.start(1); q.brightness(0, 0.2f); run(q, t, 2000); q.brightness(4, 1); auto v = run(q, t, 30000);                           // late broadcast repeat must not undo
    CHECK(v.size() == 2); CHECK(is(v[0], 4, SET, 255)); CHECK(is(v[1], 4, SET, 255)); }
  { Queue q; q.start(1); q.brightness(0, 0.6f); q.mirror(true); for (int i = 1; i < 8; i++) q.brightness(i, 0.6f); q.mirror(false);         // copies are not sent
    auto v = run(q, t, 30000); CHECK(v.size() == 2); CHECK(is(v[0], 0, SET)); q.resend(); v = run(q, t, 9000 + 1000); CHECK(v.size() >= 7); CHECK(is(v[0], v[0].m.channel, SET, 153)); }
  { Queue q; q.start(1); q.pair(5); q.brightness(5, 1); auto v = run(q, t, 30000); CHECK(v.size() == 3); CHECK(is(v[0], 5, PAIR)); CHECK(is(v[1], 5, SET)); CHECK(is(v[2], 5, SET)); }
  { Queue q; q.start(1); q.brightness(2, 1); run(q, t, 30000); q.store(2); q.brightness(2, 0); auto v = run(q, t, 30000);                  // store, then "off" is silent once
    CHECK(v.size() == 2); CHECK(is(v[0], 2, STORE)); CHECK(is(v[1], 2, STORE)); q.brightness(2, 0); v = run(q, t, 30000); CHECK(v.size() == 2); CHECK(is(v[0], 2, SET, 0)); }
  { Queue q; q.start(1); q.pair(0); q.pair(8); CHECK(run(q, t, 5000).empty()); }
  { Queue q; q.start(1); size_t total = 0; for (int i = 0; i < 3600 * 4; i++) { q.brightness(1 + i % 7, (i % 50) / 50.0f); total += run(q, t, 250).size(); }  // one hour of constant slider use
    printf("messages in a very busy hour: %zu = %.1f %% air time (limit 10 %%)\n", total, total * 1.296 / 36.0); CHECK(total * 1.296 < 360); }
  { Queue q; q.start(1); t = 0xFFFFF000u; q.brightness(1, 1); auto v = run(q, t, 30000); CHECK(v.size() == 2); CHECK(v[1].t0 - v[0].t0 < 8200); }           // millis() wrap
  { Queue q; q.start(1); t = 0; int seen[8] = {}; for (int i = 0; i < 200; i++) { q.brightness(1, (i % 9) / 9.0f); if (i == 0) for (int c = 2; c < 8; c++) q.brightness(c, 1); for (auto &a : run(q, t, 100)) seen[a.m.channel]++; }
    for (int c = 1; c < 8; c++) CHECK(seen[c] > 0); }                                                                                      // a busy slider does not block others
  printf("%d checks, %d failed\n", n, bad);
  return bad != 0;
}

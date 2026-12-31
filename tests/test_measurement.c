#include <assert.h>
#include <stdio.h>
#include "measurement.h"

int main(void)
{
    timing_t t = measure(100000, 101000, 125000, 0);
    assert(!t.miss && !t.margin && !t.jitter && t.delay == 1000 && t.elapsed == 24000);
    t = measure(150000, 152000, 175001, 101000);
    assert(t.miss && t.margin == -1 && t.jitter == 1000 && !t.overrun);
    t = measure(200000, 251000, 256000, 152000);
    assert(t.overrun && t.backlog == 1 && t.response == 56000);
    assert(skip_releases(250000, 200000, 5) == 0);
    assert(skip_releases(350000, 200000, 5) == 2);
    assert(skip_releases(350000, 200000, 1) == 1);
    uint64_t old = 4294967290ULL;
    assert(cpu_percent(old, old + 10000, 50000) == 8000);
    assert(cpu_percent(0, 40000, 50000) == 2000);
    assert(cpu_percent(100, 99, 20) < 0 && cpu_percent(0, 100, 99) < 0);
    assert(cpu_percent(0, 0, 0) < 0 && cpu_percent(10, 10, 50) == 10000);
    experiment_t e = {.level = {80, 20}, .seed = 602, .epoch = 100};
    assert(load_percent(&e, 0, 90) == 0);
    assert(load_percent(&e, 0, 100) == 80 && load_percent(&e, 1, 100) == 20);
    assert(load_percent(&e, 0, 100+24*FRAME_US) == 70);
    for (int m = 0; m < MODE_COUNT; ++m) {
        e.mode[0] = m;
        int low = 100, high = 0;
        for (int i = 0; i < 500; ++i) {
            int v = load_percent(&e, 0, 100 + i*FRAME_US);
            assert(v >= 0 && v <= 80 && v == load_percent(&e, 0, 100 + i*FRAME_US));
            if (v > high) high = v;
            if (v < low) low = v;
        }
        if (m != CONSTANT) assert(low < high);
    }
    e.mode[0] = CONSTANT;
    assert(frame_at(&e, e.epoch + FRAME_US).index == 1);
    e.shift_ms = MAX_SHIFT_MS;
    int64_t start = e.epoch;
    int changed = 0;
    for (int i = 0; i < 1000; ++i) {
        load_frame_t f = frame_at(&e, start);
        assert(f.index == i && f.start == start);
        assert(f.end - start >= FRAME_US - 2*MAX_SHIFT_MS*1000);
        assert(f.end - start <= FRAME_US + 2*MAX_SHIFT_MS*1000);
        assert(frame_at(&e, f.end - 1).index == i);
        assert(frame_at(&e, e.epoch + (int64_t)i*FRAME_US + FRAME_US/2).start == start);
        assert(frame_duty(&e, 0, f) == load_percent(&e, 0, f.end - 1));
        experiment_t other = e;
        ++other.seed;
        changed += frame_at(&other, e.epoch + (int64_t)i*FRAME_US + FRAME_US/2).start != start;
        start = f.end;
    }
    assert(changed > 800);
    puts("measurement: OK");
    return 0;
}

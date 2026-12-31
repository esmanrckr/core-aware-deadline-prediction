#include "measurement.h"

timing_t measure(int64_t release, int64_t start, int64_t finish, int64_t previous)
{
    int64_t absolute = release + DEADLINE_US;
    return (timing_t){
        .release = release, .start = start, .finish = finish, .absolute = absolute,
        .response = finish - release, .delay = start - release, .elapsed = finish - start,
        .jitter = previous ? start - previous - PERIOD_US : 0,
        .margin = absolute - finish, .miss = finish > absolute,
        .overrun = finish > release + PERIOD_US, .backlog = (start - release) / PERIOD_US,
    };
}

int skip_releases(int64_t now, int64_t release, int remaining)
{
    int64_t skip = (now - release) / PERIOD_US - MAX_BACKLOG;
    if (skip <= 0) return 0;
    return skip < remaining ? (int)skip : remaining;
}

int cpu_percent(uint64_t before, uint64_t after, int64_t duration)
{
    // Geçersiz pencereyi kırpmak yerine işaretle.
    if (duration <= 0 || after < before || after - before > (uint64_t)duration) return -1;
    return 10000 - (int)(((after - before) * 10000 + duration / 2) / duration);
}

static uint32_t mix_seed(uint32_t x)
{
    x ^= x >> 16;
    x *= 0x7feb352dU;
    x ^= x >> 15;
    x *= 0x846ca68bU;
    return x ^ (x >> 16);
}

// İki çekirdek ve karşılaştırılan senaryolar aynı zaman çizgisini kullanır.
// Sınırları mutlak zamandan üretmek atlanan çerçevelerde kaymayı engeller.
static int64_t boundary(const experiment_t *exp, int index)
{
    int shift = 0;
    if (exp->shift_ms && index > 0) {
        uint32_t bits = mix_seed(exp->seed + 0x9e3779b9U * (uint32_t)index);
        shift = (int)(bits % (2 * exp->shift_ms + 1)) - exp->shift_ms;
    }
    return exp->epoch + (int64_t)index * FRAME_US + shift * 1000;
}

load_frame_t frame_at(const experiment_t *exp, int64_t at)
{
    int i = at > exp->epoch ? (int)((at - exp->epoch) / FRAME_US) : 0;
    if (i > 0 && at < boundary(exp, i)) --i;
    else if (at >= boundary(exp, i + 1)) ++i;
    return (load_frame_t){i, boundary(exp, i), boundary(exp, i+1)};
}

int load_percent(const experiment_t *exp, int core, int64_t at)
{
    if (at < exp->epoch) return 0;
    return frame_duty(exp, core, frame_at(exp, at));
}

int frame_duty(const experiment_t *exp, int core, load_frame_t interval)
{
    int level = exp->level[core];
    int64_t elapsed = interval.start - exp->epoch;
    int frame = interval.index;
    int phase = elapsed / (PROFILE_MS * 1000);
    int value = level;
    switch (exp->mode[core]) {
    case RAMP: value = level * (phase % 11) / 10; break;
    case STEP: value = (phase / 4) % 2 ? level : level / 4; break;
    case BURST: value = frame % 50 < 5 ? level : level / 5; break;
    case RANDOM_LOAD:
        value = mix_seed(exp->seed ^ (uint32_t)phase ^ ((uint32_t)core << 31)) % (level + 1);
        break;
    case PERIODIC: value = level * (5 - __builtin_abs(phase % 10 - 5)) / 5; break;
    default: break;
    }
    // Doygunlukta idle görevine ek çalışma fırsatı bırak.
    if ((frame + 1) % GUARD_FRAMES == 0 && value > 70) value = 70;
    return value;
}

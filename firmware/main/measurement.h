#pragma once
#include <stdint.h>
#include <stdbool.h>
#include "project_config.h"

typedef enum { CONSTANT, RAMP, STEP, BURST, RANDOM_LOAD, PERIODIC, MODE_COUNT } profile_t;
typedef struct {
    char id[33];
    int scenario, seconds, warmup, level[2], mode[2];
    uint32_t seed;
    int shift_ms, monitor;
    int64_t epoch;
} experiment_t;

typedef struct {
    int index;
    int64_t start, end;
} load_frame_t;

load_frame_t frame_at(const experiment_t *exp, int64_t at);
int frame_duty(const experiment_t *exp, int core, load_frame_t frame);

typedef struct {
    int64_t release, start, finish, absolute, response, delay, elapsed, jitter, margin;
    int miss, overrun, backlog;
} timing_t;

typedef struct {
    int64_t begin[2], end[2];
    int usage[2]; // yüzde değerinin 100 katı
    int overhead, valid;
} cpu_window_t;

typedef struct {
    int sample, lost, drops;
    bool terminal;
    timing_t time;
    cpu_window_t cpu;
    int64_t available;
} record_t;

timing_t measure(int64_t release, int64_t start, int64_t finish, int64_t previous);
int load_percent(const experiment_t *exp, int core, int64_t at);
int cpu_percent(uint64_t before, uint64_t after, int64_t duration);
int skip_releases(int64_t now, int64_t release, int remaining);

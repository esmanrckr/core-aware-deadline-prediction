#pragma once
#include "measurement.h"
typedef struct {
    int64_t begin[2], end[2];
    uint64_t idle[2];
} cpu_total_t;

void monitor_init(void);
void start_monitor(const experiment_t *exp);
void runtime_monitor(void *arg);
cpu_window_t window_for_release(int64_t release);
cpu_total_t monitor_total(void);

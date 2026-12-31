#pragma once
#include "measurement.h"
typedef struct { uint32_t iterations; int measured_us; } calibration_t;
void target_init(void);
void target_task(void *arg);
calibration_t wait_calibration(void);
void start_target(const experiment_t *exp);

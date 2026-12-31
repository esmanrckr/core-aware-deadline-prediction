#pragma once
#include "measurement.h"

void experiment_manager(void *arg);
bool current_experiment(experiment_t *out);
void wait_until_us(int64_t when);

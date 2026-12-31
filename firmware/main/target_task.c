#include "target_task.h"
#include "experiment_manager.h"
#include "runtime_monitor.h"
#include "logger.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/queue.h"

static QueueHandle_t commands, calibration;
static volatile uint32_t sink;

void target_init(void)
{
    commands = xQueueCreate(1, sizeof(experiment_t));
    calibration = xQueueCreate(1, sizeof(calibration_t));
    if (!commands || !calibration) abort();
}

static __attribute__((noinline)) void compute(uint32_t count)
{
    uint32_t state = sink + 1;
    for (uint32_t i = 0; i < count; i++) {
        state ^= state << 13;
        state ^= state >> 17;
        state ^= state << 5;
        state += i;
    }
    sink = state;
}

static calibration_t calibrate(void)
{
    calibration_t result = {.iterations = 10000};
    for (int pass = 0; pass < 6; ++pass) {
        int64_t start = esp_timer_get_time();
        compute(result.iterations);
        result.measured_us = esp_timer_get_time() - start;
        if (result.measured_us <= 0) abort();
        if (pass < 5) {
            result.iterations = (uint64_t)result.iterations * NOMINAL_US / result.measured_us;
        }
        vTaskDelay(pdMS_TO_TICKS(5));
    }
    return result;
}

calibration_t wait_calibration(void)
{
    calibration_t result;
    xQueueReceive(calibration, &result, portMAX_DELAY);
    return result;
}

void start_target(const experiment_t *exp)
{
    if (!xQueueSend(commands, exp, 0)) abort();
}

static void run(const experiment_t *exp, uint32_t iterations)
{
    int64_t first = exp->epoch + exp->warmup * 1000000LL;
    int count = (int)(exp->seconds * 1000000LL / PERIOD_US);
    int64_t previous = 0;
    record_t r = {0};
    while (r.sample < count && current_experiment(NULL)) {
        int64_t release = first + (int64_t)r.sample * PERIOD_US;
        // Isınma süresinde de STOP komutuna yanıt ver.
        while (release - esp_timer_get_time() > PERIOD_US && current_experiment(NULL)) {
            vTaskDelay(pdMS_TO_TICKS(10));
        }
        if (!current_experiment(NULL)) break;
        wait_until_us(release);
        if (!current_experiment(NULL)) break;
        int skip = skip_releases(esp_timer_get_time(), release, count - r.sample);
        r.sample += skip;
        r.lost += skip;
        if (r.sample == count) break;
        release += (int64_t)skip * PERIOD_US;

        int64_t start = esp_timer_get_time();
        compute(iterations);
        int64_t finish = esp_timer_get_time();
        r.time = measure(release, start, finish, previous);
        previous = start;
        if (exp->monitor) r.cpu = window_for_release(release);
        r.available = esp_timer_get_time();
        if (!submit_record(&r)) ++r.drops;
        ++r.sample;
    }
    finish_records(&r);
}

void target_task(void *arg)
{
    if (xPortGetCoreID() != 0) abort();
    calibration_t result = calibrate();
    xQueueSend(calibration, &result, portMAX_DELAY);
    experiment_t exp;
    while (xQueueReceive(commands, &exp, portMAX_DELAY)) run(&exp, result.iterations);
}

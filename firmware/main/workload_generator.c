#include "workload_generator.h"
#include "experiment_manager.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

void workload_generator(void *arg)
{
    int core = (int)(intptr_t)arg;
    if (xPortGetCoreID() != core) abort();
    volatile uint32_t state = core + 1;
    while (true) {
        experiment_t exp;
        if (!current_experiment(&exp)) {
            vTaskDelay(pdMS_TO_TICKS(CONTROL_MS));
            continue;
        }
        int64_t now = esp_timer_get_time();
        if (now < exp.epoch) {
            wait_until_us(exp.epoch);
            continue;
        }
        load_frame_t frame = frame_at(&exp, now);
        int duty = frame_duty(&exp, core, frame);
        int64_t until = frame.start + (frame.end - frame.start) * duty / 100;
        while (esp_timer_get_time() < until) {
            for (int i = 0; i < 64; ++i) state = state * 1664525u + 1013904223u;
        }
        // Mutlak çerçeve başlangıcı, gecikmeler sonraki çerçeveye eklenmez.
        wait_until_us(frame.end);
    }
}

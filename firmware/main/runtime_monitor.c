#include "runtime_monitor.h"
#include "experiment_manager.h"
#include "esp_timer.h"
#include "esp_ipc.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/queue.h"
#include "freertos/idf_additions.h"

_Static_assert(sizeof(configRUN_TIME_COUNTER_TYPE) == 8, "Enable 64 bit runtime stats");
#ifndef CONFIG_FREERTOS_RUN_TIME_STATS_USING_ESP_TIMER
#error "Runtime stats must use ESP timer"
#endif

typedef struct { uint64_t idle; int64_t time; } snapshot_t;
typedef struct { int64_t release; cpu_window_t window; } slot_t;
static portMUX_TYPE lock = portMUX_INITIALIZER_UNLOCKED;
static slot_t slots[WINDOW_SLOTS];
static QueueHandle_t commands, totals;

void monitor_init(void)
{
    commands = xQueueCreate(1, sizeof(experiment_t));
    totals = xQueueCreate(1, sizeof(cpu_total_t));
    if (!commands || !totals) abort();
}

void start_monitor(const experiment_t *exp)
{
    if (exp->monitor && !xQueueSend(commands, exp, 0)) abort();
}

// Yalnız logger ölçüm bittikten sonra bekler. Hedef görevin yolu bloklanmaz.
cpu_total_t monitor_total(void)
{
    cpu_total_t total;
    xQueueReceive(totals, &total, portMAX_DELAY);
    return total;
}

static slot_t *slot_for(int64_t release)
{
    return &slots[(release / PERIOD_US) % WINDOW_SLOTS];
}

cpu_window_t window_for_release(int64_t release)
{
    slot_t *slot = slot_for(release);
    portENTER_CRITICAL(&lock);
    slot_t copy = *slot;
    portEXIT_CRITICAL(&lock);
    return copy.release == release ? copy.window : (cpu_window_t){0};
}

// Idle sayacı bağlam değişiminde güncellenir. Her çekirdeği kendi üzerinde oku.
static void sample_local(void *arg)
{
    snapshot_t *sample = arg;
    sample->idle = ulTaskGetIdleRunTimeCounterForCore(xPortGetCoreID());
    sample->time = esp_timer_get_time();
}

static cpu_total_t track(const experiment_t *exp)
{
    const int64_t first = exp->epoch + exp->warmup * 1000000LL;
    const int count = exp->seconds * 1000000LL / PERIOD_US;
    snapshot_t previous[2] = {0}, baseline[2] = {0};
    cpu_total_t total = {0};

    // -1 ilk özellik penceresini açar. count yalnız oturum ortalamasını kapatır.
    for (int i = -1; i <= count; ++i) {
        int64_t release = first + (int64_t)i * PERIOD_US;
        int64_t at = release - SAMPLE_LEAD_US;
        while (at - esp_timer_get_time() > PERIOD_US) {
            if (!current_experiment(NULL)) return total;
            vTaskDelay(pdMS_TO_TICKS(10));
        }
        wait_until_us(at);
        if (!current_experiment(NULL)) return total;
        int64_t started = esp_timer_get_time();
        snapshot_t now[2];
        ESP_ERROR_CHECK(esp_ipc_call_blocking(0, sample_local, &now[0]));
        sample_local(&now[1]);
        cpu_window_t w = {.valid = i >= 0};
        for (int c = 0; c < 2; ++c) {
            if (i == 0) baseline[c] = now[c];
            if (i == count) {
                total.begin[c] = baseline[c].time;
                total.end[c] = now[c].time;
                total.idle[c] = now[c].idle - baseline[c].idle;
            }
            if (i >= 0 && i < count) {
                w.begin[c] = previous[c].time;
                w.end[c] = now[c].time;
                w.usage[c] = cpu_percent(previous[c].idle, now[c].idle, w.end[c]-w.begin[c]);
                if (w.usage[c] < 0 || w.end[c] > release || w.begin[c] > release-PERIOD_US)
                    w.valid = 0;
            }
            previous[c] = now[c];
        }
        if (i >= 0 && i < count) {
            slot_t *slot = slot_for(release);
            w.overhead = esp_timer_get_time() - started;
            portENTER_CRITICAL(&lock);
            *slot = (slot_t){release, w};
            portEXIT_CRITICAL(&lock);
        }
    }
    return total;
}

void runtime_monitor(void *arg)
{
    if (xPortGetCoreID() != 1) abort();
    experiment_t exp;
    while (xQueueReceive(commands, &exp, portMAX_DELAY)) {
        cpu_total_t total = track(&exp);
        xQueueSend(totals, &total, portMAX_DELAY);
    }
}

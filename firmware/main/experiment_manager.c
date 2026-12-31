#include "experiment_manager.h"
#include "target_task.h"
#include "runtime_monitor.h"
#include "logger.h"
#include "esp_timer.h"
#include "esp_app_desc.h"
#include "esp_rom_crc.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include <stdio.h>
#include <string.h>

static portMUX_TYPE lock = portMUX_INITIALIZER_UNLOCKED;
static experiment_t session;
static bool active;

bool current_experiment(experiment_t *out)
{
    portENTER_CRITICAL(&lock);
    bool running = active;
    if (out && running) *out = session;
    portEXIT_CRITICAL(&lock);
    return running;
}

static void publish(const experiment_t *exp)
{
    portENTER_CRITICAL(&lock);
    if (exp) session = *exp;
    active = exp != NULL;
    portEXIT_CRITICAL(&lock);
}

void wait_until_us(int64_t when)
{
    int64_t left;
    while ((left = when - esp_timer_get_time()) > 0) {
        vTaskDelay((left + 999) / 1000);
    }
}

static bool parse_start(const char *line, experiment_t *e)
{
    char extra;
    unsigned long seed;
    int fields = sscanf(line, "START %32[0-9a-f] %3d %5d %4d %3d %3d %2d %2d %10lu %2d %2d %c",
        e->id, &e->scenario, &e->seconds, &e->warmup, &e->level[0], &e->level[1],
        &e->mode[0], &e->mode[1], &seed, &e->shift_ms, &e->monitor, &extra);
    if (fields != 11 || e->shift_ms < 0 || e->shift_ms > MAX_SHIFT_MS ||
        (e->monitor != 0 && e->monitor != 1) ||
        strlen(e->id) != 32 || e->scenario < 0 || e->scenario > 12 ||
        e->seconds < 1 || e->seconds > MAX_SECONDS || e->warmup < 1 || e->warmup > 120) return false;
    e->seed = seed;
    for (int c = 0; c < 2; ++c) {
        if (e->mode[c] < 0 || e->mode[c] >= MODE_COUNT ||
            e->level[c] < 0 || e->level[c] > MAX_LOAD) return false;
    }
    return true;
}

void experiment_manager(void *arg)
{
    if (xPortGetCoreID() != 1) abort();
    transport_init();
    calibration_t cal = wait_calibration();
    bool busy = false;
    char line[128], byte;
    size_t length = 0;
    bool overflow = false;
    while (true) {
        if (busy && logger_finished()) {
            publish(NULL);
            busy = false;
        }
        if (receive_byte(&byte) != 1 || byte == '\r') continue;
        if (byte != '\n') {
            if (length < sizeof(line) - 1) line[length++] = byte;
            else overflow = true;
            continue;
        }
        line[length] = 0;
        length = 0;
        if (overflow) {
            overflow = false;
            transmit("#ERROR,length\n");
            continue;
        }
        if (strcmp(line, "STOP") == 0) {
            publish(NULL);
            continue;
        }
        if (busy) {
            transmit("#BUSY\n");
            continue;
        }
        if (strcmp(line, "PING") == 0) {
            transmit("#READY,2\n");
            continue;
        }
        experiment_t exp = {0};
        if (!parse_start(line, &exp)) {
            transmit("#ERROR,command\n");
            continue;
        }
        exp.epoch = esp_timer_get_time() + START_LEAD_MS * 1000;
        char begin[256];
        const esp_app_desc_t *app = esp_app_get_description();
        uint32_t crc = esp_rom_crc32_le(0, (const uint8_t *)line, strlen(line));
        snprintf(begin, sizeof(begin), "#BEGIN,%s,S%02d,%d,%d,%lu,%d,%lld,%s,%s,%d,%d,%d,%08lx,%02x%02x%02x%02x,%d,%d\n",
            exp.id, exp.scenario, PERIOD_US, DEADLINE_US, (unsigned long)cal.iterations,
            cal.measured_us, exp.epoch, app->version, app->idf_ver, FRAME_US, MONITOR_MS, exp.monitor,
            (unsigned long)crc, app->app_elf_sha256[0], app->app_elf_sha256[1],
            app->app_elf_sha256[2], app->app_elf_sha256[3], exp.shift_ms, SAMPLE_LEAD_US);
        if (!transmit(begin)) continue;
        busy = true;
        publish(&exp);
        start_monitor(&exp);
        start_records(&exp);
        start_target(&exp);
    }
}

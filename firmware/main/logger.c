#include "logger.h"
#include "runtime_monitor.h"
#include "esp_rom_crc.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/queue.h"
#include <stdio.h>
#include <string.h>

#if CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG
#include "driver/usb_serial_jtag.h"
#include "driver/usb_serial_jtag_vfs.h"
#elif CONFIG_ESP_CONSOLE_UART_DEFAULT
#include "driver/uart.h"
#include "driver/uart_vfs.h"
#else
#error "Use USB Serial/JTAG or default UART0"
#endif

static QueueHandle_t records, sessions, done;
static const char header[] =
    "session_id,scenario_id,sample_id,task_id,"
    "core_id,release_time_us,start_time_us,finish_time_us,"
    "deadline_us,absolute_deadline_us,response_time_us,start_delay_us,"
    "execution_elapsed_us,jitter_us,deadline_margin_us,cpu0_usage_percent,"
    "cpu1_usage_percent,total_cpu_usage_percent,core_load_difference_percent,cpu_measurement_start_us,"
    "cpu_measurement_end_us,feature_available_time_us,deadline_miss,overrun,"
    "period_us,backlog,lost_releases,queue_drops,"
    "cpu1_measurement_start_us,cpu1_measurement_end_us,cpu_valid,monitor_elapsed_us,"
    "load0_command_percent,load1_command_percent,crc32\n";

void transport_init(void)
{
#if CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG
    usb_serial_jtag_driver_config_t config = {.tx_buffer_size = 4096, .rx_buffer_size = 512};
    ESP_ERROR_CHECK(usb_serial_jtag_driver_install(&config));
    usb_serial_jtag_vfs_use_driver();
#else
    ESP_ERROR_CHECK(uart_driver_install(UART_NUM_0, 512, 4096, 0, NULL, 0));
    uart_vfs_dev_use_driver(UART_NUM_0);
#endif
}

int receive_byte(char *byte)
{
#if CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG
    return usb_serial_jtag_read_bytes(byte, 1, pdMS_TO_TICKS(CONTROL_MS));
#else
    return uart_read_bytes(UART_NUM_0, byte, 1, pdMS_TO_TICKS(CONTROL_MS));
#endif
}

bool transmit(const char *line)
{
    int length = strlen(line);
#if CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG
    return usb_serial_jtag_write_bytes(line, length, pdMS_TO_TICKS(50)) == length;
#else
    return uart_write_bytes(UART_NUM_0, line, length) == length;
#endif
}

void logger_init(void)
{
    records = xQueueCreate(QUEUE_DEPTH, sizeof(record_t));
    sessions = xQueueCreate(1, sizeof(experiment_t));
    done = xQueueCreate(1, sizeof(int));
    if (!records || !sessions || !done) abort();
}

void start_records(const experiment_t *exp)
{
    if (!xQueueSend(sessions, exp, 0)) abort();
}

bool submit_record(const record_t *record)
{
    return xQueueSend(records, record, 0) == pdTRUE;
}

void finish_records(record_t *final)
{
    final->terminal = true;
    xQueueSend(records, final, portMAX_DELAY);
}

bool logger_finished(void)
{
    int ack;
    return xQueueReceive(done, &ack, 0) == pdTRUE;
}

static bool send_record(const experiment_t *exp, const record_t *r)
{
    const timing_t *t = &r->time;
    const cpu_window_t *w = &r->cpu;
    int c0 = w->valid ? w->usage[0] : -100;
    int c1 = w->valid ? w->usage[1] : -100;
    char line[512];
    int n = snprintf(line, sizeof(line),
        "%s,S%02d,%d,target,0,%lld,%lld,%lld,%d,%lld,%lld,%lld,%lld,%lld,%lld,"
        "%.2f,%.2f,%.3f,%.2f,%lld,%lld,%lld,%d,%d,%d,%d,%d,%d,%lld,%lld,%d,%d,%d,%d",
        exp->id, exp->scenario, r->sample, t->release, t->start, t->finish, DEADLINE_US,
        t->absolute, t->response, t->delay, t->elapsed, t->jitter, t->margin,
        c0 / 100.0, c1 / 100.0, (c0 + c1) / 200.0, w->valid ? abs(c0 - c1) / 100.0 : -1.0,
        w->begin[0], w->end[0], r->available, t->miss, t->overrun, PERIOD_US,
        t->backlog, r->lost, r->drops, w->begin[1], w->end[1], w->valid, w->overhead,
        load_percent(exp, 0, t->release), load_percent(exp, 1, t->release));
    if (n <= 0 || n + 11 > sizeof(line)) return false;
    uint32_t crc = esp_rom_crc32_le(0, (const uint8_t *)line, n);
    snprintf(line + n, sizeof(line) - n, ",%08lx\n", (unsigned long)crc);
    return transmit(line);
}

void logger_task(void *arg)
{
    if (xPortGetCoreID() != 1) abort();
    experiment_t exp;
    while (xQueueReceive(sessions, &exp, portMAX_DELAY)) {
        int errors = !transmit(header);
        record_t r;
        while (xQueueReceive(records, &r, portMAX_DELAY)) {
            if (r.terminal) break;
            if (!send_record(&exp, &r)) ++errors;
        }
        cpu_total_t cpu = exp.monitor ? monitor_total() : (cpu_total_t){0};
        char end[256];
        int n = snprintf(end, sizeof(end), "#END,%s,%d,%d,%d,%d,%lld,%lld,%llu,%lld,%lld,%llu",
            exp.id, r.sample, r.lost, r.drops, errors,
            cpu.begin[0], cpu.end[0], cpu.idle[0], cpu.begin[1], cpu.end[1], cpu.idle[1]);
        if (n <= 0 || n + 11 > sizeof(end)) abort();
        uint32_t crc = esp_rom_crc32_le(0, (const uint8_t *)end, n);
        snprintf(end+n, sizeof(end)-n, ",%08lx\n", (unsigned long)crc);
        transmit(end);
        xQueueSend(done, &errors, portMAX_DELAY);
    }
}

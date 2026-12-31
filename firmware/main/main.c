#include "project_config.h"
#include "experiment_manager.h"
#include "target_task.h"
#include "workload_generator.h"
#include "runtime_monitor.h"
#include "logger.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

_Static_assert(configNUMBER_OF_CORES == 2 && configTICK_RATE_HZ == 1000, "Check sdkconfig");

static void launch(TaskFunction_t task, const char *name, int stack, int priority, int core)
{
    if (xTaskCreatePinnedToCore(task, name, stack, (void *)(intptr_t)core,
                                priority, NULL, core) != pdPASS) abort();
}

void app_main(void)
{
    target_init();
    monitor_init();
    logger_init();
    launch(target_task, "target", TARGET_STACK, TARGET_PRIORITY, 0);
    launch(workload_generator, "load0", LOAD_STACK, LOAD_PRIORITY, 0);
    launch(workload_generator, "load1", LOAD_STACK, LOAD_PRIORITY, 1);
    launch(runtime_monitor, "monitor", MONITOR_STACK, MONITOR_PRIORITY, 1);
    launch(logger_task, "logger", LOGGER_STACK, LOGGER_PRIORITY, 1);
    launch(experiment_manager, "manager", CONTROL_STACK, CONTROL_PRIORITY, 1);
}

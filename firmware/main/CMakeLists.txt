idf_component_register(
    SRCS "main.c" "target_task.c" "runtime_monitor.c" "workload_generator.c"
         "logger.c" "experiment_manager.c" "measurement.c"
    INCLUDE_DIRS "."
    PRIV_REQUIRES esp_timer esp_driver_uart esp_driver_usb_serial_jtag esp_app_format vfs
)

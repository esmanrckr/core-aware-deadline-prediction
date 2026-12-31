#pragma once

#define PERIOD_US          50000
#define DEADLINE_US        25000
#define NOMINAL_US          5000
#define MONITOR_MS   (PERIOD_US / 1000)
#define SAMPLE_LEAD_US      2000
#define WINDOW_SLOTS           8
#define MAX_SHIFT_MS           9
#define FRAME_US           40000
#define MAX_LOAD              90
#define PROFILE_MS          1000
#define GUARD_FRAMES          25
#define START_LEAD_MS        150
#define CONTROL_MS             5
#define QUEUE_DEPTH           64
#define MAX_SECONDS         3600
#define MAX_BACKLOG            1
_Static_assert(PERIOD_US % 1000 == 0 && SAMPLE_LEAD_US < PERIOD_US, "Invalid monitor timing");
_Static_assert(2 * MAX_SHIFT_MS * 1000 < FRAME_US, "Frame boundaries must stay ordered");

// ESP-IDF yığın boyutları bayt cinsindendir.
#define TARGET_PRIORITY        5
#define LOAD_PRIORITY          7
#define CONTROL_PRIORITY       9
#define MONITOR_PRIORITY      10
#define LOGGER_PRIORITY        6
#define TARGET_STACK        4096
#define LOAD_STACK          3072
#define MONITOR_STACK       4096
#define CONTROL_STACK       6144
#define LOGGER_STACK        6144

_Static_assert(DEADLINE_US > 0 && PERIOD_US >= DEADLINE_US && NOMINAL_US > 0,
               "Invalid timing configuration");
_Static_assert(LOAD_PRIORITY > TARGET_PRIORITY && MONITOR_PRIORITY > LOAD_PRIORITY,
               "Invalid task priorities");

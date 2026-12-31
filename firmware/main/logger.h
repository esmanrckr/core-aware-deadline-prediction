#pragma once
#include "measurement.h"
void logger_init(void);
void logger_task(void *arg);
void transport_init(void);
int receive_byte(char *byte);
bool transmit(const char *line);
bool submit_record(const record_t *record);
void finish_records(record_t *final);
bool logger_finished(void);
void start_records(const experiment_t *exp);

/** @file One isolated, synchronous x64 PE process at a time. */
#ifndef PROC_USER_H
#define PROC_USER_H
#include <kernel/types.h>
#include <arch/x86_64/idt.h>
typedef struct { uint64_t launched, completed; int last_exit; bool active; char last_path[80]; } user_stats_t;
void user_runtime_init(void);
int user_run(const char *path);
const char *user_output(void);
user_stats_t user_stats(void);
bool user_interrupt(interrupt_frame_t *frame);
void user_selftest(void);
#endif

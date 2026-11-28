/* Linux x86_64 backend and entry point for nm_cpuinfo.
 * Build: gcc -O2 -Wall -Wextra -Werror native/cpu/nm_cpuinfo_core.c native/cpu/nm_cpuinfo_linux.c -lpthread -o bin/nm_cpuinfo
 */
#define _GNU_SOURCE
#include <cpuid.h>
#include <pthread.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include "nm_cpuinfo.h"

static void l_cpuid(void *ctx, uint32_t leaf, uint32_t sub, nm_regs *r) {
    (void)ctx;
    __cpuid_count(leaf, sub, r->a, r->b, r->c, r->d);
}

static int l_xgetbv(void *ctx, uint32_t index, uint64_t *out) {
    uint32_t eax, edx;
    (void)ctx;
    __asm__ __volatile__("xgetbv" : "=a"(eax), "=d"(edx) : "c"(index));
    *out = ((uint64_t)edx << 32) | eax;
    return 0;
}

static int l_groups(void *ctx, nm_group *out, int max) {
    cpu_set_t set;
    int total_groups = 0;
    (void)ctx;
    if (max <= 0) return -1;
    CPU_ZERO(&set);
    if (sched_getaffinity(0, sizeof(set), &set) != 0) return -1;

    /* Group logical CPUs into 64-bit chunks matching the Windows group model. */
    int nproc = (int)sysconf(_SC_NPROCESSORS_ONLN);
    if (nproc <= 0) nproc = CPU_SETSIZE;
    if (nproc > NM_MAX_LP) nproc = NM_MAX_LP;

    int max_group = (nproc + 63) / 64;
    for (int g = 0; g < max_group; g++) {
        uint64_t mask = 0;
        uint8_t active = 0;
        for (int b = 0; b < 64; b++) {
            int cpu = g * 64 + b;
            if (cpu < nproc && CPU_ISSET(cpu, &set)) {
                mask |= (1ull << b);
                active++;
            }
        }
        if (active > 0) {
            if (total_groups < max) {
                out[total_groups].group = (uint16_t)g;
                out[total_groups].active = active;
                out[total_groups].mask = mask;
            }
            total_groups++;
        }
    }
    return total_groups > 0 ? total_groups : -1;
}

static int l_get_aff(void *ctx, nm_affinity *out) {
    cpu_set_t set;
    (void)ctx;
    CPU_ZERO(&set);
    if (pthread_getaffinity_np(pthread_self(), sizeof(set), &set) != 0) return -1;
    for (int g = 0; g < NM_MAX_GROUPS; g++) {
        uint64_t mask = 0;
        for (int b = 0; b < 64; b++) {
            if (CPU_ISSET(g * 64 + b, &set)) mask |= (1ull << b);
        }
        if (mask != 0) {
            out->group = (uint16_t)g;
            out->mask = mask;
            return 0;
        }
    }
    return -1;
}

static int l_set_aff(void *ctx, const nm_affinity *a) {
    cpu_set_t set;
    (void)ctx;
    CPU_ZERO(&set);
    for (int b = 0; b < 64; b++) {
        if (a->mask & (1ull << b)) {
            int cpu = (int)a->group * 64 + b;
            if (cpu < CPU_SETSIZE) CPU_SET(cpu, &set);
        }
    }
    if (pthread_setaffinity_np(pthread_self(), sizeof(set), &set) != 0) return -1;
    sched_yield();
    return 0;
}

static int l_where(void *ctx, nm_affinity *out) {
    int cpu = sched_getcpu();
    (void)ctx;
    if (cpu < 0) return -1;
    out->group = (uint16_t)(cpu / 64);
    out->mask = 1ull << (cpu % 64);
    return 0;
}

static uint64_t l_now(void *ctx) {
    struct timespec ts;
    (void)ctx;
    if (clock_gettime(CLOCK_MONOTONIC, &ts) != 0) return 0;
    return (uint64_t)ts.tv_sec * 1000ull + (uint64_t)(ts.tv_nsec / 1000000ull);
}

static char g_buf[NM_OUT_CAP];

int main(int argc, char **argv) {
    (void)argv;
    if (!nm_args_ok(argc)) return 2;

    nm_out out = { g_buf, sizeof(g_buf), 0, 0 };
    nm_backend b = {
        NULL,
        l_cpuid,
        l_xgetbv,
        l_groups,
        l_get_aff,
        l_set_aff,
        l_now,
        l_where
    };

    int rc = nm_collect(&b, &out, NM_DEFAULT_BUDGET_MS);
    if (rc != 0 || out.len == 0 || out.len >= out.cap) return 1;
    if (fwrite(out.buf, 1, out.len, stdout) != out.len) return 1;
    fflush(stdout);
    return 0;
}

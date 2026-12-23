#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
#include <time.h>

extern long asm_guard_calc(long val);
extern long asm_pwm_scale(long val);

#define MAX_VARS 16
#define MAX_HIST 32

typedef struct { char name[32]; long val; } Var;
typedef struct { Var vars[MAX_VARS]; int count; } State;

State mem = { .count = 0 };
State history[MAX_HIST];
int hist_len = 0;

long get_var(const char* name) {
    for (int i = 0; i < mem.count; i++)
        if (strcmp(mem.vars[i].name, name) == 0) return mem.vars[i].val;
    return 0;
}

void set_var(const char* name, long val) {
    for (int i = 0; i < mem.count; i++) {
        if (strcmp(mem.vars[i].name, name) == 0) { mem.vars[i].val = val; return; }
    }
    strncpy(mem.vars[mem.count].name, name, 31);
    mem.vars[mem.count].val = val;
    mem.count++;
}

long resolve_atom(const char* tok) {
    while (*tok == ' ') tok++;
    char buf[32] = {0};
    strncpy(buf, tok, 31);
    char* end = buf + strlen(buf) - 1;
    while (end > buf && (*end == ' ' || *end == '\r' || *end == '\n')) *end-- = '\0';
    if (isdigit(buf[0]) || (buf[0] == '-' && isdigit(buf[1]))) return atol(buf);
    return get_var(buf);
}

long eval_expr(const char* expr) {
    while (*expr == ' ') expr++;
    if (strncmp(expr, "@ext.", 5) == 0) {
        const char* fn = expr + 5;
        const char* p1 = strchr(fn, '(');
        const char* p2 = strchr(fn, ')');
        if (p1 && p2 && p2 > p1) {
            char fname[32] = {0}, arg[32] = {0};
            strncpy(fname, fn, p1 - fn);
            strncpy(arg, p1 + 1, p2 - p1 - 1);
            long v = resolve_atom(arg);
            if (strcmp(fname, "asm_guard") == 0 || strcmp(fname, "asm_guard_calc") == 0) {
                long r = asm_guard_calc(v);
                printf("🔌 [ASM x86_64] asm_guard_calc(RDI=%ld) -> RAX=%ld\n", v, r);
                return r;
            }
            if (strcmp(fname, "asm_pwm") == 0 || strcmp(fname, "asm_pwm_scale") == 0) {
                long r = asm_pwm_scale(v);
                printf("🔌 [ASM x86_64] asm_pwm_scale(RDI=%ld) -> RAX=%ld\n", v, r);
                return r;
            }
        }
        return 0;
    }

    const char* op_pos = NULL;
    char op = 0;
    for (const char* p = expr + 1; *p; p++) {
        if (*p == '+' || *p == '-' || *p == '*') { op_pos = p; op = *p; break; }
    }
    if (op_pos) {
        char left[32] = {0};
        strncpy(left, expr, op_pos - expr);
        long a = resolve_atom(left);
        long b = resolve_atom(op_pos + 1);
        if (op == '+') return a + b;
        if (op == '-') return a - b;
        if (op == '*') return a * b;
    }
    return resolve_atom(expr);
}

void push_hist() {
    if (hist_len < MAX_HIST) history[hist_len++] = mem;
}

void rollback(int steps, long* out_ns) {
    struct timespec t0, t1;
    clock_gettime(CLOCK_MONOTONIC, &t0);
    int target = hist_len - steps;
    if (target < 0) target = 0;
    mem = history[target];
    hist_len = target;
    clock_gettime(CLOCK_MONOTONIC, &t1);
    *out_ns = (t1.tv_sec - t0.tv_sec) * 1000000000L + (t1.tv_nsec - t0.tv_nsec);
    printf("💥 [~%dd] ОТКАТ ПАМЯТИ на %d шага за %ld нс!\n", steps, steps, *out_ns);
}

int main(int argc, char** argv) {
    set_var("sensor", 80);
    set_var("alarm", 0);
    set_var("power", 15);

    const char* script_file = (argc > 1) ? argv[1] : "test_asm.c7";
    FILE* f = fopen(script_file, "r");
    if (!f) { fprintf(stderr, "Файл %s не найден!\n", script_file); return 1; }

    char lines[64][128];
    int cmd_count = 0;
    int queue_declared = -1;
    char raw[128];

    while (fgets(raw, sizeof(raw), f)) {
        char* s = raw;
        while (*s == ' ' || *s == '\t') s++;
        char* end = s + strlen(s) - 1;
        while (end >= s && (*end == '\n' || *end == '\r' || *end == ' ')) *end-- = '\0';
        if (strlen(s) == 0) continue;

        if (s[0] == '#' && strchr(s, ':')) continue; // Заголовок #1-N:
        if (s[0] == '#' && strchr(s, ',')) {
            int commas = 0;
            for (char* p = s; *p; p++) if (*p == ',') commas++;
            queue_declared = commas + 1;
            continue;
        }
        snprintf(lines[cmd_count++], 128, "%s", s);
    }
    fclose(f);

    if (queue_declared != -1 && queue_declared != cmd_count) {
        fprintf(stderr, "QueueMismatchError: в блоке %d команд, а в очереди # указано %d!\n", cmd_count, queue_declared);
        return 2;
    }

    long last_rb_ns = 0;
    for (int i = 0; i < cmd_count; i++) {
        const char* line = lines[i];
        while (1) {
            if (line[0] == '&' && strchr(line, ':')) {
                line = strchr(line, ':') + 1;
                while (*line == ' ') line++;
                continue;
            }
            if ((line[0] == '>' || line[0] == '<') && strchr(line, ':')) {
                line = strchr(line, ':') + 1;
                while (*line == ' ') line++;
                continue;
            }
            break;
        }

        if (line[0] == '~') {
            rollback(atoi(line + 1), &last_rb_ns);
            continue;
        }

        push_hist();

        if (line[0] == '^') {
            printf("🔀 [^1m] СЛИЯНИЕ завершено!\n");
            continue;
        }

        char* eq = strchr(line, '=');
        if (eq) {
            char lhs[32] = {0};
            strncpy(lhs, line, eq - line);
            char* end = lhs + strlen(lhs) - 1;
            while (end > lhs && *end == ' ') *end-- = '\0';
            long val = eval_expr(eq + 1);
            set_var(lhs, val);
            printf("📌 Шаг: %s = %ld\n", lhs, val);
        }
    }

    printf("JSON_OUT: {\"sensor\":%ld,\"alarm\":%ld,\"power\":%ld,\"pwm\":%ld,\"rollback_ns\":%ld}\n",
           get_var("sensor"), get_var("alarm"), get_var("power"), get_var("pwm"), last_rb_ns);
    return 0;
}

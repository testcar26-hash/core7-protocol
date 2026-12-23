#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <ctype.h>

#define MAX_VARS 8
#define MAX_HIST 8

typedef struct { char name[16]; int32_t val; } Var;
typedef struct { Var vars[MAX_VARS]; uint8_t count; } State;

static State mem = { .count = 0 };
static State hist[MAX_HIST];
static uint8_t hist_len = 0;

int32_t get_v(const char* n) {
    for (uint8_t i = 0; i < mem.count; i++)
        if (strcmp(mem.vars[i].name, n) == 0) return mem.vars[i].val;
    return 0;
}

void set_v(const char* n, int32_t v) {
    for (uint8_t i = 0; i < mem.count; i++)
        if (strcmp(mem.vars[i].name, n) == 0) { mem.vars[i].val = v; return; }
    if (mem.count < MAX_VARS) {
        snprintf(mem.vars[mem.count].name, 16, "%s", n);
        mem.vars[mem.count].val = v;
        mem.count++;
    }
}

void push_h(void) {
    if (hist_len < MAX_HIST) hist[hist_len++] = mem;
    else {
        for (uint8_t i = 1; i < MAX_HIST; i++) hist[i-1] = hist[i];
        hist[MAX_HIST-1] = mem;
    }
}

void rollback(uint8_t steps) {
    int16_t t = (int16_t)hist_len - (int16_t)steps;
    if (t < 0) t = 0;
    mem = hist[t];
    hist_len = (uint8_t)t;
    printf("   💥 [~%ud] Откат состояния актуатора на %u шага!\n", steps, steps);
}

int32_t atom(const char* s) {
    while (*s > 0 && *s <= 32) s++;
    char b[16] = {0};
    snprintf(b, sizeof(b), "%s", s);
    size_t l = strlen(b);
    while (l > 0 && (unsigned char)b[l-1] <= 32) b[--l] = 0;
    if (isdigit((unsigned char)b[0]) || (b[0] == '-' && isdigit((unsigned char)b[1]))) return (int32_t)atol(b);
    return get_v(b);
}

int32_t eval_e(const char* e) {
    while (*e > 0 && *e <= 32) e++;
    if (strncmp(e, "@ext.", 5) == 0) {
        const char* fn = e + 5;
        const char* p1 = strchr(fn, '(');
        const char* p2 = strchr(fn, ')');
        if (p1 && p2 && p2 > p1) {
            char name[20] = {0}, arg[16] = {0};
            size_t fn_l = (size_t)(p1 - fn);
            size_t ar_l = (size_t)(p2 - p1 - 1);
            memcpy(name, fn, fn_l > 19 ? 19 : fn_l);
            memcpy(arg, p1 + 1, ar_l > 15 ? 15 : ar_l);
            int32_t v = atom(arg);
            if (strcmp(name, "set_thrust") == 0) { printf("   🚁 [GPIO ESC] Тяга моторов дрона = %d%%\n", v + 15); return v + 15; }
            if (strcmp(name, "set_rpm") == 0)    { printf("   ⚙️ [PLC PWM] Обороты шпинделя = %d RPM\n", v * 20); return v * 20; }
            if (strcmp(name, "tx_lora") == 0)    { printf("   📡 [LoRa TX] Маяк отправлен (заряд=%d%%)\n", v); return 1; }
        }
        return 0;
    }
    const char* op = NULL;
    for (const char* p = e + 1; *p; p++) if (*p == '+' || *p == '-' || *p == '*') { op = p; break; }
    if (op) {
        char lhs[16] = {0};
        size_t l_len = (size_t)(op - e);
        memcpy(lhs, e, l_len > 15 ? 15 : l_len);
        int32_t a = atom(lhs), b = atom(op + 1);
        if (*op == '+') return a + b;
        if (*op == '-') return a - b;
        if (*op == '*') return a * b;
    }
    return atom(e);
}

int main(int argc, char** argv) {
    if (argc < 2) return 1;
    set_v("tilt", 10); set_v("stall", 0);
    set_v("temp", 55); set_v("alarm", 0);
    set_v("bat", 85);  set_v("tx_ok", 0);

    FILE* f = fopen(argv[1], "r");
    if (!f) return 2;
    char lines[24][96];
    uint8_t n = 0;
    char raw[96];
    size_t bytes = 0;
    while (fgets(raw, sizeof(raw), f)) {
        bytes += strlen(raw);
        char* s = raw;
        while (*s > 0 && *s <= 32) s++;
        size_t l = strlen(s);
        while (l > 0 && (unsigned char)s[l-1] <= 32) s[--l] = 0;
        if (!l || s[0] == '#') continue;
        if (n < 24) snprintf(lines[n++], 96, "%s", s);
    }
    fclose(f);

    for (uint8_t i = 0; i < n; i++) {
        const char* l = lines[i];
        while ((*l == '&' || *l == '>' || *l == '<') && strchr(l, ':')) {
            l = strchr(l, ':') + 1;
            while (*l > 0 && *l <= 32) l++;
        }
        if (l[0] == '~') { rollback((uint8_t)atoi(l + 1)); continue; }
        push_h();
        if (l[0] == '^') { printf("   ✅ [^1m] Состояние зафиксировано (пакет %zu байт)\n", bytes); continue; }
        const char* eq = strchr(l, '=');
        if (eq) {
            char lhs[16] = {0};
            size_t ll = (size_t)(eq - l);
            while (ll > 0 && (unsigned char)l[ll-1] <= 32) ll--;
            memcpy(lhs, l, ll > 15 ? 15 : ll);
            int32_t r = eval_e(eq + 1);
            set_v(lhs, r);
        }
    }
    return 0;
}

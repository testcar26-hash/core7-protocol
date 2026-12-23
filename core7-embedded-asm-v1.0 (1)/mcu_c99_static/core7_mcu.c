#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <ctype.h>

#define MCU_MAX_VARS 8
#define MCU_MAX_HIST 8

typedef struct {
    char name[12];
    int32_t val;
} McuVar;

typedef struct {
    McuVar vars[MCU_MAX_VARS];
    uint8_t count;
} McuState;

// Статическая память микроконтроллера (размещается в секции .bss SRAM, без malloc)
static McuState mcu_mem = { .count = 0 };
static McuState mcu_hist[MCU_MAX_HIST];
static uint8_t mcu_hist_len = 0;
static int32_t hw_pwm_pin = 0;

int32_t mcu_get(const char* name) {
    for (uint8_t i = 0; i < mcu_mem.count; i++) {
        if (strcmp(mcu_mem.vars[i].name, name) == 0) return mcu_mem.vars[i].val;
    }
    return 0;
}

void mcu_set(const char* name, int32_t val) {
    for (uint8_t i = 0; i < mcu_mem.count; i++) {
        if (strcmp(mcu_mem.vars[i].name, name) == 0) {
            mcu_mem.vars[i].val = val;
            return;
        }
    }
    if (mcu_mem.count < MCU_MAX_VARS) {
        snprintf(mcu_mem.vars[mcu_mem.count].name, 12, "%s", name);
        mcu_mem.vars[mcu_mem.count].val = val;
        mcu_mem.count++;
    }
}

void mcu_push_hist(void) {
    if (mcu_hist_len < MCU_MAX_HIST) {
        mcu_hist[mcu_hist_len++] = mcu_mem;
    } else {
        for (uint8_t i = 1; i < MCU_MAX_HIST; i++) mcu_hist[i - 1] = mcu_hist[i];
        mcu_hist[MCU_MAX_HIST - 1] = mcu_mem;
    }
}

void mcu_rollback(uint8_t steps) {
    int16_t target = (int16_t)mcu_hist_len - (int16_t)steps;
    if (target < 0) target = 0;
    mcu_mem = mcu_hist[target];
    mcu_hist_len = (uint8_t)target;
    printf("💥 [MCU ~%ud] Откат статической SRAM на %u шага!\n", steps, steps);
}

int32_t mcu_resolve_atom(const char* tok) {
    while (*tok == ' ') tok++;
    char buf[16] = {0};
    snprintf(buf, sizeof(buf), "%s", tok);
    size_t len = strlen(buf);
    while (len > 0 && (buf[len - 1] == ' ' || buf[len - 1] == '\r' || buf[len - 1] == '\n')) {
        buf[--len] = '\0';
    }
    if (isdigit((unsigned char)buf[0]) || (buf[0] == '-' && isdigit((unsigned char)buf[1]))) {
        return (int32_t)atol(buf);
    }
    return mcu_get(buf);
}

int32_t mcu_eval(const char* expr) {
    while (*expr == ' ') expr++;
    if (strncmp(expr, "@ext.", 5) == 0) {
        const char* fn = expr + 5;
        const char* p1 = strchr(fn, '(');
        const char* p2 = strchr(fn, ')');
        if (p1 && p2 && p2 > p1) {
            char fname[16] = {0}, arg[16] = {0};
            size_t fn_len = (size_t)(p1 - fn);
            if (fn_len > 15) fn_len = 15;
            memcpy(fname, fn, fn_len);

            size_t arg_len = (size_t)(p2 - p1 - 1);
            if (arg_len > 15) arg_len = 15;
            memcpy(arg, p1 + 1, arg_len);

            int32_t v = mcu_resolve_atom(arg);
            if (strcmp(fname, "set_pwm") == 0) {
                hw_pwm_pin = v * 3;
                printf("⚡ [GPIO PWM] Аппаратный пин ШИМ = %d (вход temp=%d)\n", hw_pwm_pin, v);
                return hw_pwm_pin;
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
        char left[16] = {0};
        size_t l_len = (size_t)(op_pos - expr);
        if (l_len > 15) l_len = 15;
        memcpy(left, expr, l_len);
        int32_t a = mcu_resolve_atom(left);
        int32_t b = mcu_resolve_atom(op_pos + 1);
        if (op == '+') return a + b;
        if (op == '-') return a - b;
        if (op == '*') return a * b;
    }
    return mcu_resolve_atom(expr);
}

// Безопасное игнорирование верхнеуровневой фонетики ($N|role) на слабом чипе
void mcu_strip_high_level_tags(const char* src, char* dst, size_t max_len) {
    size_t j = 0;
    for (size_t i = 0; src[i] != '\0' && j < max_len - 1; i++) {
        if (src[i] == '$') {
            while (src[i] != '\0' && src[i] != ' ' && src[i] != '"') i++;
            i--;
            continue;
        }
        dst[j++] = src[i];
    }
    dst[j] = '\0';
}

int main(int argc, char** argv) {
    size_t sram_bytes = sizeof(mcu_mem) + sizeof(mcu_hist) + sizeof(mcu_hist_len) + sizeof(hw_pwm_pin);
    printf("📟 СТАТИЧЕСКИЙ CORE-7 MCU (C99 без malloc, как для Arduino Uno / AVR)...\n");
    printf("📏 Объём статической оперативной памяти (SRAM) ядра: %zu байт (из 2048 байт на ATmega328P)!\n\n", sram_bytes);

    mcu_set("temp", 42);
    mcu_set("err", 0);

    const char* script_file = (argc > 1) ? argv[1] : "ota_firmware.c7";
    FILE* f = fopen(script_file, "r");
    if (!f) { fprintf(stderr, "Файл %s не найден!\n", script_file); return 1; }

    char lines[32][96];
    uint8_t cmd_count = 0;
    int queue_declared = -1;
    char raw[96];
    size_t ota_payload_bytes = 0;

    while (fgets(raw, sizeof(raw), f)) {
        ota_payload_bytes += strlen(raw);
        char* s = raw;
        while (*s == ' ' || *s == '\t') s++;
        size_t len = strlen(s);
        while (len > 0 && (s[len - 1] == '\n' || s[len - 1] == '\r' || s[len - 1] == ' ')) s[--len] = '\0';
        if (len == 0) continue;

        if (s[0] == '#' && strchr(s, ':')) continue;
        if (s[0] == '#' && strchr(s, ',')) {
            int commas = 0;
            for (char* p = s; *p; p++) if (*p == ',') commas++;
            queue_declared = commas + 1;
            continue;
        }
        if (cmd_count < 32) {
            snprintf(lines[cmd_count++], 96, "%s", s);
        }
    }
    fclose(f);

    if (queue_declared != -1 && queue_declared != cmd_count) {
        fprintf(stderr, "QueueMismatchError: в прошивке %u команд, а в очереди # указано %d!\n", cmd_count, queue_declared);
        return 2;
    }

    for (uint8_t i = 0; i < cmd_count; i++) {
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
            mcu_rollback((uint8_t)atoi(line + 1));
            continue;
        }

        mcu_push_hist();

        if (line[0] == '^') {
            printf("🔀 [^1m] Слияние состояний контроллера завершено!\n");
            continue;
        }

        if (strncmp(line, "log(", 4) == 0) {
            char clean_msg[64];
            mcu_strip_high_level_tags(line, clean_msg, sizeof(clean_msg));
            printf("🛡️ [Graceful Degradation] Верхний тег $2|n отброшен чипом -> %s\n", clean_msg);
            continue;
        }

        const char* eq = strchr(line, '=');
        if (eq) {
            char lhs[12] = {0};
            size_t l_len = (size_t)(eq - line);
            while (l_len > 0 && line[l_len - 1] == ' ') l_len--;
            if (l_len > 11) l_len = 11;
            memcpy(lhs, line, l_len);

            int32_t res = mcu_eval(eq + 1);
            mcu_set(lhs, res);
            printf("📌 Регистр чипа: %s = %d\n", lhs, res);
        }
    }

    printf("\n📦 Размер файла OTA-прошивки: %zu байт\n", ota_payload_bytes);
    printf("JSON_OUT: {\"temp\":%d,\"err\":%d,\"pwm\":%d,\"sram_bytes\":%zu,\"ota_bytes\":%zu}\n",
           mcu_get("temp"), mcu_get("err"), hw_pwm_pin, sram_bytes, ota_payload_bytes);
    return 0;
}

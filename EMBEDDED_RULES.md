# EMBEDDED_RULES: Core-7 для Ассемблера x86_64 и микроконтроллеров (C99 без malloc)

1. **Нулевая динамическая память:** Ядро `core7_mcu.c` размещается в статической SRAM (`1193 байта`) и подходит для 8-битных контроллеров уровня Arduino Uno (ATmega328P).
2. **Офлайн-запуск Ассемблера x86_64:** `gcc -O2 -Wall asm_x86_64/sensor_asm.s asm_x86_64/core7_asm_host.c -o core7_asm_bin && ./core7_asm_bin asm_x86_64/test_asm.c7`
3. **Офлайн-запуск микроконтроллера C99:** `gcc -std=c99 -O2 -Wall mcu_c99_static/core7_mcu.c -o core7_mcu_bin && ./core7_mcu_bin mcu_c99_static/ota_firmware.c7`
4. **Безопасная деградация (Graceful Degradation):** Верхнеуровневые фонетические теги (`$N|role`) автоматически отбрасываются чипом без сбоя прошивки.

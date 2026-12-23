# APPLIED_RULES: Core-7 для Edge AI (LoRa), JSON Tool Calling и SFT/GRPO обучения

Этот пакет содержит 3 готовых прикладных модуля с офлайн-верификацией (0 токенов API):

1. **Edge AI / LoRa / Робототехника (`edge_ai_lora/`):**
   - Статический C99-движок (`edge_runtime.c`, 0 байт `malloc`) исполняет радиопакеты по 94–111 байт.
   - Запуск: `gcc -std=c99 -O2 edge_ai_lora/edge_runtime.c -o edge_bin && ./edge_bin edge_ai_lora/sc_1.c7`

2. **Замена JSON Tool Calling с полной обратной совместимостью (`json_tool_bridge/`):**
   - Мост `JSON_IN -> Core-7 -> JSON_OUT` сжимает межагентный трафик на 83.7% (-56.9% токенов API).
   - Запуск: `python3 json_tool_bridge/core7_json_bridge.py`

3. **Конвейер для SFT / GRPO-дообучения открытых моделей 3B–8B (`sft_rl_trainer/`):**
   - Детерминированный верификатор наград (`reward = 1.0 / 0.0`) и датасет `core7_sft_rl_starter.jsonl`.
   - Запуск: `cd sft_rl_trainer && python3 grpo_reward_verifier.py`

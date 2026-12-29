#!/usr/bin/env python3
"""
Core-7 Hybrid Code Sanitizer (~7 KB, Zero External Dependencies)
1) Режет грязный код на изолированные функции-сектора через встроенный AST.
2) Прогоняет каждый сектор в песочнице &1: (0 токенов API). Здоровые функции не трогает.
3) При сбое делает откат ~1d, опционально подключает словарь комментариев или дёргает API только для сломанного куска,
   а затем проверяет патч в резервной ветке &2: перед слиянием ^1m.
"""
import ast
import os
import time
from comment_library import DEFAULT_COMMENTS_RU

SAFE_BUILTINS = {"max": max, "min": min, "round": round, "abs": abs, "len": len, "sum": sum}

class Core7CodeSanitizer:
    def __init__(self, comment_lib=None, api_key=None, model="gemini-3.5-flash-lite"):
        self.comment_lib = comment_lib
        self.api_key = api_key
        self.model = model
        self.history = []

    def _explain(self, event_key):
        if not self.comment_lib:
            return ""
        msg = self.comment_lib.get(event_key, "Обнаружена логическая аномалия в секторе.")
        return f"\n      💬 [Комментарий из библиотеки]: {msg}"

    def audit_and_heal(self, source_code, test_suite, fallbacks=None):
        fallbacks = fallbacks or {}
        tree = ast.parse(source_code)
        report = []

        for node in tree.body:
            if not isinstance(node, ast.FunctionDef):
                continue

            fn_name = node.name
            fn_src = ast.get_source_segment(source_code, node)
            t0 = time.perf_counter()

            # Шаг 1: Сохраняем снимок и проверяем сектор в песочнице &1: (0 токенов API)
            self.history.append({"sector": fn_name, "branch": "&1:"})
            env = {}
            try:
                exec(fn_src, {"__builtins__": SAFE_BUILTINS}, env)
                res = env[fn_name](*test_suite[fn_name]["args"])
                if not test_suite[fn_name]["check"](res):
                    raise ValueError("LogicInvariantError")

                us = round((time.perf_counter() - t0) * 1_000_000, 2)
                report.append({"sector": fn_name, "status": "HEALTHY (0 API tokens)", "result": res, "us": us, "note": ""})
            except Exception as err:
                err_key = str(err) if str(err) == "LogicInvariantError" else type(err).__name__
                # Откат ~1d: вырезаем битую ветку из памяти
                self.history.pop()
                note = self._explain(err_key)

                # Шаг 2: Ищем патч (из локального резерва &2: или через точечный запрос к API)
                patch_src = fallbacks.get(fn_name)
                if not patch_src and self.api_key:
                    from google import genai
                    client = genai.Client(api_key=self.api_key)
                    prompt = (
                        f"Функция упала с ошибкой `{err_key}` на входе {test_suite[fn_name]['args']}. "
                        f"Верни ТОЛЬКО исправленный код этой одной функции без markdown:\n{fn_src}"
                    )
                    resp = client.models.generate_content(model=self.model, contents=prompt)
                    patch_src = resp.text.strip().replace("```python", "").replace("```", "").strip()

                # Шаг 3: Жёсткая приёмка патча в контрольной ветке &2: перед слиянием ^1m
                if patch_src:
                    fb_env = {}
                    exec(patch_src, {"__builtins__": SAFE_BUILTINS}, fb_env)
                    healed_res = fb_env[fn_name](*test_suite[fn_name]["args"])
                    assert test_suite[fn_name]["check"](healed_res), "Патч не прошёл приёмку в ветке &2:"
                    us = round((time.perf_counter() - t0) * 1_000_000, 2)
                    note += self._explain("RollbackSuccess")
                    report.append({
                        "sector": fn_name,
                        "status": "HEALED (&1: -> ~1d -> &2: ^1m)",
                        "result": healed_res,
                        "us": us,
                        "note": note
                    })
                else:
                    us = round((time.perf_counter() - t0) * 1_000_000, 2)
                    report.append({"sector": fn_name, "status": f"ISOLATED ({err_key})", "result": None, "us": us, "note": note})

        return report

if __name__ == "__main__":
    # Пример заброшенного скрипта: 2 функции здоровы, 2 сломаны
    dirty_code = """
def calc_vat(amount, rate):
    return round(amount * rate, 2)

def format_id(uid):
    return f"USR-{uid:05d}"

def calc_unit_price(total_cost, items_count):
    return round(total_cost / items_count, 2)

def apply_discount(price, discount):
    return price - discount
"""
    suite = {
        "calc_vat": {"args": (1000, 0.2), "check": lambda r: r == 200.0},
        "format_id": {"args": (7,), "check": lambda r: r == "USR-00007"},
        "calc_unit_price": {"args": (500, 0), "check": lambda r: r == 0.0},
        "apply_discount": {"args": (1000, 1500), "check": lambda r: r >= 0},
    }
    local_patches = {
        "calc_unit_price": "def calc_unit_price(total_cost, items_count):\n    return 0.0 if items_count == 0 else round(total_cost / items_count, 2)",
        "apply_discount": "def apply_discount(price, discount):\n    return max(0, price - discount)"
    }

    size_kb = round(os.path.getsize(__file__) / 1024, 2)
    print(f"🧹 CORE-7 CODE SANITIZER (Вес движка: {size_kb} КБ | Зависимостей: 0)\n")

    print("--- РЕЖИМ 1: МОЛЧАЛИВЫЙ ХИРУРГ (Без комментариев) ---")
    s1 = Core7CodeSanitizer(comment_lib=None)
    for item in s1.audit_and_heal(dirty_code, suite, fallbacks=local_patches):
        print(f"  • {item['sector']}: {item['status']} | Итог: {item['result']} | {item['us']} мкс")

    print("\n--- РЕЖИМ 2: ПОДКЛЮЧЕНА БИБЛИОТЕКА КОММЕНТАРИЕВ (@ext.explain) ---")
    s2 = Core7CodeSanitizer(comment_lib=DEFAULT_COMMENTS_RU)
    for item in s2.audit_and_heal(dirty_code, suite, fallbacks=local_patches):
        print(f"  • {item['sector']}: {item['status']} | Итог: {item['result']}{item['note']}")

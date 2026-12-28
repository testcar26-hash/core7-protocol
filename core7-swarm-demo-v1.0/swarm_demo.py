#!/usr/bin/env python3
"""
Core-7 Visual Swarm & Branch Orchestrator (Zero-Dependency Demo)
Shows how tasks are isolated in branches (&1, &2), how a glitching branch is purged (~Nd),
and how clean state is merged (^1m) with minimal resources.
"""
import time

class Core7VisualOrchestrator:
    def __init__(self, initial_state):
        self.main_memory = dict(initial_state)
        self.history = []
        self.branches = {}

    def snapshot(self):
        self.history.append(dict(self.main_memory))

    def rollback(self, steps):
        t0 = time.perf_counter()
        idx = max(0, len(self.history) - steps)
        self.main_memory = dict(self.history[idx])
        self.history = self.history[:idx]
        us = round((time.perf_counter() - t0) * 1_000_000, 2)
        print(f"   💥 [~{steps}d] АВАРИЙНЫЙ ОТКАТ: глючная ветка вырезана из памяти за {us} мкс!")
        print(f"      Восстановленное состояние: {self.main_memory}\n")

    def execute_plan(self, c7_script):
        print("🚀 ЗАПУСК ДЕТЕРМИНИРОВАННОГО ОРКЕСТРАТОРА CORE-7")
        print(f"📦 Начальное состояние системы: {self.main_memory}\n")

        raw_lines = [l.strip() for l in c7_script.strip().splitlines() if l.strip()]
        header, footer = raw_lines[0], raw_lines[-1]
        commands = raw_lines[1:-1]

        # Проверка контракта очереди #
        declared = int(header[3:-1])
        assert len(commands) == declared, f"QueueMismatchError: {len(commands)} != {declared}"
        print(f"🛡️ [Страж очереди {header}] Контракт проверен: ровно {declared} команд в очереди.\n")

        for step_num, cmd in enumerate(commands, 1):
            branch = "MAIN"
            priority = "NORMAL"

            # Разбор префиксов ветвления и приоритета
            while any(cmd.startswith(p) and ":" in cmd for p in ("&", ">", "<")):
                prefix, cmd = cmd.split(":", 1)
                cmd = cmd.strip()
                if prefix.startswith("&"):
                    branch = f"ВЕТКА {prefix}"
                elif prefix.startswith(">"):
                    priority = f"ВЫСОКИЙ ПРИОРИТЕТ ({prefix})"
                elif prefix.startswith("<"):
                    priority = f"ФОН ({prefix})"

            if cmd.startswith("~") and cmd.endswith("d"):
                steps = int(cmd[1:-1])
                print(f"Шаг {step_num} [{branch}]: Обнаружен сбой/галлюцинация агента -> запуск отката {cmd}")
                self.rollback(steps)
                continue

            self.snapshot()

            if cmd.startswith("^"):
                print(f"Шаг {step_num} [СЛИЯНИЕ {cmd}]: ✅ Все чистые изменения зафиксированы в основной памяти!")
                print(f"🏁 ИТОГОВОЕ СОСТОЯНИЕ СИСТЕМЫ: {self.main_memory}")
                continue

            if "=" in cmd:
                lhs, rhs = [x.strip() for x in cmd.split("=", 1)]
                val = eval(rhs, {"__builtins__": {}}, self.main_memory)
                self.main_memory[lhs] = val
                status_icon = "⚠️ ГЛЮК!" if (lhs == "cpu_load" and val > 80) else "📌"
                print(f"Шаг {step_num} [{branch} | {priority}]: {lhs} = {val}  {status_icon}")
                if lhs == "cpu_load" and val > 80:
                    print(f"      🚨 ВНИМАНИЕ: {branch} перегрузила сервер (cpu_load={val}% > 80%)!")

if __name__ == "__main__":
    # Сценарий: Агент 1 в ветке &1 пытается утроить нагрузку и ломает систему.
    # Оркестратор вырезает ветку &1 (~2d) и запускает безопасного Агента 2 в ветке &2 с высоким приоритетом (>5:).
    demo_script = """#1-6:
&1: servers = servers * 3
&1: cpu_load = 98
~2d
&2: >5: servers = servers + 4
&2: >5: cpu_load = 62
^1m
#1,2,3,4,5,6"""

    orch = Core7VisualOrchestrator({"servers": 10, "cpu_load": 45})
    orch.execute_plan(demo_script)

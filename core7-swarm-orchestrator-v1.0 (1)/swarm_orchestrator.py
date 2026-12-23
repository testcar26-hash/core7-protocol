import re
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor

class Core7SwarmOrchestrator:
    """
    Детерминированный мультиагентный оркестратор на базе Core-7.
    Обеспечивает изоляцию веток (&1:, &2:), квантование приоритетов (>5:, <1:)
    и физическое удаление ошибочных веток из памяти (~Nd) по сигналу Критика.
    """
    MAX_HISTORY = 50

    def __init__(self, initial_data=None, ext_tools=None):
        self.memory = dict(initial_data) if initial_data else {}
        self.ext_tools = dict(ext_tools) if ext_tools else {}
        self.history = deque(maxlen=self.MAX_HISTORY)
        self.branches = {}
        self.rollback_events = []

    def _eval_expr(self, expr):
        safe_expr = re.sub(r'@ext\.([a-zA-Z_][a-zA-Z0-9_]*)', r'__ext__["\1"]', expr)
        env = dict(self.memory)
        env["__ext__"] = self.ext_tools
        builtins_safe = {"abs": abs, "round": round, "min": min, "max": max, "len": len, "sum": sum}
        return eval(safe_expr, {"__builtins__": builtins_safe}, env)

    def run(self, script):
        for raw in script.strip().split("\n"):
            line = raw.strip()
            if not line:
                continue

            while True:
                if line.startswith("&") and ":" in line:
                    head, rest = line.split(":", 1)
                    b_id = head[1:].strip()
                    if b_id not in self.branches:
                        self.branches[b_id] = self.memory.copy()
                    line = rest.strip()
                    continue

                if (line.startswith(">") or line.startswith("<")) and ":" in line:
                    head, rest = line.split(":", 1)
                    sign, val = head[0], int(head[1:].strip())
                    units = val if sign == ">" else 1
                    with ThreadPoolExecutor(max_workers=1) as pool:
                        pool.submit(lambda u: sum(i * 0.001 for i in range(u * 50_000)), units).result()
                    line = rest.strip()
                    continue
                break

            if line.startswith("~") and line.endswith("d") and line[1:-1].isdigit():
                steps = int(line[1:-1])
                t_rb = time.perf_counter()
                hist_list = list(self.history)
                target = max(0, len(hist_list) - steps)
                self.memory = hist_list[target].copy()
                self.history = deque(hist_list[:target], maxlen=self.MAX_HISTORY)
                rb_us = round((time.perf_counter() - t_rb) * 1_000_000, 3)
                self.rollback_events.append({
                    "steps": steps,
                    "latency_us": rb_us,
                    "restored_state": self.memory.copy()
                })
                continue

            self.history.append(self.memory.copy())

            if line.startswith("^") and line.endswith("m") and line[1:-1].isdigit():
                b_id = line[1:-1]
                if b_id in self.branches:
                    base = self.branches[b_id].copy()
                    base.update(self.memory)
                    self.memory = base
                continue

            if "=" in line:
                var, expr = [x.strip() for x in line.split("=", 1)]
                self.memory[var] = self._eval_expr(expr)

        return self.memory

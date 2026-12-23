import json
import re
import sys
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor

class Core7PythonRuntime:
    MAX_HISTORY = 50

    def __init__(self, initial_data=None, ext_tools=None):
        self.memory = dict(initial_data) if initial_data else {}
        self.ext_tools = dict(ext_tools) if ext_tools else {}
        self.history = deque(maxlen=self.MAX_HISTORY)
        self.branches = {}

    def _eval_expr(self, expr):
        safe_expr = re.sub(r'@ext\.([a-zA-Z_][a-zA-Z0-9_]*)', r'__ext__["\1"]', expr)
        env = dict(self.memory)
        env["__ext__"] = self.ext_tools
        builtins_safe = {"abs": abs, "round": round, "min": min, "max": max, "len": len, "sum": sum}
        return eval(safe_expr, {"__builtins__": builtins_safe}, env)

    def run(self, script):
        raw_lines = [l.strip() for l in script.strip().split("\n") if l.strip()]
        order_override = None
        clean_lines = []
        for l in raw_lines:
            if re.match(r'^#\d+(,\d+)*$', l):
                order_override = [int(x) - 1 for x in l[1:].split(",")]
            elif re.match(r'^#\d+-\d+:$', l):
                continue
            else:
                clean_lines.append(l)

        if order_override is not None and len(order_override) != len(clean_lines):
            raise ValueError(f"QueueMismatchError: написано {len(clean_lines)} команд, а в очереди # указано {len(order_override)}!")
        exec_indices = order_override if order_override is not None else list(range(len(clean_lines)))

        for idx in exec_indices:
            line = clean_lines[idx]
            m_branch = re.match(r'^&(\d+):\s*(.*)', line)
            if m_branch:
                b_id, rest = m_branch.group(1), m_branch.group(2).strip()
                if b_id not in self.branches:
                    self.branches[b_id] = self.memory.copy()
                line = rest

            m_weight = re.match(r'^([><])(\d+):\s*(.*)', line)
            if m_weight:
                sign, val, rest = m_weight.group(1), int(m_weight.group(2)), m_weight.group(3).strip()
                units = val if sign == ">" else 1
                with ThreadPoolExecutor(max_workers=1) as pool:
                    pool.submit(lambda u: sum(i * 0.001 for i in range(u * 50_000)), units).result()
                line = rest

            m_time = re.match(r'^~(\d+)d$', line)
            if m_time:
                steps = int(m_time.group(1))
                if steps > self.MAX_HISTORY:
                    raise MemoryError(f"HistoryLimitError: откат на {steps} превышает лимит {self.MAX_HISTORY}!")
                hist_list = list(self.history)
                target = max(0, len(hist_list) - steps)
                self.memory = hist_list[target].copy()
                self.history = deque(hist_list[:target], maxlen=self.MAX_HISTORY)
                continue

            self.history.append(self.memory.copy())

            m_jump = re.match(r'^\^(\d+)m$', line)
            if m_jump:
                b_id = m_jump.group(1)
                if b_id in self.branches:
                    base = self.branches[b_id].copy()
                    base.update(self.memory)
                    self.memory = base
                continue

            if line.startswith("print("):
                continue

            if "=" in line:
                var, expr = [x.strip() for x in line.split("=", 1)]
                self.memory[var] = self._eval_expr(expr)

        return self.memory

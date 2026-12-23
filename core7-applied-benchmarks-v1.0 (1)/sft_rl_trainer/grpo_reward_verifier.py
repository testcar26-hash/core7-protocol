import json

def core7_grpo_reward(completion_text, initial_state, expected_state):
    lines = [l.strip() for l in completion_text.strip().splitlines() if l.strip()]
    if len(lines) < 3:
        return 0.0, "TooShort"
    header, footer, body = lines[0], lines[-1], lines[1:-1]
    if not (header.startswith("#1-") and header.endswith(":")):
        return 0.0, "InvalidHeader"
    try:
        declared_n = int(header[3:-1])
    except ValueError:
        return 0.0, "BadHeaderNumber"
    if footer != "#" + ",".join(str(i) for i in range(1, declared_n + 1)) or len(body) != declared_n:
        return 0.0, f"QueueMismatch({len(body)}!={declared_n})"
    mem, history = dict(initial_state), []
    try:
        for line in body:
            while any(line.startswith(p) and ":" in line for p in ("&", ">", "<")):
                line = line.split(":", 1)[1].strip()
            if line.startswith("~") and line.endswith("d"):
                steps = int(line[1:-1])
                if steps > len(history):
                    return 0.0, "HistoryLimitError"
                idx = len(history) - steps
                mem, history = dict(history[idx]), history[:idx]
                continue
            history.append(dict(mem))
            if line.startswith("^"):
                continue
            if "=" in line:
                lhs, rhs = [x.strip() for x in line.split("=", 1)]
                mem[lhs] = eval(rhs, {"__builtins__": {}}, mem)
    except Exception as e:
        return 0.0, f"RuntimeError:{type(e).__name__}"
    for k, v in expected_state.items():
        if mem.get(k) != v:
            return 0.0, f"StateMismatch({k}:{mem.get(k)}!={v})"
    return 1.0, "OK"

if __name__ == "__main__":
    with open("core7_sft_rl_starter.jsonl", "r", encoding="utf-8") as f:
        rows = [json.loads(line) for line in f]
    passed = sum(1 for r in rows if core7_grpo_reward(r["completion"], r["initial_state"], r["expected_state"])[0] == 1.0)
    print(f"GRPO Reward Verifier PASSED: {passed}/{len(rows)} samples verified with reward=1.0")

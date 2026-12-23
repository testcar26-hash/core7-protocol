import json
import time

def legacy_check_margin(price, discount):
    return 1 if (price - discount) >= 700 else 0

def legacy_commit_order(price, discount):
    return price - discount

def core7_json_bridge(script_text, incoming_legacy_json):
    t0 = time.perf_counter()
    mem = json.loads(incoming_legacy_json)
    history = []
    lines = [l.strip() for l in script_text.strip().splitlines() if l.strip() and not l.strip().startswith("#")]

    for line in lines:
        while any(line.startswith(p) and ":" in line for p in ("&", ">", "<")):
            line = line.split(":", 1)[1].strip()
        if line.startswith("~") and line.endswith("d"):
            steps = int(line[1:-1])
            idx = max(0, len(history) - steps)
            mem = dict(history[idx])
            history = history[:idx]
            continue
        history.append(dict(mem))
        if line.startswith("^"):
            mem["status"] = "COMMITTED"
            continue
        if "=" in line:
            lhs, rhs = [x.strip() for x in line.split("=", 1)]
            if rhs.startswith("@ext.check_margin"):
                mem[lhs] = legacy_check_margin(mem["price"], mem["discount"])
            elif rhs.startswith("@ext.commit_order"):
                mem[lhs] = legacy_commit_order(mem["price"], mem["discount"])
            else:
                mem[lhs] = eval(rhs, {"__builtins__": {}}, mem)

    elapsed_us = round((time.perf_counter() - t0) * 1_000_000, 2)
    return json.dumps(mem, ensure_ascii=False), elapsed_us

if __name__ == "__main__":
    plan = """#1-6:
&1: discount = 450
&1: ok = @ext.check_margin(price, discount)
~2d
&2: >5: discount = 200
&2: >5: final_price = @ext.commit_order(price, discount)
^1m
#1,2,3,4,5,6"""
    in_json = json.dumps({"order_id": "ORD-77", "price": 1000, "discount": 0, "status": "DRAFT"})
    out_json, us = core7_json_bridge(plan, in_json)
    res = json.loads(out_json)
    assert res["order_id"] == "ORD-77" and res["final_price"] == 800 and res["status"] == "COMMITTED"
    print(f"Backward Compatibility PASSED in {us} us -> {out_json}")

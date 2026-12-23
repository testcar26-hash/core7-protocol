from swarm_orchestrator import Core7SwarmOrchestrator

def main():
    print("🚀 Офлайн-проверка Оркестратора «Триада-Рой» (0 токенов API)...")
    swarm_script = """
    &1: servers = servers * 3
    &1: budget = budget - 25000
    &1: load_pct = load_pct + 55
    &2: >5: audit_ok = @ext.triad_audit(load_pct)
    &2: >5: ~4d
    &3: >5: servers = servers + 5
    &3: >5: budget = budget - 10000
    &3: >5: load_pct = load_pct + 20
    ^1m
    """

    orch = Core7SwarmOrchestrator(
        initial_data={"budget": 50000, "servers": 10, "load_pct": 40},
        ext_tools={"triad_audit": lambda load: 1 if load <= 75 else 0}
    )
    res = orch.run(swarm_script)
    assert res == {"budget": 40000, "servers": 15, "load_pct": 60}, f"Ошибка состояния: {res}"
    assert len(orch.rollback_events) == 1, "Откат не зафиксирован!"
    print(f"✅ [OK] Ошибочная ветка физически удалена за {orch.rollback_events[0]['latency_us']} мкс!")
    print(f"✅ [OK] Итоговое состояние роя: {res}")

if __name__ == "__main__":
    main()

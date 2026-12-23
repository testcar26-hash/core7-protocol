import sys
from runtime.core7 import Core7PythonRuntime

def run_self_check():
    print("🔍 Запуск самопроверки Core7 Agent Runtime...")
    test_script = """
    #1-7:
    &1: balance = balance - 9000
    &1: bonus = bonus - 50
    ~2d
    &2: >5: fee = @ext.calc_fee(payment)
    &2: balance = balance - payment - fee
    ^1m
    final_balance = balance
    #1,2,3,4,5,6,7
    """
    rt = Core7PythonRuntime(
        initial_data={"balance": 5000, "payment": 3000, "bonus": 100},
        ext_tools={"calc_fee": lambda x: round(x * 0.03)}
    )
    res = rt.run(test_script)
    assert res["final_balance"] == 1910, f"Ошибка баланса: {res}"
    assert res["bonus"] == 100, f"Ошибка отката бонусов: {res}"
    print("✅ [OK] Python Runtime: глубокий откат (~2d), ветки (&/^), очередь (#) и шлюз (@ext) работают штатно!")
    print(f"📦 Контрольный результат: {res}")

if __name__ == "__main__":
    run_self_check()

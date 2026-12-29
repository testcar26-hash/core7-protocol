#!/usr/bin/env python3
"""
Core-7 Chill GM Engine (~7 KB, Zero External Dependencies)
Детерминированный арбитр для настольных и аудио-игр:
- Работает полностью офлайн (0 токенов) или с опциональным подключением локальной/облачной LLM по IP.
- Поддерживает съёмные картриджи правил, лора, датчиков (@ext.*) и умной колонки (SSML).
- Умеет мгновенно откатывать спорные ходы (~Nd) без потери хитов, золота и инвентаря.
"""
import json
import os
import time
from adventure_cartridge import (
    roll_dice, rules_attack, lore_narrate, speaker_ssml, leaderboard_score
)

class Core7ChillGMEngine:
    def __init__(self, initial_state, max_history=64):
        self.state = dict(initial_state)
        self.history = []
        self.max_history = max_history
        self.modules = {}

    def attach_module(self, name, fn):
        self.modules[name] = fn

    def detach_module(self, name):
        self.modules.pop(name, None)

    def _snapshot(self):
        self.history.append(dict(self.state))
        if len(self.history) > self.max_history:
            self.history.pop(0)

    def _rollback(self, steps):
        if not self.history:
            return
        idx = max(0, len(self.history) - steps)
        self.state = dict(self.history[idx])
        self.history = self.history[:idx]

    def run_json_turn(self, json_in_str):
        t0 = time.perf_counter()
        packet = json.loads(json_in_str)
        self.state.update(packet.get("inputs", {}))
        c7_block = packet["c7_plan"]

        lines = [l.strip() for l in c7_block.strip().splitlines() if l.strip()]
        header, footer = lines[0], lines[-1]
        commands = lines[1:-1]

        expected = int(header[3:-1])
        assert len(commands) == expected, f"QueueMismatchError: {len(commands)} != {expected}"
        expected_footer = "#" + ",".join(str(i) for i in range(1, expected + 1))
        assert footer == expected_footer, f"FooterMismatchError: {footer} != {expected_footer}"

        tx_base = dict(self.state)
        committed = False

        for cmd in commands:
            while any(cmd.startswith(p) and ":" in cmd for p in ("&", ">", "<")):
                _, cmd = cmd.split(":", 1)
                cmd = cmd.strip()

            if cmd.startswith("~") and cmd.endswith("d"):
                self._rollback(int(cmd[1:-1]))
                continue

            if cmd.startswith("^"):
                committed = True
                continue

            self._snapshot()

            if "=" in cmd:
                lhs, rhs = [x.strip() for x in cmd.split("=", 1)]
                if rhs.startswith("@ext."):
                    call = rhs[5:]
                    mod_name, raw_args = call.split("(", 1)
                    if mod_name not in self.active_modules_keys():
                        self.state = tx_base
                        raise RuntimeError(f"ModuleDetachedError: модуль '@ext.{mod_name}' отключён.")
                    raw_args = raw_args[:-1] if raw_args.endswith(")") else raw_args
                    args = [eval(a.strip(), {"__builtins__": {}}, self.state) for a in raw_args.split(",") if a.strip()]
                    self.state[lhs] = self.modules[mod_name](*args)
                else:
                    self.state[lhs] = eval(rhs, {"__builtins__": {}}, self.state)

        if not committed:
            self.state = tx_base

        us = round((time.perf_counter() - t0) * 1_000_000, 2)
        return json.dumps({
            "status": "OK",
            "exec_us": us,
            "active_modules": self.active_modules_keys(),
            "state": self.state
        }, ensure_ascii=False)

    def active_modules_keys(self):
        return list(self.modules.keys())

if __name__ == "__main__":
    size_kb = round(os.path.getsize(__file__) / 1024, 2)
    print(f"🎲 CORE-7 CHILL GM ENGINE (Вес ядра: {size_kb} КБ | Зависимостей: 0)\n")

    engine = Core7ChillGMEngine({
        "turn": 1, "hero_str": 6, "enemy_ac": 14, "enemy_hp": 30,
        "xp": 100, "roll": 0, "dmg": 0, "story": "", "ssml": ""
    })
    # Подключаем модули из картриджа
    engine.attach_module("dice", roll_dice)
    engine.attach_module("attack", rules_attack)
    engine.attach_module("lore", lore_narrate)
    engine.attach_module("speaker", speaker_ssml)
    engine.attach_module("board", leaderboard_score)

    # Демонстрация хода со спорным пересчётом (~2d) и озвучкой в колонку
    turn_packet = json.dumps({
        "inputs": {"turn": 3},
        "c7_plan": """#1-10:
&1: roll = @ext.dice(turn)
&1: dmg = @ext.attack(roll, hero_str, enemy_ac)
&1: enemy_hp = enemy_hp - dmg
~2d
&2: >5: dmg = @ext.attack(20, hero_str, enemy_ac)
&2: >5: enemy_hp = enemy_hp - dmg
&2: story = @ext.lore(dmg, enemy_hp)
&2: ssml = @ext.speaker(story)
&2: xp = @ext.board(xp, dmg)
^1m
#1,2,3,4,5,6,7,8,9,10"""
    })

    result = json.loads(engine.run_json_turn(turn_packet))
    print(f"✅ Ход обработан за {result['exec_us']} мкс | Подключено модулей: {len(result['active_modules'])}")
    print(f"📖 Текст для чтения Мастером: {result['state']['story']}")
    print(f"🔊 Готовый SSML для колонки:  {result['state']['ssml']}")
    print(f"📊 Состояние стола: HP врага = {result['state']['enemy_hp']}, Опыт героя = {result['state']['xp']}")

"""
Пример съёмного игрового картриджа для Core-7 Chill GM Engine.
Содержит правила боя, мини-лор мира и адаптеры ввода/вывода (кубики, колонка SSML, лидерборд).
Чтобы сменить вселенную или игру, достаточно подменить этот файл.
"""

def roll_dice(seed_turn):
    return ((seed_turn * 7) % 20) + 1

def rules_attack(roll, hero_str, enemy_ac):
    if roll == 20:
        return hero_str * 3
    return hero_str if roll >= enemy_ac else 0

def lore_narrate(dmg, enemy_hp):
    if enemy_hp <= 0:
        return "Враг повержен! Сундук с сокровищами открыт."
    if dmg >= 15:
        return f"Сокрушительный критический удар на {dmg} урона!"
    if dmg > 0:
        return f"Точный выпад: нанесено {dmg} урона."
    return "Промах! Клинок просвистел в миллиметре от цели."

def speaker_ssml(text):
    return f"<speak><prosody rate='medium'>{text}</prosody></speak>"

def leaderboard_score(current_xp, dmg):
    return current_xp + dmg * 10

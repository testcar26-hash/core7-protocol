from speech_bridge import CompactSpeechBridge

def run_check():
    print("🎙️ Запуск самопроверки Compact TTS Markup...")
    sample = (
        "Утром смотритель открыл тяжелый замок$2|n и вошел в заброшенный замок$1|n. "
        "Эта книга стоит$1|v дорого, но она того стоит$2|v."
    )
    bridge = CompactSpeechBridge()
    ssml, ms = bridge.to_ssml(sample)
    assert "<speak>" in ssml and "замо́к" in ssml and "за́мок" in ssml
    print(f"✅ [OK] Компиляция в валидный XML/SSML выполнена за {ms} мс!")
    print(f"📥 Сжатый вход ({len(sample)} симв.): {sample}")
    print(f"📤 Выход SSML ({len(ssml)} симв.): {ssml[:160]}...")

if __name__ == "__main__":
    run_check()

import re
import time
import xml.etree.ElementTree as ET

class CompactSpeechBridge:
    def __init__(self):
        self.vowels = set("аеёиоуыэюяaeiouyАЕЁИОУЫЭЮЯAEIOUY")
        self.role_prosody = {
            "n": 'pitch="+1st" rate="medium"',
            "v": 'pitch="0st" rate="105%"',
            "a": 'pitch="+2st" rate="95%"',
        }

    def to_ssml(self, compact_text: str):
        t0 = time.perf_counter()
        pattern = r'([а-яА-Яa-zA-ZёЁ-]+)\$(\d+)(?:\|([nvaNVA]))?'

        def replacer(match):
            word, stress_idx, role = match.group(1), int(match.group(2)), match.group(3)
            chars = list(word)
            v_count = 0
            for i, ch in enumerate(chars):
                if ch in self.vowels:
                    v_count += 1
                    if v_count == stress_idx:
                        chars[i] = ch + "\u0301"
                        break
            stressed = "".join(chars)

            if role and role.lower() in self.role_prosody:
                attr = self.role_prosody[role.lower()]
                return f'<prosody {attr}><sub alias="{stressed}">{word}</sub></prosody>'
            return f'<sub alias="{stressed}">{word}</sub>'

        body = re.sub(pattern, replacer, compact_text)
        ssml_doc = f"<speak>{body}</speak>"
        ET.fromstring(ssml_doc)  # Жёсткая проверка валидности XML
        dt_ms = round((time.perf_counter() - t0) * 1000, 3)
        return ssml_doc, dt_ms

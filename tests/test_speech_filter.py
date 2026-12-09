from backend.directed_speech_filter import directed_speech_filter
import time
import pytest

def test_speech_filter_cases():
    # Reset active dialogue timestamp before testing non-dialogue ambient utterances
    directed_speech_filter.last_directed_timestamp = 0.0

    test_cases = [
        # Ambient / third-party / mobile phone / room chatter -> MUST BE FALSE
        ('permitted the opponent to move.', False),
        ('Mr. Byar opponent, you can win a night.', False),
        ('opponent can move to c4', False),
        ('checkmate in two', False),
        ('name was', False),
        ('You', False),
        ('phone la pesuren da', False),
        ('call la irukken appram pesu', False),
        ('machan nalaikku cinema polama', False),
        ('hello ammu epdi irukka', False),
        ('அந்த நாள் கிளைன்ட் போன்ல அவனோ德 பையன் கிட்ட பேசிட்டு இருக்கும்போது மறுபடியும் லூயிஸ் வந்து போன', False),
        
        # Directed to Friday (Vocative or Command) -> MUST BE TRUE
        ('Friday', True),
        ('Friday sollunga', True),
        ('Voice translation on chey', True),
        ('studio', True),
        ('Time enna?', True),
        ('system shut down', True),
        ('Hey Friday, unnala screen pakka mudiyuma?', True),
        ('explain code generation and code optimization', True),
        ('Friday, na pesurathu enna nu theriyutha puriyutha unakku?', True),
        ('Enna pesitu irukkan nu ketta, nee enna edho sound ellam pesitu irukka nu solra. Enna understand pannikira nee?', True),
    ]

    for text, expected in test_cases:
        res = directed_speech_filter.evaluate(text, gaze_is_direct=True, head_yaw_degrees=0.0)
        assert res['is_directed'] == expected, (
            f"FAILED: text='{text}' expected={expected} got={res['is_directed']} "
            f"class={res['classification']} reason={res['reason']}"
        )


def test_speech_filter_dialogue_cases():
    directed_speech_filter.record_directed_interaction()
    dialogue_cases = [
        ('Edho sound alarm pesitu irukku.', True),
        ('அதுக்கு எக்ஸாமே இல்லையே. நாளைக்கு சண்டே. சண்டே யார் எக்ஸாம் வைப்பா?', True),
        ('என்ன பண்ணலாம்?', True),
        ('Okay, appa enna pannalam?', True),
        ('Yeah. How can you doing?', True),
    ]

    for text, expected in dialogue_cases:
        res = directed_speech_filter.evaluate(text, gaze_is_direct=True, head_yaw_degrees=0.0)
        assert res['is_directed'] == expected, (
            f"FAILED (Dialogue): text='{text}' expected={expected} got={res['is_directed']} "
            f"class={res['classification']} reason={res['reason']}"
        )

"""Directed Speech vs. Room Conversation & Environmental Filter for Friday AI Voice Assistant.

Determines whether incoming spoken utterances are:
1. DIRECTED_TO_AGENT: Intended for Friday (Voice Commands, System Queries, Companion Dialogue).
2. AMBIENT_ROOM_CONVERSATION: User speaking to friends, roommates, family, or visitors in the physical room.
3. PHONE_CALL: User answering or speaking on a mobile/phone call.
4. SELF_TALK_THINKING: User muttering, debugging code silently, or thinking aloud without calling Friday.
5. GUEST_SPEAKING_TO_AGENT: A friend or guest in the room directly addressing Friday.

Uses a rigorous Multimodal Fusion Algorithm combining:
- Linguistic Vocatives & Imperative Action Grammar (English, Tamil, Tanglish).
- Conversational Roommate & Casual Chat Marker Exclusions.
- Optical Gaze & Head-Pose Alignment flags (|yaw| < 22° = workstation focus, |yaw| >= 35° = room gaze).
- Speaker Biometrics (Master Bharath vs. Guest/Visitor).
"""
import re
import logging
from typing import Dict, Any, Optional

log = logging.getLogger("directed-speech-filter")

# 1. Direct Vocatives (Clear intent addressing Friday / Spidey / AI)
DIRECT_VOCATIVES = re.compile(
    r"\b(?:hey\s+friday|friday|spidey|spidy|karen|jarvis|assistant|computer|feiner|speedy|"
    r"ஃப்ரைடே|ஏய்\s*ஃப்ரைடே|ஸ்பைடி|காரன்|ஜார்விஸ்)\b",
    re.IGNORECASE
)

# 1b. Casual & Affectionate Vocatives used by Master Bharath addressing Friday
CASUAL_AFFECTIONATE_VOCATIVES = re.compile(
    r"\b(?:challakutty|chella\s*kutty|chellakutty|machan|machi|bro|buddy|partner|dear|chello|kutty|thala|thalaiva|"
    r"சல்லக்குட்டி|செல்லக்குட்டி|மச்சான்|ப்ரோ|தம்பி|தலைவா|தலை)\b",
    re.IGNORECASE
)

# 1c. Direct Second-Person Address to Assistant (Tamil, Tanglish, English addressing Friday)
SECOND_PERSON_ASSISTANT_MARKERS = re.compile(
    r"\b(?:"
    # Tamil & Tanglish 2nd person pronouns
    r"nee|unakku|unnala|unkitta|un\s+kitta|un\s+pechu|un\s+mela|"
    r"நீ|உனக்கு|உன்னால|உன்கிட்ட|உன்|உன்னை|"
    # Cognitive / comprehension queries addressed to assistant
    r"understand\s+(?:pannikira|pannu|aagutha|pannala)|puriyutha|theriyutha|kekkutha|kekkudha|ketkuthu|pesura|solra\s+nee|pesura\s+nee|"
    r"purinjikira|solli\s+irukken|paaru|paakkuriya|kekka\s+mudiyuma|"
    # Asking why assistant is silent or what she is doing
    r"enna\s+(?:panra|pandra|pannura|pannalam|seira|aachu|vishesham|samacharam|pesitu|understand)|"
    r"என்ன\s*(?:பண்ற|பண்றீங்க|பண்ணுற|பண்ணலாம்|செய்ற|ஆச்சு|சொல்ற)|"
    r"en\s+(?:pesala|pesamaatingra|pesamaatenkura|silent-?ah|amaidhiya|pathil\s+solla\s*maatikira)|yen\s+pesala|pesa\s*maatikiriye|"
    r"ஏன்\s*(?:பேசல|பேசமாட்டேங்கிற|அமைதியா|பதில்\s*சொல்லல)|"
    # Assistant prompts to speak or tell
    r"pesu|pesunga|sollu|sollunga|kelu|kettu\s*sol|pathil\s*sol|solriya|pesuriya|soluviya|pesuviya|"
    r"பேசு|பேசுங்க|சொல்லு|சொல்லுங்க|கேளு|பதில்\s*சொல்லு|"
    # Ambient sounds commentary
    r"edho\s+sound|sound\s+ellam|sound\s+alarm|"
    # English 2nd person queries
    r"do\s+you\s+(?:understand|know|hear|see|remember)|can\s+you\s+(?:hear|see|tell|understand|hear\s+me)|"
    r"what\s+(?:are\s+you|do\s+you|did\s+you)|are\s+you\s+(?:listening|understanding|there)|you\s+there|can\s+you\s+hear\s+me"
    r")\b",
    re.IGNORECASE
)

# 2. Command & Imperative Verbs (Sentence Beginning or SVO/SOV Tamil/Tanglish endings)
IMPERATIVE_VERBS = re.compile(
    r"^(?:please\s+)?(?:open|launch|show|run|execute|play|pause|stop|mute|unmute|increase|decrease|"
    r"set|tell|ask|check|switch|close|generate|create|build|write|search|find|navigate|take\s+a\s+screenshot|"
    r"volume|brightness|status|battery|weather|time|what\s+time|what\s+is|who\s+is|how\s+do|"
    r"enable|disable|turn\s+on|turn\s+off|activate|deactivate|"
    r"டேப்|ஓபன்|பாரு|பாடு|நிறுத்து|மாத்து|கூட்டு|குறை|சொல்லு|செக்|டைம்|என்ன|எழுது|உருவாக்கு)\b|"
    r"\b(?:on\s*pannu|off\s*pannu|on\s*chey|off\s*chey|open\s*pannu|close\s*pannu|start\s*pannu|stop\s*pannu|"
    r"turn\s*on|turn\s*off|enable|disable|activate|deactivate|open\s*chey|close\s*chey)\b",
    re.IGNORECASE
)

# 2b. Direct Conversational Inquiries, Questions & Greetings directed to Friday
DIRECT_QUESTIONS = re.compile(
    r"^(?:please\s+)?(?:can\s+you|could\s+you|would\s+you|will\s+you|are\s+you|how\s+are\s+you|how\s+(?:am\s+I|are\s+we|do\s+I|is)|"
    r"what\s+(?:is|are|was|were|can|do|does|did|next|should|upgrade)|who\s+(?:are|is|am)|why\s+(?:is|are|do|does)|"
    r"tell\s+me|show\s+me|give\s+me|help\s+me|is\s+(?:there|it|everything|system)|do\s+you|"
    r"what\'?s\s+up|what\'?s\s+going\s+on|sup|how\s+it\'?s\s+going|how\s+was\s+going|how\s+is\s+it|how\s+do\s+you\s+do|"
    r"good\s+morning|good\s+afternoon|good\s+evening|good\s+night|"
    r"hello|hi|hii|hey|ready|namaste|vanakkam|வணக்கம்|காலை\s*வணக்கம்|மாலை\s*வணக்கம்|"
    r"சொல்லு|சொல்லுங்க|முடியுமா|கேக்குதா|தெரியுதா|புரியுதா|இருக்கியா)\b",
    re.IGNORECASE
)

# 3. Ambient Roommate, Friend, and Casual Room Chat Indicators
AMBIENT_ROOMMATE_MARKERS = re.compile(
    r"\b(?:"
    r"dei\s+enga\s+da|sapitiya|room\s+ku\s+va|kadai\s+ku|kadaiki|poitu\s*varen|iruda|mama\s+enga|bro\s+velila\s+polama|"
    r"seri\s+da|va\s+da|wait\s+da|iruda\s+(?:machan|bro|da)|vanthutan\s+da|ennada\s+(?:machan|da|bro)|"
    r"machan\s+enga|padam\s+pakalama|tea\s+kudiklama|"
    r"(?:machan|machi|mama|bro|dude|dei|nanba)\b.*?\b(?:polama|vaa|vaada|kelambu|paapom|venuma|solra|tharra|pannalama|cinema|padam)\b|"
    r"solra\s+(?:machan|da|machi|bro|mama)|dei\s+solra|"
    # Tamil script
    r"சாப்பிட்டியா|வெளிய\s*போலாமா|ரூமுக்கு\s*வா|இருடா\s*மச்சான்|வர்றேன்\s*டா|என்னடா\s*மச்சான்|"
    r"டேய்\s*சொல்றா|சொல்றா\s*மச்சான்|சொல்றா\s*டா|"
    # English roommate banter
    r"did\s+you\s+see\s+that\s+new\s+movie|pass\s+me\s+the|what\s+are\s+you\s+doing\s+man|let\'?s\s+go\s+eat|"
    r"are\s+you\s+ready\s+to\s+leave\s+bro"
    r")\b",
    re.IGNORECASE
)

# 4. Phone Call & Mobile Speech Markers (Strict Exclusion - English, Tamil, Tanglish)
PHONE_CALL_MARKERS = re.compile(
    r"\b(?:"
    r"on\s+the\s+phone|phone\s+call|call\s+you\s+back|hang\s+on\s+a\s+sec|hello\s+amma|hello\s+appa|"
    r"hello\s+(?:ammu|da|machan|bro|mama|dost|bhai|friend|dude|machi|nanba)|"
    r"speakerphone|who\s+is\s+this|calling\s+you|incoming\s+call|call\s+cut|"
    r"phone\s+la\s+pesuren|phone\s+la\s+pesren|call\s+la\s+irukken|mobile\s+la\s+pesuren|"
    r"phone\s+la\s+pesitu|call\s+la\s+pesitu|phone\s+la|call\s+la|"
    r"போன்ல|போன்ல\s*பேசுறேன்|கால்ல\s*இருக்கேன்|அப்புறம்\s*கூப்பிடுறேன்"
    r")\b",
    re.IGNORECASE
)

# 4b. Third-Party App, Game & Chess Audio Announcements (Strict Exclusion)
THIRD_PARTY_APP_MARKERS = re.compile(
    r"\b(?:"
    # Chess application announcements & commentary (must be specific multi-word phrases)
    r"permitted\s+(?:the\s+)?opponent\s+to\s+move|opponent\'?s?\s+(?:turn|move)|"
    r"opponent\s+can\s+(?:win|move)|win\s+a\s+(?:night|knight)|"
    r"your\s+turn\s+to\s+move|checkmate|stalemate|(?:in|discovered|double)\s+check|"
    r"illegal\s+move|draw\s+offer|player\s+resigned|resignation|"
    r"flagged\s+on\s+time|"
    # General Gaming, Media & System Notifications (multi-word patterns)
    r"game\s+over|game\s+start|level\s+\d+|press\s+start|match\s+found"
    r")\b",
    re.IGNORECASE
)

# 4c. Isolated Stray Fragments / Non-Command Mutterings (only applied outside active dialogue)
STRAY_FRAGMENT_MARKERS = re.compile(
    r"^(?:name\s+was|you|yes|no|oh|ah|hmm|okay|uh|um|so|like|just|wait|who)$",
    re.IGNORECASE
)

# 5. Self-Talk / Debugging Muttering Markers
SELF_TALK_MARKERS = re.compile(
    r"\b(?:wait\s+why\s+is\s+this\s+null|let\s+me\s+see|syntax\s+error|import\s+error|hmm\s+wait|"
    r"where\s+did\s+I\s+put|let\s+me\s+check\s+line|undefined\s+is\s+not|why\s+didn't\s+it\s+compile)\b",
    re.IGNORECASE
)

# 6. Environmental / Hardware Diagnostic Queries
SENSOR_QUERY_MARKERS = re.compile(
    r"\b(?:why\s+is\s+(?:(?:it|my)\s+)?(?:pc|laptop|system|computer)?\s*(?:lagging|slow|hot|loud)|"
    r"what\s+happened|fan\s+is\s+spinning|battery\s+low|wifi\s+down)\b|"
    r"(?:ஏன் ஸ்லோவா இருக்கு|சூடா இருக்கு|சார்ஜ் இல்ல|என்ன ஆச்சு)",
    re.IGNORECASE
)


KNOWN_SINGLE_WORD_APPS = {
    "studio", "camera", "calculator", "terminal", "notepad", "spotify",
    "chrome", "edge", "whatsapp", "settings", "youtube", "discord", "vscode"
}


class DirectedSpeechFilter:
    """Classifies speech intent and filters ambient room noise, roommate talk, and phone calls."""

    last_directed_timestamp: float = 0.0

    @classmethod
    def record_directed_interaction(cls):
        import time
        cls.last_directed_timestamp = time.time()

    @classmethod
    def is_in_active_dialogue(cls, max_idle_seconds: float = 60.0) -> bool:
        import time
        return (time.time() - cls.last_directed_timestamp) <= max_idle_seconds

    @classmethod
    def evaluate(
        cls,
        transcript: str,
        gaze_is_direct: bool = True,
        head_yaw_degrees: float = 0.0,
        is_master: bool = True,
        speaker_identity: str = "Bharath",
        energy_rms: float = 0.035
    ) -> Dict[str, Any]:
        """Evaluate if an utterance is directly addressed to Friday."""
        clean = (transcript or "").strip()
        if not clean:
            return {
                "is_directed": False,
                "classification": "SILENCE_OR_EMPTY",
                "confidence": 0.99,
                "recommendation": "IGNORE",
                "reason": "Empty or silent audio transcript"
            }

        # 1. Direct Vocative Check (Explicitly named: "Hey Friday", "Friday", "Spidey", "ப்ரைடே")
        # Explicit assistant vocatives take absolute priority
        has_core_vocative = bool(DIRECT_VOCATIVES.search(clean))
        if has_core_vocative:
            cls.record_directed_interaction()
            classification = "DIRECTED_TO_AGENT" if is_master else "GUEST_SPEAKING_TO_AGENT"
            return {
                "is_directed": True,
                "classification": classification,
                "confidence": 0.98,
                "speaker": speaker_identity,
                "is_master": is_master,
                "recommendation": "EXECUTE",
                "reason": f"Explicit vocative address detected for {classification}"
            }

        # 2. Strict Phone Call & Mobile Speech Check
        if PHONE_CALL_MARKERS.search(clean):
            return {
                "is_directed": False,
                "classification": "PHONE_CALL",
                "confidence": 0.96,
                "speaker": speaker_identity,
                "is_master": is_master,
                "recommendation": "IGNORE",
                "reason": "Phone call or mobile chat pattern detected — Friday staying silent"
            }

        # 3. Third-Party App, Game & Chess Audio Check (Strict Rejection)
        if THIRD_PARTY_APP_MARKERS.search(clean):
            return {
                "is_directed": False,
                "classification": "THIRD_PARTY_APP_OR_MEDIA",
                "confidence": 0.98,
                "speaker": speaker_identity,
                "is_master": is_master,
                "recommendation": "IGNORE",
                "reason": "Third-party application, game, or chess announcement detected — Friday staying silent"
            }

        # 4. Roommate / Friend Casual Chat (talking to someone in the physical room)
        if AMBIENT_ROOMMATE_MARKERS.search(clean):
            return {
                "is_directed": False,
                "classification": "AMBIENT_ROOM_CONVERSATION",
                "confidence": 0.94,
                "speaker": speaker_identity,
                "is_master": is_master,
                "recommendation": "IGNORE",
                "reason": "User chatting with roommate/friends in the physical room — Friday staying silent"
            }

        # 5. Self-talk / muttering while coding
        if SELF_TALK_MARKERS.search(clean):
            return {
                "is_directed": False,
                "classification": "SELF_TALK_THINKING",
                "confidence": 0.90,
                "speaker": speaker_identity,
                "is_master": is_master,
                "recommendation": "IGNORE",
                "reason": "Developer thinking aloud / muttering code syntax — staying silent"
            }

        # 6. Multimodal Visual + Head Pose Fusion
        # If user head is turned away (e.g. looking at a friend seated beside him in the room):
        if abs(head_yaw_degrees) >= 28.0:
            return {
                "is_directed": False,
                "classification": "AMBIENT_ROOM_CONVERSATION",
                "confidence": 0.92,
                "speaker": speaker_identity,
                "is_master": is_master,
                "recommendation": "IGNORE",
                "reason": f"User head turned away (|yaw|={abs(head_yaw_degrees):.1f}° >= 28°) towards room — staying silent"
            }

        # 7. Casual & Affectionate Vocatives ("Challakutty", "machan", "bro", "buddy")
        # Since ambient roommate markers were checked in Step 4 and did not match, these are addressed to Friday
        if CASUAL_AFFECTIONATE_VOCATIVES.search(clean):
            cls.record_directed_interaction()
            classification = "DIRECTED_TO_AGENT" if is_master else "GUEST_SPEAKING_TO_AGENT"
            return {
                "is_directed": True,
                "classification": classification,
                "confidence": 0.95,
                "speaker": speaker_identity,
                "is_master": is_master,
                "recommendation": "EXECUTE",
                "reason": f"Casual affectionate vocative address detected for {classification}"
            }

        # 8. Direct Second-Person Address to Assistant ("nee", "unakku", "enna panra", "en pesamaatingra", etc.)
        if SECOND_PERSON_ASSISTANT_MARKERS.search(clean):
            cls.record_directed_interaction()
            classification = "DIRECTED_TO_AGENT" if is_master else "GUEST_SPEAKING_TO_AGENT"
            return {
                "is_directed": True,
                "classification": classification,
                "confidence": 0.95,
                "speaker": speaker_identity,
                "is_master": is_master,
                "recommendation": "EXECUTE",
                "reason": f"Direct second-person address / query for {classification}"
            }

        # 9. Fast Command Lexer Match & Known Single-Word App Launchers
        if clean.lower() in KNOWN_SINGLE_WORD_APPS:
            cls.record_directed_interaction()
            classification = "DIRECTED_TO_AGENT" if is_master else "GUEST_SPEAKING_TO_AGENT"
            return {
                "is_directed": True,
                "classification": classification,
                "confidence": 0.96,
                "speaker": speaker_identity,
                "is_master": is_master,
                "recommendation": "EXECUTE",
                "reason": f"Known single-word app launch command detected: {clean.lower()}"
            }

        try:
            from backend.fast_command_lexer import fast_command_lexer
            dfa_match = fast_command_lexer.match(clean)
            if dfa_match:
                cls.record_directed_interaction()
                classification = "DIRECTED_TO_AGENT" if is_master else "GUEST_SPEAKING_TO_AGENT"
                return {
                    "is_directed": True,
                    "classification": classification,
                    "confidence": 0.97,
                    "speaker": speaker_identity,
                    "is_master": is_master,
                    "recommendation": "EXECUTE",
                    "reason": f"Deterministic system/app action command detected: {dfa_match[0]}"
                }
        except Exception:
            pass

        # 10. Sensor Anomaly Query check (e.g. "why is it lagging?")
        if SENSOR_QUERY_MARKERS.search(clean):
            cls.record_directed_interaction()
            return {
                "is_directed": True,
                "classification": "SENSOR_ANOMALY_QUERY",
                "confidence": 0.95,
                "speaker": speaker_identity,
                "is_master": is_master,
                "recommendation": "CORRELATE_ENVIRONMENT_SENSORS",
                "reason": "User questioning system/hardware/environmental anomaly"
            }

        # 11. Imperative action commands or direct questions addressed to assistant
        has_imperative = bool(IMPERATIVE_VERBS.search(clean))
        has_question = bool(DIRECT_QUESTIONS.search(clean))
        if has_imperative or has_question:
            cls.record_directed_interaction()
            classification = "DIRECTED_TO_AGENT" if is_master else "GUEST_SPEAKING_TO_AGENT"
            return {
                "is_directed": True,
                "classification": classification,
                "confidence": 0.92,
                "speaker": speaker_identity,
                "is_master": is_master,
                "recommendation": "EXECUTE",
                "reason": f"Imperative action/query with direct focus for {classification}"
            }

        # 12. Conversational Recency Continuity (Active Dialogue Window)
        # If Friday and user are engaged in active conversation (within 60 seconds),
        # treat non-ambient follow-up remarks (including short confirmations like 'yes', 'okay') as directed.
        if cls.is_in_active_dialogue(max_idle_seconds=60.0):
            cls.record_directed_interaction()
            classification = "DIRECTED_TO_AGENT" if is_master else "GUEST_SPEAKING_TO_AGENT"
            return {
                "is_directed": True,
                "classification": classification,
                "confidence": 0.90,
                "speaker": speaker_identity,
                "is_master": is_master,
                "recommendation": "EXECUTE",
                "reason": f"Conversational turn within active dialogue window for {classification}"
            }

        # 13. Isolated Stray Fragments / Non-Command Mutterings (outside active dialogue)
        if STRAY_FRAGMENT_MARKERS.search(clean):
            return {
                "is_directed": False,
                "classification": "AMBIGUOUS_AMBIENT_SPEECH",
                "confidence": 0.88,
                "speaker": speaker_identity,
                "is_master": is_master,
                "recommendation": "IGNORE",
                "reason": "Isolated stray fragment or muttering without command context — staying silent"
            }

        # 14. Master Bharath Personal Workspace Directive:
        # If the active speaker is Master Bharath (or verified owner), and the utterance
        # has passed all negative filters (not a phone call, not roommate banter, not third-party game/chess announcement, not self-talk syntax muttering),
        # Friday MUST honor Master Bharath's voice and respond!
        if is_master:
            cls.record_directed_interaction()
            return {
                "is_directed": True,
                "classification": "DIRECTED_TO_AGENT",
                "confidence": 0.92,
                "speaker": speaker_identity,
                "is_master": True,
                "recommendation": "EXECUTE",
                "reason": "Master Bharath direct speech (passed ambient, phone, and app exclusion filters)"
            }

        # 15. Default fallback for guests or visitors:
        # If not explicitly addressed to Friday and not a recognized command,
        # stay silent to prevent intruding into room side conversations.
        return {
            "is_directed": False,
            "classification": "AMBIGUOUS_AMBIENT_SPEECH",
            "confidence": 0.85,
            "speaker": speaker_identity,
            "is_master": is_master,
            "recommendation": "IGNORE",
            "reason": "Utterance is not addressed to Friday and contains no system command — staying silent"
        }



directed_speech_filter = DirectedSpeechFilter()

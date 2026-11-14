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

# 2. Command & Imperative Verbs at Sentence Beginning (Directed action requests)
IMPERATIVE_VERBS = re.compile(
    r"^(?:please\s+)?(?:open|launch|show|run|execute|play|pause|stop|mute|unmute|increase|decrease|"
    r"set|tell|ask|check|switch|close|generate|create|build|write|search|find|navigate|take\s+a\s+screenshot|"
    r"volume|brightness|status|battery|weather|time|what\s+time|what\s+is|who\s+is|how\s+do|"
    r"டேப்|ஓபன்|பாரு|பாடு|நிறுத்து|மாத்து|கூட்டு|குறை|சொல்லு|செக்|டைம்|என்ன|எழுது|உருவாக்கு)\b",
    re.IGNORECASE
)

# 3. Ambient Roommate, Friend, and Casual Room Chat Indicators
AMBIENT_ROOMMATE_MARKERS = re.compile(
    r"\b(?:dei\s+enga\s+da|sapitiya|room\s+ku\s+va|kadai\s+ku|mama\s+enga|bro\s+velila\s+polama|"
    r"seri\s+da|va\s+da|wait\s+da|iruda|vanthutan|solra|ennada|machan\s+enga|padam\s+pakalama|"
    r"tea\s+kudiklama|pass\s+(?:me\s+)?(?:the\s+)?(?:water|bottle|phone|charger|remote)|"
    r"did\s+you\s+(?:eat|see|finish|watch|call)|what\s+are\s+you\s+doing\s+(?:bro|dude|man)|"
    r"are\s+you\s+(?:free|coming|ready)|where\s+are\s+you\s+going|listen\s+to\s+this|"
    r"bro\s+(?:listen|look|check\s+this\s+out)|let's\s+go\s+(?:out|eat|grab)|wait\s+a\s+sec\s+bro|"
    r"சாப்பிட்டியா|வெளிய போலாமா|ரூமுக்கு வா|இருடா|வர்றேன்|என்னடா|சொல்றா|டீ குடிக்கலாமா|படம் பாக்கலாமா)\b",
    re.IGNORECASE
)

# 4. Phone Call Markers (Strict Exclusion)
PHONE_CALL_MARKERS = re.compile(
    r"\b(?:on\s+the\s+phone|phone\s+call|call\s+you\s+back|hang\s+on\s+a\s+sec|hello\s+amma|hello\s+appa|"
    r"ring(?:ing)?|speakerphone|speaking|who\s+is\s+this|yeah\s+I'm\s+coming|I'm\s+in\s+my\s+room|"
    r"அம்மா|அப்பா|போன்|போன்ல பேசுறேன்|அப்புறம் கூப்பிடுறேன்|யாரு பேசுறது)\b",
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


class DirectedSpeechFilter:
    """Classifies speech intent and filters ambient room noise, roommate talk, and phone calls."""

    @staticmethod
    def evaluate(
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

        # 1. Sensor Anomaly Query check (e.g. "why is it lagging?")
        if SENSOR_QUERY_MARKERS.search(clean):
            return {
                "is_directed": True,
                "classification": "SENSOR_ANOMALY_QUERY",
                "confidence": 0.95,
                "speaker": speaker_identity,
                "is_master": is_master,
                "recommendation": "CORRELATE_ENVIRONMENT_SENSORS",
                "reason": "User questioning system/hardware/environmental anomaly"
            }

        # 2. Phone Call Check (Strict rejection)
        if PHONE_CALL_MARKERS.search(clean):
            return {
                "is_directed": False,
                "classification": "PHONE_CALL",
                "confidence": 0.96,
                "speaker": speaker_identity,
                "is_master": is_master,
                "recommendation": "IGNORE",
                "reason": "Phone call conversation patterns detected - Friday staying silent"
            }

        # 3. Direct Vocative Check (Explicitly named: "Hey Friday", "Friday", "Spidey")
        has_vocative = bool(DIRECT_VOCATIVES.search(clean))
        has_imperative = bool(IMPERATIVE_VERBS.search(clean))
        is_room_chat = bool(AMBIENT_ROOMMATE_MARKERS.search(clean))
        is_self_talk = bool(SELF_TALK_MARKERS.search(clean))

        # If explicit vocative is spoken to Friday:
        if has_vocative:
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

        # 4. Roommate / Friend Casual Chat (talking to someone in the physical room)
        # If casual roommate markers match:
        if is_room_chat:
            return {
                "is_directed": False,
                "classification": "AMBIENT_ROOM_CONVERSATION",
                "confidence": 0.94,
                "speaker": speaker_identity,
                "is_master": is_master,
                "recommendation": "IGNORE",
                "reason": "User chatting with roommate/friends in the physical room - Friday staying silent"
            }

        # 5. Self-talk / muttering while coding
        if is_self_talk:
            return {
                "is_directed": False,
                "classification": "SELF_TALK_THINKING",
                "confidence": 0.88,
                "speaker": speaker_identity,
                "is_master": is_master,
                "recommendation": "IGNORE",
                "reason": "Developer thinking aloud / muttering code syntax"
            }

        # 6. Multimodal Visual + Head Pose Fusion
        # If user head is turned away (e.g. looking at a friend seated beside him in the room):
        if abs(head_yaw_degrees) >= 30.0:
            return {
                "is_directed": False,
                "classification": "AMBIENT_ROOM_CONVERSATION",
                "confidence": 0.89,
                "speaker": speaker_identity,
                "is_master": is_master,
                "recommendation": "IGNORE",
                "reason": f"User head turned away (|yaw|={abs(head_yaw_degrees):.1f}° >= 30°) towards room - staying silent"
            }

        # 7. Imperative action commands with direct or neutral workstation gaze
        if has_imperative:
            classification = "DIRECTED_TO_AGENT" if is_master else "GUEST_SPEAKING_TO_AGENT"
            return {
                "is_directed": True,
                "classification": classification,
                "confidence": 0.93,
                "speaker": speaker_identity,
                "is_master": is_master,
                "recommendation": "EXECUTE",
                "reason": f"Imperative command with direct workstation focus for {classification}"
            }

        # 8. User looking directly at camera/screen (|yaw| < 22°) with conversational speech
        if gaze_is_direct and abs(head_yaw_degrees) < 22.0:
            classification = "DIRECTED_TO_AGENT" if is_master else "GUEST_SPEAKING_TO_AGENT"
            return {
                "is_directed": True,
                "classification": classification,
                "confidence": 0.85,
                "speaker": speaker_identity,
                "is_master": is_master,
                "recommendation": "EXECUTE",
                "reason": "Direct visual gaze alignment into Friday's interface"
            }

        # Default fallback: If ambiguous and head is not clearly direct, stay silent to avoid annoying interjections
        if abs(head_yaw_degrees) >= 20.0 or not gaze_is_direct:
            return {
                "is_directed": False,
                "classification": "AMBIENT_ROOM_CONVERSATION",
                "confidence": 0.75,
                "speaker": speaker_identity,
                "is_master": is_master,
                "recommendation": "IGNORE",
                "reason": "Ambiguous conversational utterance without direct attention - staying silent"
            }

        # Otherwise treat as directed with normal confidence
        return {
            "is_directed": True,
            "classification": "DIRECTED_TO_AGENT" if is_master else "GUEST_SPEAKING_TO_AGENT",
            "confidence": 0.72,
            "speaker": speaker_identity,
            "is_master": is_master,
            "recommendation": "EXECUTE",
            "reason": "Direct workstation conversational utterance"
        }


directed_speech_filter = DirectedSpeechFilter()

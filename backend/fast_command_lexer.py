"""Deterministic Finite Automaton (DFA) & Compiler Lexical Matcher for Zero-Latency Local Commands.

Syllabus Reference:
- Course 22CCC13: Compiler Design (Lexical Analysis, Regular Expressions, and DFA Pattern Matching)
- Course 22CCC04: Design and Analysis of Algorithms (O(L) Deterministic String Matching)

Intercepts deterministic OS, browser, and audio commands in sub-millisecond time (<0.1ms)
without requiring cloud LLM roundtrips.
"""
import re
from typing import Optional, Tuple, Dict, Any, List


class FastCommandLexer:
    """High-speed DFA pattern matcher for deterministic OS and Browser voice/text commands.
    
    Translates raw text/speech utterances into immediate local actions:
    - Emergency Interruption: stop, wait, quiet, shh, நில்லு, போதும்
    - Browser: open_new_tab, close_tab, reopen_closed_tab, switch_browser_tab
    - Apps: open_youtube_search, open_app (chrome, whatsapp, spotify, vscode, notepad, etc.)
    - Audio: change_system_volume (up/down/mute/unmute)
    - System: lock_workstation, take_screenshot, minimize_all_windows
    """

    def __init__(self):
        # Precompile DFA regular expression transitions
        self._rules: List[Tuple[re.Pattern, str, Dict[str, Any], str]] = [
            # 0. Emergency Voice Interruption / Stop Command (English & Tamil)
            (
                re.compile(r"^(?:stop|stop\s+talking|wait|hold\s+on|shut\s+up|shh|quiet|enough|cancel)$", re.IGNORECASE),
                "stop_speaking",
                {},
                "Standing by, Sir."
            ),
            (
                re.compile(r"^(?:நில்லு|பேசாத|போதும்|நிறுத்து|வெயிட்|அமைதி)$", re.IGNORECASE),
                "stop_speaking",
                {},
                "சரி Sir, நிக்கிறேன்."
            ),

            # 0.001 System Shutdown (Immediate / 15s Grace) (English & Tamil)
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?(?:system\s+shut\s*down|shut\s*down(?:\s+the)?(?:\s+system|\s+pc|\s+computer)?|power\s*off(?:\s+the)?(?:\s+system|\s+pc)?|turn\s*off(?:\s+the)?(?:\s+system|\s+pc|\s+computer)?)$",
                    re.IGNORECASE
                ),
                "shutdown_system",
                {"seconds": 15},
                "Initiating system shutdown sequence, Sir. You have 15 seconds grace period."
            ),
            (
                re.compile(
                    r"(?:சிஸ்டமை\s*ஷட்\s*டவுன்\s*பண்ணு|சிஸ்டம்\s*ஷட்\s*டவுன்|ஷட்\s*டவுன்\s*பண்ணு|கம்ப்யூட்டரை\s*ஆஃப்\s*பண்ணு|சிஸ்டமை\s*ஆஃப்\s*பண்ணு|பிசியை\s*ஆஃப்\s*பண்ணு)",
                    re.IGNORECASE
                ),
                "shutdown_system",
                {"seconds": 15},
                "கண்டிப்பா Sir, சிஸ்டமை ஷட்-டவுன் செய்கிறேன். 15 விநாடிகள் அவகாசம் உள்ளது."
            ),

            # 0.002 System Restart / Reboot (English & Tamil)
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?(?:restart|reboot)(?:\s+the)?(?:\s+system|\s+pc|\s+computer)?$",
                    re.IGNORECASE
                ),
                "restart_system",
                {"seconds": 15},
                "Rebooting system now, Sir."
            ),
            (
                re.compile(r"(?:சிஸ்டமை\s*ரீஸ்டார்ட்\s*பண்ணு|ரீஸ்டார்ட்\s*பண்ணு|கம்ப்யூட்டரை\s*ரீஸ்டார்ட்\s*பண்ணு)", re.IGNORECASE),
                "restart_system",
                {"seconds": 15},
                "சிஸ்டமை ரீஸ்டார்ட் செய்கிறேன் Sir."
            ),

            # 0.003 Sleep Mode (English & Tamil)
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:can\s+you\s+)?(?:please\s+)?(?:put(?:\s+the)?(?:\s+system|\s+pc|\s+computer)?\s+to\s+sleep|sleep(?:\s+the)?(?:\s+system|\s+pc|\s+computer)?|enter\s+sleep\s+mode)$",
                    re.IGNORECASE
                ),
                "sleep_system",
                {},
                "Putting the system to sleep now, Sir."
            ),
            (
                re.compile(r"(?:சிஸ்டமை\s*ஸ்லீப்\s*பண்ணு|ஸ்லீப்\s*போடு|ஸ்லீப்\s*மோட்\s*போடு)", re.IGNORECASE),
                "sleep_system",
                {},
                "சிஸ்டத்தை ஸ்லீப் மோடுக்கு மாற்றுகிறேன் Sir."
            ),

            # 0.004 Hibernate Mode (English & Tamil)
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:can\s+you\s+)?(?:please\s+)?(?:hibernate(?:\s+the)?(?:\s+system|\s+pc|\s+computer)?|enter\s+hibernate)$",
                    re.IGNORECASE
                ),
                "hibernate_system",
                {},
                "Entering system hibernation now, Sir."
            ),
            (
                re.compile(r"(?:ஹைபர்னேட்\s*பண்ணு|சிஸ்டமை\s*ஹைபர்னேட்\s*பண்ணு)", re.IGNORECASE),
                "hibernate_system",
                {},
                "சிஸ்டத்தை ஹைபர்னேட் செய்கிறேன் Sir."
            ),

            # 0.005 Sign Out / Log Off (English & Tamil)
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:can\s+you\s+)?(?:please\s+)?(?:sign\s+out(?:\s+of)?(?:\s+the)?(?:\s+system|\s+pc|\s+account)?|log\s*off(?:\s+the)?(?:\s+system|\s+pc)?)$",
                    re.IGNORECASE
                ),
                "sign_out_system",
                {},
                "Signing out current user session, Sir."
            ),
            (
                re.compile(r"(?:சைன்\s*அவுட்\s*பண்ணு|லாக்\s*ஆஃப்\s*பண்ணு)", re.IGNORECASE),
                "sign_out_system",
                {},
                "யூசர் செஷனை சைன் அவுட் செய்கிறேன் Sir."
            ),

            # 0.006 Cancel / Abort Shutdown (English & Tamil)
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:cancel|abort|stop)\s+(?:the\s+)?(?:system\s+)?shutdown$",
                    re.IGNORECASE
                ),
                "cancel_system_shutdown",
                {},
                "System shutdown aborted successfully, Sir."
            ),
            (
                re.compile(r"(?:ஷட்\s*டவுனை\s*கேன்சல்\s*பண்ணு|ஷட்\s*டவுன்\s*வேண்டாம்|ஷட்\s*டவுனை\s*நிறுத்து)", re.IGNORECASE),
                "cancel_system_shutdown",
                {},
                "ஷட்-டவுனை கேன்சல் பண்ணிட்டேன் Sir."
            ),

            # 0.007 Master-Only Voice Lock / Guest Shield (English & Tamil)
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:enable|activate|turn\s+on)\s+(?:the\s+)?(?:voice\s+lock|guest\s+shield|master\s+lock)$",
                    re.IGNORECASE
                ),
                "set_voice_lock",
                {"active": True},
                "Master-Only Voice Lock enabled, Sir. Restricting guest voice commands."
            ),
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:disable|deactivate|turn\s+off)\s+(?:the\s+)?(?:voice\s+lock|guest\s+shield|master\s+lock)$",
                    re.IGNORECASE
                ),
                "set_voice_lock",
                {"active": False},
                "Voice lock disabled, Sir. Guest commands permitted."
            ),
            (
                re.compile(r"(?:வாய்ஸ்\s*லாக்கை\s*ஆன்\s*பண்ணு|வாய்ஸ்\s*லாக்\s*ஆன்|கெஸ்ட்\s*ஷீல்ட்\s*ஆன்)", re.IGNORECASE),
                "set_voice_lock",
                {"active": True},
                "மாஸ்டர் வாய்ஸ் லாக் ஆன் பண்ணிட்டேன் Sir."
            ),
            (
                re.compile(r"(?:வாய்ஸ்\s*லாக்கை\s*ஆஃப்\s*பண்ணு|வாய்ஸ்\s*லாக்\s*ஆஃப்|கெஸ்ட்\s*ஷீல்ட்\s*ஆஃப்)", re.IGNORECASE),
                "set_voice_lock",
                {"active": False},
                "வாய்ஸ் லாக் ஆஃப் பண்ணிட்டேன் Sir."
            ),

            # 0.02 Music Track Query (What song is this / Song name)
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:what\s+is\s+(?:the\s+)?song\s+name|what\s+song\s+is\s+this|what\s+is\s+this\s+song|what\s+song\s+is\s+playing|what\s+is\s+playing|song\s+name|song\s+name\s+enna|enna\s+song|indha\s+paattu\s+enna|indha\s+paattin\s+peyar\s+enna)$",
                    re.IGNORECASE
                ),
                "get_current_song_info",
                {},
                "Checking current song details, Sir."
            ),
            (
                re.compile(r"(?:இந்த\s*பாட்டின்\s*பெயர்\s*என்ன|என்ன\s*பாட்டு\s*ஓடுது|பாட்டின்\s*பெயர்\s*என்ன|பாட்டு\s*பெயர்\s*என்ன)", re.IGNORECASE),
                "get_current_song_info",
                {},
                "இப்போ ஓடுற பாட்டின் விவரங்களை பார்க்கிறேன் Sir."
            ),

            # 0.03 Music Control: Next / Different / Vera Song (English & Tamil)
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:next\s+song|next\s+track|different\s+song|another\s+song|change\s+song|vera\s+song|vera\s+edhavadhu\s+song|skip\s+song|skip\s+track)$",
                    re.IGNORECASE
                ),
                "next_track",
                {},
                "Sure Sir, switching to another song for you."
            ),
            (
                re.compile(r"(?:வேற\s*பாட்டு\s*போடு|வேற\s*ஏதாச்சும்\s*பாட்டு|அடுத்த\s*பாட்டு\s*போடு|பாட்டை\s*மாத்து)", re.IGNORECASE),
                "next_track",
                {},
                "கண்டிப்பா Sir, அடுத்த பாட்டை போடுறேன்."
            ),

            # 0.04 Music Play / Pause (English & Tamil)
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:pause\s+music|stop\s+music|pause\s+song|stop\s+song)$",
                    re.IGNORECASE
                ),
                "pause",
                {},
                "Music paused, Sir."
            ),
            (
                re.compile(r"(?:பாட்டை\s*நிறுத்து|பாட்டை\s*பாஸ்\s*பண்ணு|மியூசிக்கை\s*நிறுத்து)", re.IGNORECASE),
                "pause",
                {},
                "இசையை நிறுத்திட்டேன் Sir."
            ),

            # 0.05 Camera / Webcam HUD Preview (English & Tamil)
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?(?:open|show|start|enable|turn\s+on)\s+(?:the\s+)?(?:webcam|camera)(?:\s+feed|\s+preview|\s+now|\s+for\s+me)?$",
                    re.IGNORECASE
                ),
                "open_camera",
                {},
                "Webcam feed is now active on your suit HUD, Sir."
            ),
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?(?:close|hide|stop|disable|turn\s+off)\s+(?:the\s+)?(?:webcam|camera)(?:\s+feed|\s+preview|\s+now|\s+for\s+me)?$",
                    re.IGNORECASE
                ),
                "close_camera",
                {},
                "Webcam preview closed, Sir."
            ),
            (
                re.compile(
                    r"(?:கேமராவை\s*ஓபன்\s*பண்ணு|கேமரா\s*திற|வெப்கேம்\s*ஓபன்\s*பண்ணு|கேமரா\s*ஓபன்\s*பண்ணு)",
                    re.IGNORECASE
                ),
                "open_camera",
                {},
                "கேமரா ஃபீட் ஆன் பண்ணிட்டேன் Sir."
            ),
            (
                re.compile(
                    r"(?:கேமராவை\s*மூடு|கேமரா\s*க்ளோஸ்\s*பண்ணு|வெப்கேம்\s*மூடு|கேமரா\s*மூடு)",
                    re.IGNORECASE
                ),
                "close_camera",
                {},
                "கேமரா க்ளோஸ் பண்ணிட்டேன் Sir."
            ),

            # 0.06 Live Screen Vision & Optical Question Reading (English, Tamil & Tanglish)
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?(?:read|explain|tell\s+me\s+about|what\s+is\s+the\s+question\s+on|what\s+question\s+is\s+on|what\s+is\s+on)\s+(?:the\s+|my\s+)?(?:screen|display|monitor)(?:\s+question|\s+code|\s+now)?$",
                    re.IGNORECASE
                ),
                "analyze_screen_with_vision",
                {"question": "Read and explain the exact text, questions, and code visible on the user's screen in detail."},
                "Analyzing what is on your screen right now, Sir."
            ),
            (
                re.compile(
                    r".*(?:code\s+generation|code\s+optimization|explain\s+(?:the\s+)?question|question\s+(?:on\s+)?screen|screen\s+la\s+screenshot|screenshot\s+pannunga\s+screen\s+la|monitor\s+screen|screen\s+visible|is\s+my\s+screen\s+visible|is\s+my\s+monitor\s+visible|is\s+the\s+pdf\s+open|pdf\s+open|quadruples).*",
                    re.IGNORECASE
                ),
                "analyze_screen_with_vision",
                {"question": "Check what is visible on the user's screen or monitor, confirm if PDF or document is open, and explain the displayed code/table."},
                "உங்க மானிட்டர் ஸ்கிரீனை பார்க்கிறேன் Sir. அங்க இருக்கிறதை படிச்சு உடனே சொல்றேன்."
            ),
            (
                re.compile(
                    r"(?:ஸ்கிரீன்ல\s*தெரியுற\s*(?:அந்த\s*)?கொஸ்டின்|ஸ்கிரீன்ல\s*என்ன\s*கொஸ்டின்\s*இருக்கு|என்\s*ஸ்கிரீன்ல\s*என்ன\s*இருக்கு|ஸ்கிரீன்ல\s*இருக்கிறத\s*படி|ஸ்கிரீன்ல\s*என்ன\s*இருக்குன்னு\s*படி|இந்த\s*கொஸ்டினை\s*எக்ஸ்பிளைன்\s*பண்ணு|ஸ்கிரீன்\s*தெரியுதா|ஸ்கிரீனை\s*படி|கொஸ்டின்\s*படி|படிக்கலாமா|விசிபிளா\s*இருக்கா|மானிட்டர்ல\s*இருக்கிறது|மானிட்டர்\s*ஸ்கிரீன்|ஸ்கிரீன்\s*ஷேரிங்\s*பண்ணிருக்கேன்|அதுல\s*பாரு|PDF\s*ஓபன்\s*பண்ணி\s*வச்சிருக்கேன்|அது\s*ஓபன்\s*ஆகுதா|PDF\s*தெரியுதா)",
                    re.IGNORECASE
                ),
                "analyze_screen_with_vision",
                {"question": "Confirm what document or PDF is open on the user's monitor and explain the contents and tables visible."},
                "ஆமாம் Sir! உங்க மானிட்டர் ஸ்கிரீன் எனக்கு நேரடியா தெரியுது. அங்க ஓபன் ஆகியிருக்கிறதை உடனே விளக்குறேன்."
            ),

            # 0.07 Live Real-Time Clock, Date & Day Telemetry (English, Tamil & Tanglish)
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:what\s+is\s+the\s+time|what\s+time\s+is\s+it|tell\s+me\s+the\s+time|current\s+time|what\s+is\s+the\s+date|what\s+day\s+is\s+it|what\s+is\s+today's\s+date|what's\s+the\s+time|time\s+please)$",
                    re.IGNORECASE
                ),
                "get_system_time",
                {},
                "Checking the exact system clock for you, Sir."
            ),
            (
                re.compile(
                    r"(?:time\s*enna|டைம்\s*என்ன|மணி\s*என்ன|இப்போ\s*மணி\s*என்ன|மணி\s*என்ன\s*ஆகுது|நேரம்\s*என்ன|தேதி\s*என்ன|இன்னைக்கு\s*என்ன\s*தேதி|இன்னைக்கு\s*என்ன\s*கிழமை|date\s*enna|today\s*date|மணி\s*இப்போ)",
                    re.IGNORECASE
                ),
                "get_system_time",
                {},
                "சிஸ்டம் நேரத்தை செக் பண்றேன் Sir."
            ),

            # 0.1 System Status & Telemetry (English & Tamil)
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:how\s+are\s+you\s+handling\s+the\s+system|how\s+is\s+the\s+system(?:\s+running|\s+handling|\s+doing)?|how\s+are\s+you\s+handling\s+everything|check\s+(?:the\s+)?system\s+(?:status|health)|system\s+(?:status|health)\s+(?:check|report|enna)|how\s+is\s+everything\s+running|what\s+is\s+my\s+cpu\s+usage|cpu\s+usage|system\s+cpu|ram\s+usage|show\s+cpu\s+usage|get\s+system\s+telemetry|system\s+telemetry)$",
                    re.IGNORECASE
                ),
                "get_system_telemetry",
                {},
                "System vitals are optimal, Sir. All cores and memory are running smoothly."
            ),
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:what\s+is\s+the\s+(?:system\s+)?battery|check\s+(?:the\s+)?(?:system\s+)?battery|(?:system\s+)?battery\s+status|how\s+much\s+battery|battery\s+percentage)$",
                    re.IGNORECASE
                ),
                "get_system_telemetry",
                {},
                "Checking battery and system telemetry, Sir."
            ),
            (
                re.compile(
                    r"^(?:(?:ப்ளீஸ்\s*)?(?:சிஸ்டம்\s*எப்படி\s*இருக்கு|சிஸ்டம்\s*ஸ்டேட்டஸ்|ஹெல்த்\s*எப்படி\s*இருக்கு))$",
                    re.IGNORECASE
                ),
                "get_system_telemetry",
                {},
                "சிஸ்டம் ரொம்ப நல்லா இயங்குது Sir. CPU மற்றும் மெமரி எல்லாமே நார்மலா இருக்கு!"
            ),

            # 0.08 Holographic Knowledge Canvas & 16-Mark University Study Guides (English, Tamil, Tanglish)
            (
                re.compile(
                    r"(?:(?:ஒரு\s*)?பெனட்ரேஷன்\s*டெஸ்டிங்|penetration\s*testing|vapt|ethical\s*hacking).*(?:16\s*(?:mark|marks)|டீடைல்டு|detailed|summary|guide|study\s*guide|separate\s*parts|advantages|disadvantages|100.*line|நூறு.*வரி|பத்தி\s*ஒரு)",
                    re.IGNORECASE
                ),
                "get_exam_study_guide",
                {"topic": "Penetration Testing", "marks": 16, "subject": "Cyber Security & Ethical Hacking"},
                "Sir, I have projected the complete 16-mark Penetration Testing master study guide onto your HUD canvas."
            ),
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:give|generate|create|show|explain|project)\s+(?:me\s+)?(?:a\s+)?16\s*marks?\s+(?:answer|guide|study\s*guide|exam\s*answer)\s+(?:for|on|about)\s+(?P<topic>[a-zA-Z0-9_\-\.\s]+?)$",
                    re.IGNORECASE
                ),
                "get_exam_study_guide",
                {"marks": 16},
                "Projecting the 16-mark study guide onto your HUD canvas right now, Sir."
            ),
            (
                re.compile(
                    r"(?:inga\s*(?:oru\s*)?screen\s*open\s*panni|hud\s*la\s*kaami|canvas\s*la\s*kaami|screen\s*la\s*kaami\s*unnode\s*voice\s*laye|project\s*(?:knowledge\s*)?canvas|open\s*knowledge\s*canvas)",
                    re.IGNORECASE
                ),
                "get_exam_study_guide",
                {"topic": "Penetration Testing", "marks": 16},
                "கண்டிப்பா Sir! நம்ம ஸ்பைடர்-சூட் HUD கேன்வாஸ்ல முழு 16-மார்க் ஆன்சரையும் உடனே ப்ரோஜெக்ட் பண்றேன்."
            ),
            (
                re.compile(
                    r"(?:16\s*மார்க்குக்கு|16\s*mark|16\s*marks).*(?:ஆன்சர்|answer|எழுதணும்|வேணும்)",
                    re.IGNORECASE
                ),
                "get_exam_study_guide",
                {"topic": "Penetration Testing", "marks": 16},
                "16 மார்க்குக்கு ஏத்த விரிவான மாஸ்டர் ஸ்டடி கைடை HUD-ல ப்ரோஜெக்ட் பண்ணிட்டேன் Sir!"
            ),
            (
                re.compile(
                    r"(?:detail(?:ed)?(?:\s+ah)?\s*ketten|separate\s*parts.*advantages.*disadvantages|advantages.*disadvantages.*(?:ellame|sethi|kudu|podu)|detailed\s*(?:ah)?\s*paragraph)",
                    re.IGNORECASE
                ),
                "get_exam_study_guide",
                {"topic": "Penetration Testing", "marks": 16, "subject": "Cyber Security & Ethical Hacking"},
                "Sir, I have prepared the complete detailed academic answer with separate parts, advantages, and disadvantages on your HUD canvas."
            ),

            # 1. New Tab (English & Tamil)
            (
                re.compile(r"^(?:please\s+)?(?:open\s+(?:a\s+)?new\s+tab|new\s+tab|create\s+(?:a\s+)?new\s+tab)$", re.IGNORECASE),
                "open_new_tab",
                {},
                "Opening a new browser tab right away, Sir."
            ),
            (
                re.compile(r"(?:புது\s*டேப்\s*ஓபன்\s*பண்ணு|புது\s*டேப்|டேப்\s*ஓபன்\s*பண்ணு)", re.IGNORECASE),
                "open_new_tab",
                {},
                "கண்டிப்பா Sir, புது டேப் ஓபன் பண்ணிட்டேன்."
            ),

            # 2. Close Tab (English & Tamil)
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?(?:close|exit|terminate|kill)\s+(?:that\s+|the\s+)?(?:already\s+opened\s+|running\s+|active\s+)?game(?:\s+for\s+me|\s+now)?$",
                    re.IGNORECASE
                ),
                "close_app",
                {"app_name": "game"},
                "Closing active game processes right away, Sir."
            ),
            (
                re.compile(
                    r"(?:கேமை\s*க்ளோஸ்\s*பண்ணு|கேம்\s*மூடு|கேமை\s*மூடு)",
                    re.IGNORECASE
                ),
                "close_app",
                {"app_name": "game"},
                "கேமை க்ளோஸ் பண்ணிட்டேன் Sir."
            ),
            (
                re.compile(r"^(?:please\s+)?(?:close\s+(?:the\s+|this\s+|active\s+)?tab|close\s+tab|exit\s+tab)$", re.IGNORECASE),
                "close_tab",
                {},
                "Closing active tab."
            ),
            (
                re.compile(r"(?:டேப்\s*க்ளோஸ்\s*பண்ணு|டேப்\s*மூடு|இந்த\s*டேப்\s*மூடு)", re.IGNORECASE),
                "close_tab",
                {},
                "டேப் க்ளோஸ் பண்ணிட்டேன், Sir."
            ),

            # 3. Reopen Closed Tab
            (
                re.compile(r"^(?:please\s+)?(?:reopen\s+(?:closed\s+)?tab|restore\s+(?:last\s+)?tab|undo\s+close\s+tab)$", re.IGNORECASE),
                "reopen_closed_tab",
                {},
                "Reopening the last closed tab."
            ),
            (
                re.compile(r"(?:மூடிய\s*டேப்பை\s*திற|பழைய\s*டேப்\s*திற)", re.IGNORECASE),
                "reopen_closed_tab",
                {},
                "கடைசியா மூடிய டேப்பை திரும்ப ஓபன் பண்ணிட்டேன், Sir."
            ),

            # 4. Switch / Next / Previous / Numbered Tab
            (
                re.compile(
                    r"^(?:(?:yeah|yes|okay|ok|cool|perfect|so|now|then|this\s+is\s+the\s+first\s+one)\s*[\.,]?\s*)*"
                    r"(?:(?:hey\s+friday|friday|spidy|spidey|appu)\s*,?\s*)?"
                    r"(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?"
                    r"(?:(?:move|switch|go|open)\s+(?:to\s+)?(?:the\s+)?(?P<direction>first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|[1-9])(?:st|nd|rd|th)?\s+tab(?:\s+(?:in|on)\s+(?:this\s+screen|screen|chrome|here))?|"
                    r"(?P<direction2>first|second|third|fourth|fifth|[1-9])(?:st|nd|rd|th)?\s+tab(?:\s+(?:in|on)\s+(?:this\s+screen|screen|chrome|here))?)$",
                    re.IGNORECASE
                ),
                "switch_browser_tab",
                {},
                "Switched tab, Sir."
            ),
            (
                re.compile(
                    r"^(?:(?:yeah|yes|okay|ok|cool|perfect|so|now|then|this\s+is\s+the\s+first\s+one)\s*[\.,]?\s*)*"
                    r"(?:(?:hey\s+friday|friday|spidy|spidey|appu)\s*,?\s*)?"
                    r"(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?"
                    r"(?:(?:move|switch|go|open|change)\s+(?:to\s+)?(?:the\s+)?next(?:\s+tab)?(?:\s+(?:in|on)\s+(?:this\s+screen|screen|chrome|here))?|"
                    r"next\s+tab(?:\s+(?:in|on)\s+(?:this\s+screen|screen|chrome|here))?|"
                    r"switch\s+to\s+next\s+tab(?:\s+(?:in|on)\s+(?:this\s+screen|screen|chrome|here))?|"
                    r"open\s+(?:the\s+)?next\s+tab(?:\s+(?:in|on)\s+(?:this\s+screen|screen|chrome|here))?|"
                    r"tab)$",
                    re.IGNORECASE
                ),
                "switch_browser_tab",
                {"direction": "next"},
                "Switched to next tab, Sir."
            ),
            (
                re.compile(
                    r"^(?:(?:yeah|yes|okay|ok|cool|perfect|so|now|then)\s*[\.,]?\s*)*"
                    r"(?:(?:hey\s+friday|friday|spidy|spidey|appu)\s*,?\s*)?"
                    r"(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?"
                    r"(?:(?:move|switch|go|open|change)\s+(?:to\s+)?(?:the\s+)?previous(?:\s+tab)?(?:\s+(?:in|on)\s+(?:this\s+screen|screen|chrome|here))?|"
                    r"previous\s+tab(?:\s+(?:in|on)\s+(?:this\s+screen|screen|chrome|here))?|"
                    r"prev\s+tab|"
                    r"switch\s+to\s+previous\s+tab)$",
                    re.IGNORECASE
                ),
                "switch_browser_tab",
                {"direction": "previous"},
                "Switched to previous tab, Sir."
            ),
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey|appu)\s*,?\s*)?"
                    r"(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?"
                    r"(?:open\s+(?:the\s+)?another\s+chrome|switch\s+to\s+(?:the\s+)?(?:other|another)\s+chrome|open\s+(?:the\s+)?chrome\s+account)$",
                    re.IGNORECASE
                ),
                "switch_browser_tab",
                {"direction": "next", "browser": "another chrome"},
                "Switching to the other Chrome window, Sir."
            ),
            (
                re.compile(r"(?:அடுத்த\s*டேப்|முந்தைய\s*டேப்)", re.IGNORECASE),
                "switch_browser_tab",
                {"direction": "next"},
                "டேப் மாத்திட்டேன், Sir."
            ),

            # 5. Fast App Launcher: YouTube (Reuses Active Browser Tab or Opens New Tab)
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey|machan|bro|appu|suit)\s*[,:]?\s*)?(?:please\s+)?(?:(?:can\s+(?:i|you)\s+)?(?:open\s+(?:the\s+)?(?:youtube|yt)|youtube\s+open|launch\s+(?:the\s+)?(?:youtube|yt)|open\s+yt))\s+(?:in\s+(?:a\s+|the\s+)?(?:new|fresh)\s+tab|(?:new|fresh)\s+tab)$",
                    re.IGNORECASE
                ),
                "open_youtube_search",
                {"query": "", "new_tab": True},
                "Opening YouTube in a new tab, Sir!"
            ),
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey|machan|bro|appu|suit)\s*[,:]?\s*)?(?:please\s+)?(?:can\s+(?:i|you)\s+)?(?:open\s+(?:the\s+)?(?:youtube|yt)|youtube\s+open|launch\s+(?:the\s+)?(?:youtube|yt)|open\s+yt)$",
                    re.IGNORECASE
                ),
                "open_youtube_search",
                {"query": "", "new_tab": False},
                "Opening YouTube, Sir!"
            ),
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:(?:but\s+)?(?:it\s+|that\s+)?(?:was|is)\s+not\s+(?:opened|open)|(?:there\s+is\s+)?no\s+(?:youtube|tab|browser)\s+(?:is\s+)?(?:opened|open)|(?:youtube|yt)\s+(?:is\s+not|was\s+not|didn\'t)\s+(?:opened|open))$",
                    re.IGNORECASE
                ),
                "open_youtube_search",
                {"query": "", "new_tab": True},
                "Opening YouTube in a fresh tab for you right now, Sir!"
            ),
            (
                re.compile(
                    r"^(?:please\s+)?(?:can\s+(?:i|you)\s+)?(?:could\s+you\s+)?(?:open\s+(?:the\s+)?(?:youtube|yt)\s+(?:with|for)\s+|play\s+|search\s+(?:for\s+)?)(?:the\s+)?(?P<query>.+?)(?:\s+song)?(?:\s+(?:in|on)\s+(?:the\s+)?(?:youtube|yt))(?:\s+(?:in\s+(?:a\s+|the\s+)?new\s+tab|new\s+tab))?$",
                    re.IGNORECASE
                ),
                "open_youtube_search",
                {"new_tab": False},
                "Searching and opening that song on YouTube, Sir."
            ),
            (
                re.compile(
                    r"^(?:please\s+)?(?:can\s+(?:i|you)\s+)?(?:could\s+you\s+)?open\s+(?:the\s+)?(?:youtube|yt)\s+(?:with|for)\s+(?:the\s+)?(?P<query>.+?)(?:\s+song)?$",
                    re.IGNORECASE
                ),
                "open_youtube_search",
                {"new_tab": False},
                "Opening YouTube with that song, Sir."
            ),
            (
                re.compile(
                    r"^(?:please\s+)?(?:can\s+you\s+)?(?:could\s+you\s+)?remove\s+that\s+and\s+search\s+(?:for\s+)?(?:the\s+)?(?P<query>.+?)(?:\s+song)?$",
                    re.IGNORECASE
                ),
                "open_youtube_search",
                {"new_tab": False},
                "Navigating to that song in the active tab, Sir."
            ),
            (
                re.compile(
                    r"^(?:why\s+are\s+you\s+opening\s+the\s+separate\s+browser.*|don't\s+create\s+(?:the\s+|a\s+)?new\s+tab.*|search\s+it\s+in\s+the\s+same.*)$",
                    re.IGNORECASE
                ),
                "navigate_active_tab",
                {"url": "https://www.youtube.com"},
                "Understood Sir. Navigating within the existing tab without opening new tabs."
            ),
            (
                re.compile(r"(?:புது\s*டேப்ல\s*)?(?:யூடியூப்\s*ஓபன்\s*பண்ணு|யூடியூப்\s*திற|youtube\s*open\s*pannu)", re.IGNORECASE),
                "open_youtube_search",
                {"query": "", "new_tab": False},
                "இதோ YouTube ஓபன் பண்ணிட்டேன், Sir!"
            ),

            # 5.1. Fast Agent Launcher: LinkedIn Creator Agent Studio
            (
                re.compile(
                    r"^(?:please\s+)?(?:(?:appu|appo|then|hey\s+friday|friday|spidy|spidey|machan|bro)\s*,?\s*)?(?:(?:open|launch|start|show)\s+(?:the\s+)?(?:linkedin|linkin|lingan)\s+(?:agent|ajan|drawer|studio)|(?:linkedin|linkin|lingan)\s+(?:agent|ajan|drawer|studio)\s*(?:open|open\s*pannu|start|launch)?)$",
                    re.IGNORECASE
                ),
                "open_linkedin_drawer",
                {"tab": "studio"},
                "Opening LinkedIn Creator Studio, Sir!"
            ),
            (
                re.compile(r"(?:லிங்கின்\s*ஏஜென்ட்|லிங்க்ட்இன்\s*ஏஜென்ட்|லிங்கின்\s*ஏஜென்ட்\s*ஓபன்|லிங்க்ட்இன்\s*ஏஜென்ட்\s*ஓபன்|லிங்கன்\s*ஏஜென்ட்)", re.IGNORECASE),
                "open_linkedin_drawer",
                {"tab": "studio"},
                "இதோ LinkedIn ஏஜென்ட்டை ஓபன் பண்ணிட்டேன், Sir!"
            ),

            # 5.1b. Fast App Launcher: LinkedIn App (Web Application / Account)
            (
                re.compile(
                    r"^(?:please\s+)?(?:can\s+you\s+)?(?:could\s+you\s+)?(?:access|open|launch|start|run|show)\s+(?:my\s+|the\s+)?(?:linkedin|linkin|lingan)(?:\s+(?:app|application|account|profile|website|site|for\s+me|now))?$|"
                    r"^(?:can\s+you\s+access\s+my\s+linkedin|access\s+my\s+linkedin|open\s+my\s+linkedin)$|"
                    r"^(?:linkedin|linkin|lingan)\s*(?:app|application|account)?\s*(?:access|open|open\s*pannu|start|launch)$",
                    re.IGNORECASE
                ),
                "open_app",
                {"app_name": "linkedin"},
                "Accessing your LinkedIn account in the browser, Sir."
            ),
            (
                re.compile(r"(?:லிங்கின்\s*ஆப்\s*ஓபன்\s*பண்ணு|லிங்கின்\s*ஓபன்\s*பண்ணு|லிங்க்ட்இன்\s*ஓபன்\s*பண்ணு|லிங்க்ட்இன்\s*ஆப்\s*ஓபன்\s*பண்ணு)", re.IGNORECASE),
                "open_app",
                {"app_name": "linkedin"},
                "இதோ LinkedIn ஆப் ஓபன் பண்ணிட்டேன், Sir!"
            ),

            # 5.2. Fast Agent Launcher: GitHub DevOps Agent
            (
                re.compile(
                    r"^(?:please\s+)?(?:(?:appu|appo|then|hey\s+friday|friday|spidy|spidey|machan|bro)\s*,?\s*)?(?:(?:open|launch|start|show)\s+(?:the\s+)?(?:github|githa\s*boy|gita\s*boy|githup)\s+(?:agent|ajan|drawer|studio)|(?:github|githa\s*boy|gita\s*boy|githup)\s+(?:agent|ajan|drawer|studio)\s*(?:open|open\s*pannu|start|launch)?)$",
                    re.IGNORECASE
                ),
                "open_github_drawer",
                {"tab": "devops"},
                "Opening GitHub DevOps Agent suite, Sir!"
            ),
            (
                re.compile(r"(?:கிட்ஹப்\s*ஏஜென்ட்|கிட்ஹப்\s*ஏஜென்ட்\s*ஓபன்|கிட்டப்\s*ஏஜென்ட்|கிதுப்\s*ஏஜென்ட்)", re.IGNORECASE),
                "open_github_drawer",
                {"tab": "devops"},
                "கண்டிப்பா Sir, இதோ GitHub ஏஜென்ட்டை ஓபன் பண்ணிட்டேன்!"
            ),

            # 5.2b. Fast App Launcher: GitHub App / Website
            (
                re.compile(
                    r"^(?:please\s+)?(?:can\s+you\s+)?(?:could\s+you\s+)?(?:open|launch|start|run)\s+(?:the\s+)?(?:github|githa\s*boy|gita\s*boy|githup)(?:\s+(?:app|application|website|site|for\s+me|now))?$|"
                    r"^(?:github|githa\s*boy|gita\s*boy|githup)\s*(?:app|application)?\s*(?:open|open\s*pannu|start|launch)$",
                    re.IGNORECASE
                ),
                "open_app",
                {"app_name": "github"},
                "Opening GitHub, Sir."
            ),
            (
                re.compile(r"(?:கிட்ஹப்\s*ஓபன்\s*பண்ணு|கிட்ஹப்\s*ஆப்\s*ஓபன்\s*பண்ணு)", re.IGNORECASE),
                "open_app",
                {"app_name": "github"},
                "கிட்ஹப் ஓபன் பண்ணிட்டேன், Sir."
            ),

            # 5.3. Fast Agent Launcher: Code Intelligence Agent
            (
                re.compile(
                    r"^(?:please\s+)?(?:(?:appu|appo|then|hey\s+friday|friday|spidy|spidey|machan|bro)\s*,?\s*)?(?:(?:open|launch|start|show)\s+(?:the\s+)?code\s+(?:agent|ajan|drawer|studio)|code\s+(?:agent|ajan|drawer|studio)\s*(?:open|open\s*pannu|start|launch)?)$",
                    re.IGNORECASE
                ),
                "open_code_drawer",
                {},
                "Opening Code Intelligence Agent, Sir!"
            ),
            (
                re.compile(r"(?:கோட்\s*ஏஜென்ட்|கோட்\s*ஏஜென்ட்\s*ஓபன்)", re.IGNORECASE),
                "open_code_drawer",
                {},
                "இதோ Code Intelligence ஏஜென்ட்டை ஓபன் பண்ணிட்டேன், Sir!"
            ),

            # 5.4. Fast Agent Launcher: Knowledge & Document Ingestion Agent
            (
                re.compile(
                    r"^(?:please\s+)?(?:(?:appu|appo|then|hey\s+friday|friday|spidy|spidey|machan|bro)\s*,?\s*)?(?:(?:open|launch|start|show)\s+(?:the\s+)?(?:knowledge|rag|document|vault)\s+(?:agent|ajan|drawer|studio)|(?:knowledge|rag|document|vault)\s+(?:agent|ajan|drawer|studio)\s*(?:open|open\s*pannu|start|launch)?)$",
                    re.IGNORECASE
                ),
                "open_rag_drawer",
                {},
                "Opening Document Ingestion & Knowledge Vault Studio, Sir!"
            ),
            (
                re.compile(r"(?:நாலேஜ்\s*ஏஜென்ட்|டாக்குமெண்ட்\s*ஏஜென்ட்|நாலேஜ்\s*ஏஜென்ட்\s*ஓபன்|வால்ட்\s*ஏஜென்ட்)", re.IGNORECASE),
                "open_rag_drawer",
                {},
                "இதோ Document & Knowledge Vault ஏஜென்ட்டை ஓபன் பண்ணிட்டேன், Sir!"
            ),

            # 5.5. Fast Agent Launcher: Self-Healing Sentinel Agent
            (
                re.compile(
                    r"^(?:please\s+)?(?:(?:appu|appo|then|hey\s+friday|friday|spidy|spidey|machan|bro)\s*,?\s*)?(?:(?:open|launch|start|show)\s+(?:the\s+)?(?:healing|sentinel|self\s*healing)\s+(?:agent|ajan|drawer)|(?:healing|sentinel|self\s*healing)\s+(?:agent|ajan|drawer)\s*(?:open|open\s*pannu|start|launch)?)$",
                    re.IGNORECASE
                ),
                "open_healing_drawer",
                {},
                "Opening Spider-Sense Self-Healing Agent, Sir!"
            ),
            (
                re.compile(r"(?:ஹீலிங்\s*ஏஜென்ட்|சென்டினல்\s*ஏஜென்ட்|ஹீலிங்\s*ஏஜென்ட்\s*ஓபன்|செல்ப்\s*ஹீலிங்)", re.IGNORECASE),
                "open_healing_drawer",
                {},
                "இதோ Self-Healing Sentinel ஏஜென்ட்டை ஓபன் பண்ணிட்டேன், Sir!"
            ),

            # 5.6. Fast Agent Launcher: Mail Monitoring & Triage Agent
            (
                re.compile(
                    r"^(?:please\s+)?(?:(?:appu|appo|then|hey\s+friday|friday|spidy|spidey|machan|bro)\s*,?\s*)?(?:(?:open|launch|start|show)\s+(?:the\s+)?(?:mail|email|inbox)\s+(?:agent|ajan|drawer)|(?:mail|email|inbox)\s+(?:agent|ajan|drawer)\s*(?:open|open\s*pannu|start|launch)?)$",
                    re.IGNORECASE
                ),
                "open_mail_drawer",
                {"filter": "urgent"},
                "Opening Mail Intelligence & Priority Triage Studio, Sir!"
            ),
            (
                re.compile(r"(?:மெயில்\s*ஏஜென்ட்|இன்பாக்ஸ்\s*ஏஜென்ட்|மெயில்\s*டிராயர்|ஈமெயில்\s*ஏஜென்ட்)", re.IGNORECASE),
                "open_mail_drawer",
                {"filter": "urgent"},
                "இதோ Mail Intelligence ஏஜென்ட்டை ஓபன் பண்ணிட்டேன், Sir!"
            ),

            # 5.7. Fast Agent Launcher: Career Hunter & Recruiter Pitch Agent
            (
                re.compile(
                    r"^(?:please\s+)?(?:(?:appu|appo|then|hey\s+friday|friday|spidy|spidey|machan|bro)\s*,?\s*)?(?:(?:open|launch|start|show)\s+(?:the\s+)?(?:career|jobs?|pitch|resume|interview)\s+(?:agent|ajan|drawer)|(?:career|jobs?|pitch|resume)\s+(?:agent|ajan|drawer)\s*(?:open|open\s*pannu|start|launch)?)$",
                    re.IGNORECASE
                ),
                "open_career_drawer",
                {"tab": "pipeline"},
                "Opening Career Hunter & Opportunity Acquisition Agent, Sir!"
            ),
            (
                re.compile(
                    r"^(?:please\s+)?(?:(?:appu|appo|then|hey\s+friday|friday|spidy|spidey|machan|bro)\s*,?\s*)?(?:what\s+(?:is|are)\s+(?:my\s+)?(?:career\s+)?goals?|what\s+is\s+my\s+goal|what\s+do\s+you\s+know\s+about\s+my\s+career|tell\s+me\s+about\s+my\s+career(?:\s+goals?)?|what\s+is\s+my\s+(?:aim|target|ambition)|what\s+(?:are\s+)?my\s+career\s+targets?|my\s+career\s+goals?|.*(?:don't|know nothing).*about\s+my\s+career.*|.*what\s+is\s+my\s+career\s+goal.*)$",
                    re.IGNORECASE
                ),
                "open_career_drawer",
                {"tab": "pipeline"},
                "Sir, your goal is to become an elite Offensive Security & VAPT Engineer, securing a role in Australia under the MATES scheme—targeting Assetnote, Atlassian, and Canva with a ₹50-70 LPA package (or ₹10+ LPA in India), while completing your TATA Cyber Sprint and Winter Arc for your father's independence and your marriage goals."
            ),
            (
                re.compile(r"(?:கரியர்\s*ஏஜென்ட்|ஜாப்\s*ஏஜென்ட்|ரெஸ்யூம்\s*ஏஜென்ட்|கரியர்\s*டிராயர்)", re.IGNORECASE),
                "open_career_drawer",
                {"tab": "pipeline"},
                "இதோ Career Hunter & Recruiter Pitch ஏஜென்ட்டை ஓபன் பண்ணிட்டேன், Sir!"
            ),
            (
                re.compile(
                    r"(?:என்னோட\s*career\s*(?:பத்தி\s*)?(?:உனக்கு|அவங்களுக்கு)?\s*என்ன\s*தெரியும்|என்\s*career\s*(?:பத்தி\s*)?(?:உனக்கு|அவங்களுக்கு)?\s*என்ன\s*தெரியும்|career\s*(?:பத்தி\s*)?(?:உனக்கு|அவங்களுக்கு)?\s*என்ன\s*தெரியும்|என்னோட\s*career\s*goal\s*என்ன|என்னோட\s*லட்சியம்\s*என்ன|என்\s*லட்சியம்\s*என்ன|என்னோட\s*கோல்\s*என்ன|என்\s*கோல்\s*என்ன|career\s*goal\s*(?:என்ன|சொல்லு))",
                    re.IGNORECASE
                ),
                "open_career_drawer",
                {"tab": "pipeline"},
                "Sir, உங்க லட்சியம் ஒரு முன்னணி Offensive Security & VAPT நிபுணரா ஆகுறது! ஆஸ்திரேலியா MATES scheme மூலமா Assetnote, Atlassian, Canva போன்ற டாப் கம்பெனிகள்ல ₹50-70 LPA பேக்கேஜ்ல செட்டில் ஆகுறதும், நம்ம TATA Cyber Sprint மற்றும் Winter Arc முடிச்சு, உங்க அப்பாவுக்கு முழு நிதி ஆதரவு கொடுத்து நீங்க காதலிக்கிற பெண்ணை திருமணம் செஞ்சுக்கிறதும் தான் உங்க முக்கிய குறிக்கோள் Sir!"
            ),

            # 5.8. Fast Agent Launcher: Cybersecurity & VAPT Offensive Recon Agent
            (
                re.compile(
                    r"^(?:please\s+)?(?:(?:appu|appo|then|hey\s+friday|friday|spidy|spidey|machan|bro)\s*,?\s*)?(?:(?:open|launch|start|show)\s+(?:the\s+)?(?:vapt|pentest|penetration\s*testing|offensive\s*security|cyber|cybersecurity|recon)\s+(?:agent|ajan|drawer|suite)|(?:vapt|pentest|recon)\s+(?:agent|ajan|drawer)\s*(?:open|open\s*pannu|start|launch)?)$",
                    re.IGNORECASE
                ),
                "open_vapt_drawer",
                {"tab": "recon"},
                "Opening Cybersecurity & VAPT Offensive Recon Suite, Sir!"
            ),
            (
                re.compile(r"(?:பென்டெஸ்ட்\s*ஏஜென்ட்|சைபர்\s*செக்யூரிட்டி\s*ஏஜென்ட்|விஏபிடி\s*ஏஜென்ட்|செக்யூரிட்டி\s*ஏஜென்ட்)", re.IGNORECASE),
                "open_vapt_drawer",
                {"tab": "recon"},
                "இதோ Cybersecurity & VAPT Offensive Recon ஏஜென்ட்டை ஓபன் பண்ணிட்டேன், Sir!"
            ),

            # 5.8.1. Autonomous Bug Bounty Scope & Asset Recon Engine
            (
                re.compile(
                    r"^(?:please\s+)?(?:(?:appu|appo|then|hey\s+friday|friday|spidy|spidey|machan|bro)\s*,?\s*)?(?:(?:run|start|execute|launch|open)\s+(?:the\s+)?(?:bounty|bug\s*bounty|scope|asset)\s*(?:recon|scan|discovery)?|(?:bounty|bug\s*bounty)\s*(?:recon|scan)\s*(?:run|start|open|open\s*pannu)?)$",
                    re.IGNORECASE
                ),
                "open_vapt_drawer",
                {"tab": "bounty"},
                "Initiating Assetnote-grade bug bounty scope reconnaissance, Sir!"
            ),
            (
                re.compile(r"(?:பவுண்டி\s*ரீகான்|பவுண்டி\s*ஸ்கேன்|ஸ்கோப்\s*ரீகான்|பக்\s*பவுண்டி)", re.IGNORECASE),
                "open_vapt_drawer",
                {"tab": "bounty"},
                "பவுண்டி ஸ்கோப் ரீகானை துவக்குகிறேன், Sir!"
            ),

            # 5.8.2. Automated PTES / 16-Mark Lab Walkthrough Scribe
            (
                re.compile(
                    r"^(?:please\s+)?(?:(?:appu|appo|then|hey\s+friday|friday|spidy|spidey|machan|bro)\s*,?\s*)?(?:(?:generate|create|open|show|write)\s+(?:the\s+)?(?:lab|ptes|pentest|tryhackme|portswigger)\s*(?:writeup|write\s*up|walkthrough|scribe)?|(?:lab|ptes)\s*(?:writeup|walkthrough)\s*(?:open|create|generate)?)$",
                    re.IGNORECASE
                ),
                "open_vapt_drawer",
                {"tab": "writeup"},
                "Opening TryHackMe and PortSwigger PTES Lab Scribe Studio, Sir!"
            ),
            (
                re.compile(r"(?:லேப்\s*ரைட்\s*அப்|லேப்\s*வால்க்த்ரூ|பிடிஇஎஸ்\s*ரைட்\s*அப்|ஸ்கிரைப்\s*ஸ்டுடியோ)", re.IGNORECASE),
                "open_vapt_drawer",
                {"tab": "writeup"},
                "இதோ PTES லேப் ரைட்-அப் ஸ்டுடியோவை ஓபன் செய்கிறேன், Sir!"
            ),

            # 5.8.3. Git Pre-Commit Zero-Trust Secret Shield Scanner
            (
                re.compile(
                    r"^(?:please\s+)?(?:(?:appu|appo|then|hey\s+friday|friday|spidy|spidey|machan|bro)\s*,?\s*)?(?:(?:scan|audit|check|verify|run)\s+(?:the\s+)?(?:secrets?|secret\s*shield|git\s*secrets?|credentials?|leaks?)|(?:secret\s*shield|secret\s*scan)\s*(?:run|start|check)?)$",
                    re.IGNORECASE
                ),
                "open_vapt_drawer",
                {"tab": "secrets"},
                "Running Zero-Trust Git Secret Shield & Shannon Entropy audit, Sir!"
            ),
            (
                re.compile(r"(?:சீக்ரெட்\s*ஷீல்ட்|சீக்ரெட்\s*ஸ்கேன்|கிரெடென்ஷியல்\s*செக்)", re.IGNORECASE),
                "open_vapt_drawer",
                {"tab": "secrets"},
                "ஜீரோ-டிரஸ்ட் சீக்ரெட் ஷீல்ட் ஆடிட்டை துவக்குகிறேன், Sir!"
            ),

            # 5.8.4. Winter Arc TATA Cybersecurity Virtual Internship Sprint
            (
                re.compile(
                    r"^(?:please\s+)?(?:(?:appu|appo|then|hey\s+friday|friday|spidy|spidey|machan|bro)\s*,?\s*)?(?:(?:check|show|open|view|track)\s+(?:the\s+)?(?:tata\s*(?:internship|sprint|simulation)|winter\s*arc\s*(?:sprint|syllabus|streak))|(?:tata|winter\s*arc)\s*(?:status|progress|sprint)?)$",
                    re.IGNORECASE
                ),
                "open_career_drawer",
                {"tab": "winterarc"},
                "Projecting Winter Arc TATA Cybersecurity Internship sprint progress, Sir!"
            ),
            (
                re.compile(r"(?:டாடா\s*இன்டர்ன்ஷிப்|வின்டர்\s*ஆர்க்\s*ஸ்பிரிண்ட்|டாடா\s*சைபர்)", re.IGNORECASE),
                "open_career_drawer",
                {"tab": "winterarc"},
                "வின்டர் ஆர்க் டாடா இன்டர்ன்ஷிப் நிலவரத்தை காட்டுகிறேன், Sir!"
            ),

            # 5.9. Fast Agent Launcher: E.D.I.T.H. Vision Sentry & Defense Agent
            (
                re.compile(
                    r"^(?:please\s+)?(?:(?:appu|appo|then|hey\s+friday|friday|spidy|spidey|machan|bro)\s*,?\s*)?(?:(?:open|launch|start|show)\s+(?:the\s+)?(?:sentry|edith|defense|intruder)\s+(?:agent|ajan|drawer)|(?:sentry|edith)\s+(?:agent|ajan|drawer)\s*(?:open|open\s*pannu|start|launch)?)$",
                    re.IGNORECASE
                ),
                "open_sentry_drawer",
                {"tab": "status"},
                "Opening E.D.I.T.H. Vision Sentry & Desk Defense System, Sir!"
            ),
            (
                re.compile(r"(?:சென்ட்ரி\s*ஏஜென்ட்|எடித்\s*ஏஜென்ட்|சென்ட்ரி\s*டிராயர்)", re.IGNORECASE),
                "open_sentry_drawer",
                {"tab": "status"},
                "இதோ E.D.I.T.H. Vision Sentry சிஸ்டத்தை ஓபன் பண்ணிட்டேன், Sir!"
            ),

            # 5.6. Generic Agent Menu & Universal Swarm Hub
            (
                re.compile(r"^(?:please\s+)?(?:(?:appu|appo|then|hey\s+friday|friday|spidy|spidey|machan|bro)\s*,?\s*)?(?:(?:open|show|display|launch|view|check)?\s*(?:agents?\s*(?:menu|drawer|hub|deck|dashboard|swarm)|swarm\s*(?:deck|hub)|all\s+agents(?:\s+status)?)(?:\s*(?:thora|open|kaatu|open\s*pannu|status))?|(?:agent|ajan)\s*(?:open|open\s*pannu))$", re.IGNORECASE),
                "open_agents_hub",
                {"agent": "hub"},
                "Opening Universal Multi-Agent Swarm Hub, Sir!"
            ),
            (
                re.compile(r"(?:எல்லா\s*ஏஜென்ட்|ஏஜென்ட்ஸ்\s*ஹப்|ஸ்வார்ம்\s*டெக்|ஏஜென்ட்\s*டெக்)", re.IGNORECASE),
                "open_agents_hub",
                {"agent": "hub"},
                "இதோ Universal Agent Swarm Hub ஓபன் பண்ணிட்டேன், Sir!"
            ),

            # 6. Fast App Launcher: Chrome / Edge
            (
                re.compile(r"^(?:please\s+)?(?:can\s+you\s+)?(?:open\s+chrome|chrome\s+open|launch\s+chrome)$", re.IGNORECASE),
                "open_app",
                {"app_name": "chrome"},
                "Opening Chrome, Sir."
            ),
            (
                re.compile(r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:please\s+)?(?:can\s+you\s+)?(?:could\s+you\s+)?(?:open|launch|start|run)\s+(?:the\s+)?(?:microsoft\s+edge|edge)(?:\s+browser|\s+app|\s+for\s+me|\s+now)?$", re.IGNORECASE),
                "open_app",
                {"app_name": "Microsoft Edge"},
                "Opening Microsoft Edge, Sir."
            ),
            (
                re.compile(r"(?:குரோம்\s*ஓபன்\s*பண்ணு)", re.IGNORECASE),
                "open_app",
                {"app_name": "chrome"},
                "குரோம் ஓபன் பண்ணிட்டேன், Sir."
            ),

            # 7. Fast App Launcher: WhatsApp
            (
                re.compile(r"^(?:please\s+)?(?:open\s+whatsapp|whatsapp\s+open|launch\s+whatsapp)$", re.IGNORECASE),
                "open_app",
                {"app_name": "whatsapp"},
                "Opening WhatsApp for you."
            ),
            (
                re.compile(r"(?:வாட்ஸ்அப்\s*ஓபன்\s*பண்ணு)", re.IGNORECASE),
                "open_app",
                {"app_name": "whatsapp"},
                "வாட்ஸ்அப் ஓபன் பண்ணிட்டேன், Sir."
            ),

            # 8. Fast App Launcher: Spotify
            (
                re.compile(r"^(?:please\s+)?(?:open\s+spotify|spotify\s+open|launch\s+spotify)$", re.IGNORECASE),
                "open_app",
                {"app_name": "spotify"},
                "Opening Spotify."
            ),
            (
                re.compile(r"(?:ஸ்பாட்டிஃபை\s*ஓபன்\s*பண்ணு)", re.IGNORECASE),
                "open_app",
                {"app_name": "spotify"},
                "ஸ்பாட்டிஃபை ஓபன் பண்ணிட்டேன், Sir."
            ),

            # 9. Fast App Launcher: VS Code
            (
                re.compile(r"^(?:please\s+)?(?:open\s+vs\s*code|open\s+visual\s+studio\s+code|code\s+open)$", re.IGNORECASE),
                "open_app",
                {"app_name": "code"},
                "Opening VS Code."
            ),
            (
                re.compile(r"(?:விஎஸ்\s*கோடு\s*ஓபன்\s*பண்ணு|கோடிங்\s*ஓபன்\s*பண்ணு)", re.IGNORECASE),
                "open_app",
                {"app_name": "code"},
                "விஎஸ் கோடு ஓபன் பண்ணிட்டேன், Sir."
            ),

            # 9.1. Fast App Launcher: Steam / Stream
            (
                re.compile(r"^(?:please\s+)?(?:can\s+you\s+)?(?:open|launch|start|run)\s+(?:the\s+)?(?:steam|stream)(?:\s+app|\s+for\s+me|\s+now)?$", re.IGNORECASE),
                "open_app",
                {"app_name": "Steam"},
                "Opening Steam, Sir."
            ),
            (
                re.compile(r"(?:ஸ்டீம்\s*ஓபன்\s*பண்ணு|ஸ்ட்ரீம்\s*ஆப்\s*ஓபன்\s*பண்ணு)", re.IGNORECASE),
                "open_app",
                {"app_name": "Steam"},
                "ஸ்டீம் ஓபன் பண்ணிட்டேன், Sir."
            ),

            # 9.2. Fast App Launcher: Discord
            (
                re.compile(r"^(?:please\s+)?(?:can\s+you\s+)?(?:open|launch|start|run)\s+(?:the\s+)?discord(?:\s+app|\s+for\s+me|\s+now)?$", re.IGNORECASE),
                "open_app",
                {"app_name": "Discord"},
                "Opening Discord, Sir."
            ),

            # 9.3. Fast App Launcher: Calculator
            (
                re.compile(r"^(?:please\s+)?(?:can\s+you\s+)?(?:open|launch|start|run)\s+(?:the\s+)?(?:calculator|calc)(?:\s+app|\s+for\s+me|\s+now)?$", re.IGNORECASE),
                "open_app",
                {"app_name": "Calculator"},
                "Opening Calculator, Sir."
            ),

            # 9.4. Fast App Launcher: CapCut
            (
                re.compile(r"^(?:please\s+)?(?:can\s+you\s+)?(?:open|launch|start|run)\s+(?:the\s+)?capcut(?:\s+app|\s+for\s+me|\s+now)?$", re.IGNORECASE),
                "open_app",
                {"app_name": "CapCut"},
                "Opening CapCut, Sir."
            ),

            # 9.5. Fast App Launcher: VLC
            (
                re.compile(r"^(?:please\s+)?(?:can\s+you\s+)?(?:open|launch|start|run)\s+(?:the\s+)?(?:vlc|media\s+player)(?:\s+app|\s+for\s+me|\s+now)?$", re.IGNORECASE),
                "open_app",
                {"app_name": "VLC"},
                "Opening VLC media player, Sir."
            ),

            # 9.6. Fast App Launcher: Audacity
            (
                re.compile(r"^(?:please\s+)?(?:can\s+you\s+)?(?:open|launch|start|run)\s+(?:the\s+)?audacity(?:\s+app|\s+for\s+me|\s+now)?$", re.IGNORECASE),
                "open_app",
                {"app_name": "Audacity"},
                "Opening Audacity, Sir."
            ),

            # 9.7. Fast App Launcher: Claude Desktop
            (
                re.compile(r"^(?:please\s+)?(?:can\s+you\s+)?(?:open|launch|start|run)\s+(?:the\s+)?claude(?:\s+app|\s+for\s+me|\s+now)?$", re.IGNORECASE),
                "open_app",
                {"app_name": "Claude"},
                "Opening Claude, Sir."
            ),

            # 9.8. Fast App Launcher: ChatGPT Desktop
            (
                re.compile(r"^(?:please\s+)?(?:can\s+you\s+)?(?:open|launch|start|run)\s+(?:the\s+)?(?:chatgpt|chat\s+gpt)(?:\s+app|\s+for\s+me|\s+now)?$", re.IGNORECASE),
                "open_app",
                {"app_name": "ChatGPT"},
                "Opening ChatGPT, Sir."
            ),

            # 9.9. Fast App Launcher: File Explorer
            (
                re.compile(r"^(?:please\s+)?(?:can\s+you\s+)?(?:open|launch|start|run)\s+(?:the\s+)?(?:file\s+explorer|files|explorer)(?:\s+app|\s+for\s+me|\s+now)?$", re.IGNORECASE),
                "open_app",
                {"app_name": "File Explorer"},
                "Opening File Explorer, Sir."
            ),

            # 10. Volume Up
            (
                re.compile(r"^(?:please\s+)?(?:volume\s+up|increase\s+volume|make\s+it\s+louder|sound\s+up)$", re.IGNORECASE),
                "change_system_volume",
                {"action": "volume_up"},
                "Increasing system volume."
            ),
            (
                re.compile(r"(?:சத்தத்தை\s*கூட்டு|வால்யூம்\s*அப்|சத்தம்\s*அதிகரி)", re.IGNORECASE),
                "change_system_volume",
                {"action": "volume_up"},
                "சத்தத்தை அதிகரிச்சிட்டேன், Sir."
            ),

            # 11. Volume Down
            (
                re.compile(r"^(?:please\s+)?(?:volume\s+down|decrease\s+volume|lower\s+volume|make\s+it\s+quieter|sound\s+down)$", re.IGNORECASE),
                "change_system_volume",
                {"action": "volume_down"},
                "Decreasing system volume."
            ),
            (
                re.compile(r"(?:சத்தத்தை\s*குறை|வால்யூம்\s*டவுன்|சத்தம்\s*குறை)", re.IGNORECASE),
                "change_system_volume",
                {"action": "volume_down"},
                "சத்தத்தை குறைச்சிட்டேன், Sir."
            ),

            # 12. Mute / Unmute
            (
                re.compile(r"^(?:please\s+)?(?:mute|mute\s+volume|mute\s+system|silence)$", re.IGNORECASE),
                "change_system_volume",
                {"action": "mute"},
                "System muted."
            ),
            (
                re.compile(r"^(?:please\s+)?(?:unmute|unmute\s+volume|unmute\s+system)$", re.IGNORECASE),
                "change_system_volume",
                {"action": "unmute"},
                "System unmuted."
            ),
            (
                re.compile(r"(?:மியூட்\s*பண்ணு|அன்மியூட்\s*பண்ணு)", re.IGNORECASE),
                "change_system_volume",
                {"action": "mute"},
                "மியூட் பண்ணிட்டேன், Sir."
            ),

            # 13. Lock Screen / Workstation
            (
                re.compile(r"^(?:please\s+)?(?:lock\s+screen|lock\s+(?:the\s+)?pc|lock\s+workstation|lock\s+computer)$", re.IGNORECASE),
                "lock_workstation",
                {},
                "Locking workstation for your security."
            ),
            (
                re.compile(r"(?:ஸ்கிரீன்\s*லாக்\s*பண்ணு|சிஸ்டம்\s*லாக்\s*பண்ணு)", re.IGNORECASE),
                "lock_workstation",
                {},
                "சிஸ்டமை லாக் பண்ணிட்டேன், Sir."
            ),

            # 14. Screenshot Capture
            (
                re.compile(r"^(?:please\s+)?(?:take\s+(?:a\s+)?screenshot|capture\s+screen|screenshot)$", re.IGNORECASE),
                "take_screenshot",
                {},
                "Captured active screen."
            ),
            (
                re.compile(r"(?:ஸ்கிரீன்ஷாட்\s*எடு|ஸ்கிரீன்ஷாட்\s*போடு)", re.IGNORECASE),
                "take_screenshot",
                {},
                "ஸ்கிரீன்ஷாட் எடுத்துட்டேன், Sir."
            ),

            # 15. Show Desktop / Minimize All
            (
                re.compile(r"^(?:please\s+)?(?:show\s+desktop|minimize\s+all|go\s+to\s+desktop)$", re.IGNORECASE),
                "minimize_all_windows",
                {},
                "Showing desktop."
            ),
            (
                re.compile(r"(?:டெஸ்க்டாப்\s*காட்டு|எல்லாத்தையும்\s*மினிமைஸ்\s*பண்ணு)", re.IGNORECASE),
                "minimize_all_windows",
                {},
                "டெஸ்க்டாப் காட்டிட்டேன், Sir."
            ),

            # 16. Bring Opened Apps to Front / Focus Window
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey|machan|bro)\s*,?\s*)?(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?(?:bring|pull|switch\s+to|show)\s+(?:the\s+)?(?:opened\s+)?(?:apps?|applications?|windows?)\s*(?:into\s+front|to\s+front|in\s+front|front|foreground)?$|"
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey|machan|bro)\s*,?\s*)?(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?(?:bring|pull|switch\s+to|show)\s+(?:apps?|windows?)\s*(?:into\s+front|to\s+front|in\s+front|front|foreground)$|"
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey|machan|bro)\s*,?\s*)?(?:bring|pull)\s+(?:it\s+)?to\s+front$",
                    re.IGNORECASE
                ),
                "focus_window",
                {"query": "opened apps"},
                "Bringing your opened apps to the front, Sir."
            ),
            (
                re.compile(r"(?:ஆப்ஸ்\s*முன்னாடி\s*கொண்டு\s*வா|ஆப்ஸ\s*முன்னாடி\s*வை|விண்டோவ\s*முன்னாடி\s*கொண்டு\s*வா|விண்டோ\s*முன்னாடி)", re.IGNORECASE),
                "focus_window",
                {"query": "opened apps"},
                "இதோ உங்க ஆப்ஸை முன்னாடி கொண்டு வந்துட்டேன், Sir!"
            ),

            # 17. Voice Routine & Suit Modes (Automations)
            (
                re.compile(r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:please\s+)?(?:can\s+you\s+)?(?:activate|start|run|switch\s+to|enable)?\s*(?:the\s+)?(?:work\s+mode|work\s+routine)(?:\s+please|\s+now)?$", re.IGNORECASE),
                "execute_routine",
                {"routine_name": "work"},
                "Activating Work Mode, Sir."
            ),
            (
                re.compile(r"(?:வேலை\s*மோடு|வொர்க்\s*மோட்|வொர்க்\s*மோடு)", re.IGNORECASE),
                "execute_routine",
                {"routine_name": "work"},
                "Work Mode ஆக்டிவேட் பண்ணிட்டேன், Sir."
            ),
            (
                re.compile(r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:please\s+)?(?:can\s+you\s+)?(?:activate|start|run|switch\s+to|enable)?\s*(?:the\s+)?(?:gaming\s+mode|game\s+mode|gaming\s+routine)(?:\s+please|\s+now)?$", re.IGNORECASE),
                "execute_routine",
                {"routine_name": "gaming"},
                "Activating Gaming Mode, Sir."
            ),
            (
                re.compile(r"(?:கேமிங்\s*மோடு|கேமிங்\s*மோட்|கேம்\s*மோடு)", re.IGNORECASE),
                "execute_routine",
                {"routine_name": "gaming"},
                "Gaming Mode ஆக்டிவேட் பண்ணிட்டேன், Sir."
            ),
            (
                re.compile(r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:please\s+)?(?:can\s+you\s+)?(?:activate|start|run|switch\s+to|enable)?\s*(?:the\s+)?(?:night\s+mode|sleep\s+mode|night\s+routine)(?:\s+please|\s+now)?$", re.IGNORECASE),
                "execute_routine",
                {"routine_name": "night"},
                "Activating Night Mode, Sir."
            ),
            (
                re.compile(r"(?:நைட்\s*மோடு|நைட்\s*மோட்|ஸ்லீப்\s*மோடு)", re.IGNORECASE),
                "execute_routine",
                {"routine_name": "night"},
                "Night Mode ஆக்டிவேட் பண்ணிட்டேன், Sir."
            ),
            (
                re.compile(r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:please\s+)?(?:can\s+you\s+)?(?:activate|start|run|switch\s+to|enable)?\s*(?:the\s+)?(?:quiet\s+mode|silent\s+mode|quiet\s+routine)(?:\s+please|\s+now)?$", re.IGNORECASE),
                "execute_routine",
                {"routine_name": "quiet"},
                "Activating Quiet Mode, Sir."
            ),
            (
                re.compile(r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:please\s+)?(?:can\s+you\s+)?(?:activate|start|run|switch\s+to|enable)?\s*(?:the\s+)?(?:stark\s+mode|stark\s+dev\s+lab|dev\s+lab\s+mode|developer\s+mode)(?:\s+please|\s+now)?$", re.IGNORECASE),
                "execute_routine",
                {"routine_name": "dev_lab"},
                "Activating Stark Dev Lab Routine, Sir."
            ),
            (
                re.compile(r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:please\s+)?(?:can\s+you\s+)?(?:activate|start|run|switch\s+to|enable)?\s*(?:the\s+)?(?:stealth\s+mode|stealth\s+recon|recon\s+mode)(?:\s+please|\s+now)?$", re.IGNORECASE),
                "execute_routine",
                {"routine_name": "stealth_recon"},
                "Activating Stealth Recon Routine, Sir."
            ),

            # 18. Fast App Launcher: Grand Theft Auto V / GTA
            (
                re.compile(r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?(?:open|launch|start|run)\s+(?:the\s+)?(?:grand\s+theft\s+auto(?:\s+v|\s+5|\s+enhanced)?|gta(?:\s+v|\s+5)?)(?:\s+app|\s+game|\s+file|\s+for\s+me|\s+now)?$", re.IGNORECASE),
                "open_app",
                {"app_name": "grand theft auto v"},
                "Opening Grand Theft Auto V, Sir."
            ),
            (
                re.compile(r"(?:ஜிடிஏ\s*ஓபன்\s*பண்ணு|ஜிடிஏ\s*ஸ்டார்ட்\s*பண்ணு)", re.IGNORECASE),
                "open_app",
                {"app_name": "grand theft auto v"},
                "Grand Theft Auto V ஓபன் பண்றேன், Sir."
            ),

            # 19. Mail & Inbox Intelligence (Port 8012) - English & Tamil/Tanglish
            # 19.1 Latest Email Query & Timestamp Inquiry (English & Tanglish)
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?"
                    r"(?:what\s+is\s+(?:my\s+)?(?:latest|last|recent)\s+(?:email|mail)|"
                    r"show\s+(?:the\s+)?(?:latest|last|recent)\s+(?:email|mail)|"
                    r"(?:last|latest)(?:\s*-?\s*a)?\s+(?:vantha|vandha)\s+mail\s+(?:enna|edhu)(?:\s+enakku)?|"
                    r"(?:kadasia|kadasiya|kadaisiya)\s+(?:vantha|vandha)\s+mail\s+(?:enna|edhu)|"
                    r"(?:antho|antha|andha)\s+mail\s+(?:ethana|yethana)\s+manikku\s+(?:vanthurukku|vandhurukku|vanthuchu)|"
                    r"(?:ethana|yethana)\s+manikku\s+(?:vanthurukku|vandhurukku|vanthuchu)|"
                    r".*last(?:\s*-?\s*ah)?\s+vantha.*(?:ethana|yethana)\s+manikku.*|"
                    r".*(?:vantha|vandha)\s+mail.*(?:ethana|yethana)\s+manikku.*)",
                    re.IGNORECASE
                ),
                "get_latest_email",
                {},
                "Checking your latest email arrival details, Sir."
            ),
            (
                re.compile(
                    r"(?:கடைசியா\s*வந்த\s*மெயில்\s*என்ன|"
                    r"கடைசி\s*மெயில்\s*என்ன|"
                    r"(?:அந்த\s*மெயில்\s*)?(?:எத்தன|எத்தனை)\s*மணிக்கு\s*வந்(?:து|தி)ருக்(?:கு|கா|ச்சு)|"
                    r"கடைசியா\s*எந்த\s*மெயில்\s*வந்தது|"
                    r"கடைசி\s*மெயில்\s*நேரம்\s*என்ன)",
                    re.IGNORECASE
                ),
                "get_latest_email",
                {},
                "கடைசியா வந்த மெயில் விவரங்களை பார்க்கிறேன் Sir."
            ),
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?"
                    r"(?:check\s+(?:my\s+)?(?:important\s+|urgent\s+)?(?:mail|email|emails|inbox)|"
                    r"(?:do\s+i\s+have\s+|is\s+there\s+)?(?:any\s+)?(?:important|urgent|new)\s+(?:mail|email|emails|messages?)(?:\s+for\s+me)?|"
                    r"(?:any\s+)?(?:mail|email|emails)\s+(?:updates?|summary)|"
                    r"(?:en\s+|ennoda\s+)?mail(?:\s*la)?\s+(?:edhachu|yedhavadhu|edhavadhu|edhavathu)\s+(?:important|urgent)(?:\s*(?:ah|aa))?(?:\s*(?:vandhurukka|vandhucha|irukka|vandhurukaa))?(?:\s*urgent(?:\s*(?:ah|aa))?)?|"
                    r"(?:en\s+|ennoda\s+)?mail(?:\s*la)?\s+(?:important|urgent)(?:\s*(?:ah|aa))?\s+(?:edhachu|yedhavadhu|edhavadhu|edhavathu)(?:\s*(?:vandhurukka|vandhucha|irukka))?|"
                    r"(?:en\s+|ennoda\s+)?mail\s*(?:check\s*pannu|paaru|check\s*pannunga)|"
                    r"mail\s*la\s*edhachu\s*(?:vandhurukka|irukka))",
                    re.IGNORECASE
                ),
                "check_important_emails",
                {"filter_mode": "urgent", "limit": 5},
                "Checking your emails right now, Sir."
            ),
            (
                re.compile(
                    r"(?:மெயில்\s*செக்\s*பண்ணு|"
                    r"மெயில்ல\s*ஏதாச்சும்\s*(?:முக்கியமா|அர்ஜென்ட்டா)?\s*(?:வந்துருக்கா|இருக்கா)|"
                    r"மெயில்\s*பாரு|"
                    r"முக்கியமான\s*மெயில்\s*ஏதாச்சும்\s*வந்துருக்கா|"
                    r"(?:என்\s*)?மெயிலுக்கு\s*ஏதாவது\s*(?:இம்பார்ட்டன்ட்|முக்கியமா)?\s*வந்திருக்கான்னு\s*உன்னால\s*பார்க்க\s*முடியாதா|"
                    r"மெயில்\s*பார்க்க\s*முடியாதா|"
                    r"மெயில்\s*அக்ஸஸ்\s*(?:உன்கிட்ட\s*)?(?:இல்லையா|இருக்கா)|"
                    r"(?:உன்னால\s*)?மெயில்\s*(?:பார்க்க|செக்\s*பண்ண)\s*முடியுமா)",
                    re.IGNORECASE
                ),
                "check_important_emails",
                {"filter_mode": "urgent", "limit": 5},
                "உங்க மெயிலை இப்போதே செக் பண்றேன் Sir."
            ),

            # 19.2 Search Emails (FTS5 Full-Text Search Engine)
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?"
                    r"(?:search\s+(?:my\s+)?(?:emails?|mails?|inbox)\s+(?:for|about)\s+(?P<query>.+)|"
                    r"find\s+(?:the\s+)?(?:email|mail)\s+(?:about|from|regarding)\s+(?P<query2>.+)|"
                    r"(?P<query3>.+)\s+(?:mail|email)\s+(?:thedu|search\s*pannu|paaru))$",
                    re.IGNORECASE
                ),
                "search_emails",
                {},
                "Searching your mailbox, Sir."
            ),

            # 19.3 Bulk Triage & Inbox Cleaning
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?"
                    r"(?:clean\s+(?:my\s+)?inbox|"
                    r"archive\s+(?:all\s+)?promotional\s+(?:emails?|mails?)|"
                    r"clear\s+(?:all\s+)?(?:promotional|spam)\s+(?:emails?|mails?)|"
                    r"promotional\s+mail\s+(?:clean|archive|clear)\s*pannu|"
                    r"(?:ப்ரோமோஷனல்|ஸ்பேம்)\s*மெயில்(?:களை)?\s*(?:அழி|கிளீன்\s*பண்ணு|ஆர்க்கைவ்\s*பண்ணு)|"
                    r"இன்பாக்ஸை\s*சுத்தம்\s*பண்ணு)$",
                    re.IGNORECASE
                ),
                "bulk_triage_promotional",
                {"action": "archive"},
                "Triaging promotional emails and cleaning your inbox, Sir."
            ),

            # 19.4 Archive Single Email
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?"
                    r"(?:archive\s+(?:this|that|the)\s+(?:email|mail)|"
                    r"archive\s+(?:it|email|mail)|"
                    r"(?:antha|indha)\s+mail\s+archive\s*pannu|"
                    r"(?:அந்த|இந்த)?\s*மெயிலை\s*ஆர்க்கைவ்\s*பண்ணு)$",
                    re.IGNORECASE
                ),
                "archive_email",
                {},
                "Archiving email, Sir."
            ),

            # 20. Deep OS Input & Navigation Automation
            # 20.1 Scroll Down
            (
                re.compile(
                    r"^(?:(?:perfect|okay|ok|yeah|yes|cool|then|now|so|just|wait|good|great)\s*[\.,]?\s*)?"
                    r"(?:(?:hey\s+friday|friday|spidy|spidey|appu)\s*,?\s*)?"
                    r"(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?(?:just\s+)?(?:now\s+)?(?:then\s+)?"
                    r"(?:(?:s+c?roll|scrol|scroll|skroll|stroll|shroll|crol|schroll|page|go|move)\s+down(?:\s+(?:a\s+)?(?:bit|little|little\s+bit|more|further|please))?|"
                    r"(?:s+c?roll|scrol|scroll|skroll|stroll|shroll|crol|schroll)\s+(?:the\s+)?screen\s+down(?:\s+(?:a\s+)?(?:bit|little|little\s+bit|more|further|please))?|"
                    r"(?:s+c?roll|scrol|scroll|skroll|stroll|shroll|crol|schroll)\s+(?:a\s+)?(?:bit|little|little\s+bit|more|further)\s+down|"
                    r"(?:s+c?roll|scrol|scroll|skroll|stroll|shroll|crol|schroll)\s+down\s+again|"
                    r"page\s+down|"
                    r"down|"
                    r"(?:s+c?roll|scroll)\s+pannu|"
                    r"keela\s+(?:s+c?roll|scroll)\s*pannu|"
                    r"கீழே\s*ஸ்க்ரோல்\s*பண்ணு|கீழே\s*போ|கீழ\s*போ)$",
                    re.IGNORECASE
                ),
                "scroll_screen",
                {"direction": "down", "amount": 6},
                "Scrolling down, Sir."
            ),

            # 20.2 Scroll Up
            (
                re.compile(
                    r"^(?:(?:perfect|okay|ok|yeah|yes|cool|then|now|so|just|wait|good|great)\s*[\.,]?\s*)?"
                    r"(?:(?:hey\s+friday|friday|spidy|spidey|appu)\s*,?\s*)?"
                    r"(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?(?:just\s+)?(?:now\s+)?(?:then\s+)?"
                    r"(?:(?:s+c?roll|scrol|scroll|skroll|stroll|shroll|crol|schroll|page|go|move)\s+up(?:\s+(?:a\s+)?(?:bit|little|little\s+bit|more|further|please))?|"
                    r"(?:s+c?roll|scrol|scroll|skroll|stroll|shroll|crol|schroll)\s+(?:the\s+)?screen\s+up(?:\s+(?:a\s+)?(?:bit|little|little\s+bit|more|further|please))?|"
                    r"(?:s+c?roll|scrol|scroll|skroll|stroll|shroll|crol|schroll)\s+(?:a\s+)?(?:bit|little|little\s+bit|more|further)\s+up|"
                    r"(?:s+c?roll|scrol|scroll|skroll|stroll|shroll|crol|schroll)\s+up\s+again|"
                    r"page\s+up|"
                    r"up|"
                    r"mela\s+(?:s+c?roll|scroll)\s*pannu|"
                    r"மேலே\s*ஸ்க்ரோல்\s*பண்ணு|மேலே\s*போ|மேல\s*போ)$",
                    re.IGNORECASE
                ),
                "scroll_screen",
                {"direction": "up", "amount": 6},
                "Scrolling up, Sir."
            ),

            # 20.3 Open Windows Search (with or without query)
            (
                re.compile(
                    r"^(?:(?:perfect|okay|ok|yeah|yes|cool|then|now|so|just)\s*[\.,]?\s*)?"
                    r"(?:(?:hey\s+friday|friday|spidy|spidey|appu)\s*,?\s*)?"
                    r"(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?(?:just\s+)?(?:now\s+)?(?:then\s+)?"
                    r"(?:open\s+(?:the\s+)?(?:windows\s+)?search(?:\s+bar)?(?:\s+(?:in|on)\s+(?:the\s+)?windows)?|"
                    r"open\s+search\s+like\s+that\s+in(?:\s+the)?\s+windows|"
                    r"search\s+in(?:\s+the)?\s+windows|"
                    r"விண்டோஸ்\s*சர்ச்(?:\s*திற|\s*ஓபன்\s*பண்ணு)|"
                    r"சர்ச்\s*ஓபன்\s*பண்ணு)$",
                    re.IGNORECASE
                ),
                "open_windows_search",
                {},
                "Opening Windows Search, Sir."
            ),
            (
                re.compile(
                    r"^(?:(?:perfect|okay|ok|yeah|yes|cool|then|now|so|just)\s*[\.,]?\s*)?"
                    r"(?:(?:hey\s+friday|friday|spidy|spidey|appu)\s*,?\s*)?"
                    r"(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?(?:just\s+)?(?:now\s+)?(?:then\s+)?"
                    r"(?:search\s+in(?:\s+the)?\s+windows\s+for\s+(?P<query>.+)|"
                    r"open\s+(?:windows\s+)?search\s+and\s+(?:type|search)\s+(?P<query2>.+))$",
                    re.IGNORECASE
                ),
                "open_windows_search",
                {"press_enter": True},
                "Opening Windows Search, Sir."
            ),

            # 20.4 Open / Move to Folder Navigation
            (
                re.compile(
                    r"^(?:(?:perfect|okay|ok|yeah|yes|cool|then|now|so|just)\s*[\.,]?\s*)?"
                    r"(?:(?:hey\s+friday|friday|spidy|spidey|appu)\s*,?\s*)?"
                    r"(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?(?:just\s+)?(?:now\s+)?(?:then\s+)?"
                    r"(?:(?:open|move\s+to|navigate\s+to|go\s+to)(?:\s+(?:the|my))?\s+(?P<folder_name_or_path>movies?|downloads?|documents?|desktop|videos?|pictures?|music)(?:\s+folder)?|"
                    r"(?:move\s+to|open)\s+(?:the\s+)?specific\s+(?P<folder_name_or_path2>movies?|downloads?|documents?|desktop|videos?)\s+folder)$",
                    re.IGNORECASE
                ),
                "open_or_focus_folder",
                {},
                "Navigating to folder, Sir."
            ),

            # 20.5 Clear Existing Text Only (English & Tamil)
            (
                re.compile(
                    r"^(?:(?:perfect|okay|ok|yeah|yes|cool|then|now|so|just|but|wait)\s*[\.,]?\s*)?"
                    r"(?:(?:hey\s+friday|friday|spidy|spidey|appu)\s*,?\s*)?"
                    r"(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?(?:just\s+)?(?:now\s+)?"
                    r"clear\s+(?:that|the\s+already\s+typed\s+message|existing\s+(?:text|message)|already\s+typed(?:\s+message)?)"
                    r"(?:\s+and\s+type\s+freshly|\s+freshly)?$",
                    re.IGNORECASE
                ),
                "type_anywhere_with_confirmation",
                {"text": "", "user_confirmed": True, "clear_first": True, "press_key_after": None},
                "Cleared the text for you, Sir."
            ),
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey|appu)\s*,?\s*)?"
                    r"(?:இதை\s+|பழையதை\s+|டைப்\s+பண்ணியதை\s+)?(?:கிளியர்\s+பண்ணு|அழிச்சிடு|டெலீட்\s+பண்ணு)$",
                    re.IGNORECASE
                ),
                "type_anywhere_with_confirmation",
                {"text": "", "user_confirmed": True, "clear_first": True, "press_key_after": None},
                "டெக்ஸ்ட்டை கிளியர் பண்ணிட்டேன் Sir."
            ),

            # 20.6 Clear Existing Text and Type New Text (English & Tamil)
            (
                re.compile(
                    r"^(?:(?:perfect|okay|ok|yeah|yes|cool|then|now|so|just|but|wait)\s*[\.,]?\s*)?"
                    r"(?:(?:hey\s+friday|friday|spidy|spidey|appu)\s*,?\s*)?"
                    r"(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?(?:just\s+)?(?:now\s+)?"
                    r"(?:clear\s+(?:that|existing|already\s+typed(?:\s+message)?)\s+and\s+type(?:\s+freshly)?\s+(?P<text>.+?)|"
                    r"clear\s+(?:that|the\s+already\s+typed\s+message|existing\s+text)\s+and\s+type\s+(?P<text2>.+?)\s+freshly)"
                    r"(?:\s+without\s+enter|\s+don't\s+enter(?:\s+just\s+type)?|\s+just\s+type|\s+freshly)?$",
                    re.IGNORECASE
                ),
                "type_anywhere_with_confirmation",
                {"user_confirmed": True, "clear_first": True, "press_key_after": None},
                "Clearing and typing for you, Sir."
            ),
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey|appu)\s*,?\s*)?"
                    r"(?:பழையதை\s+|ஏற்கனவே\s+டைப்\s+பண்ணியதை\s+|இதை\s+)?கிளியர்\s+பண்ணிட்டு\s+(?P<text_ta>.+?)(?:-னு|\s+என்று)?\s+டைப்\s+பண்ணு$",
                    re.IGNORECASE
                ),
                "type_anywhere_with_confirmation",
                {"user_confirmed": True, "clear_first": True, "press_key_after": None},
                "பழையதை கிளியர் பண்ணிட்டு டைப் செய்கிறேன் Sir."
            ),

            # 20.7 Direct Typing Anywhere (English & Tamil)
            (
                re.compile(
                    r"^(?:(?:perfect|okay|ok|yeah|yes|cool|then|now|so|just)\s*[\.,]?\s*)?"
                    r"(?:(?:hey\s+friday|friday|spidy|spidey|appu)\s*,?\s*)?"
                    r"(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?(?:just\s+)?type\s+(?P<text>[a-zA-Z0-9_\-\.\s]+?)"
                    r"(?:\s+without\s+enter|\s+don't\s+enter(?:\s+just\s+type)?|\s+just\s+type)?$",
                    re.IGNORECASE
                ),
                "type_anywhere_with_confirmation",
                {"user_confirmed": True, "clear_first": False, "press_key_after": None},
                "Typing for you now, Sir."
            ),
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey|appu)\s*,?\s*)?"
                    r"(?P<text_ta2>.+?)(?:-னு|\s+என்று)?\s+டைப்\s+பண்ணு(?:\s+மட்டும்)?$",
                    re.IGNORECASE
                ),
                "type_anywhere_with_confirmation",
                {"user_confirmed": True, "clear_first": False, "press_key_after": None},
                "டைப் செய்கிறேன் Sir."
            )
        ]

    def match(self, utterance: str) -> Optional[Tuple[str, Dict[str, Any], str]]:
        """Evaluate utterance through the DFA rules.
        
        Returns:
            Tuple of (tool_name, tool_args, acknowledgment_message) if matched,
            or None if utterance is general speech.
        """
        if not utterance:
            return None

        # Lexical normalization: trim, collapse spaces, remove peripheral punctuation
        cleaned = utterance.strip().rstrip(".?!,")
        cleaned = re.sub(r"\s+", " ", cleaned)

        # Interior punctuation stripped normalization (speech STT inserts mid-sentence ?, !, .)
        norm_speech = re.sub(r"[?!,]+", " ", cleaned)
        norm_speech = re.sub(r"\.\s+", " ", norm_speech)
        norm_speech = re.sub(r"\s+", " ", norm_speech).strip()

        # Wake-word stripped normalization:
        # e.g., "Friday, ...", "Hey Friday, ...", "Spidy, ...", "Machan, ...", "Bro, ...", "Appu, ..."
        wake_prefix_pat = r"^(?:(?:hey\s+|yo\s+|hello\s+)?(?:friday|spidy|spidey|machan|bro|appu|suit))\s*[,:]?\s*"
        clean_no_wake = re.sub(wake_prefix_pat, "", cleaned, flags=re.IGNORECASE).strip()
        norm_no_wake = re.sub(wake_prefix_pat, "", norm_speech, flags=re.IGNORECASE).strip()

        for pattern, tool_name, args, ack_msg in self._rules:
            m = pattern.search(cleaned) or pattern.search(norm_speech) or (clean_no_wake and pattern.search(clean_no_wake)) or (norm_no_wake and pattern.search(norm_no_wake))
            if m:
                out_args = dict(args)
                for k, v in m.groupdict().items():
                    if v is not None and v.strip():
                        clean_k = "query" if k.startswith("query") else "folder_name_or_path" if k.startswith("folder_name_or_path") else "direction" if k.startswith("direction") else "browser" if k.startswith("browser") else "text" if k.startswith("text") else k
                        out_args[clean_k] = v.strip().rstrip(".?!,")
                return tool_name, out_args, ack_msg

        # Scheduled System Shutdown (e.g. "shutdown at 11:00 pm", "shutdown the system at 11:00 p.m. today", "shutdown at 11 pm")
        sched_match = re.search(
            r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?(?:schedule\s+)?(?:system\s+)?shut\s*down\s+(?:the\s+system\s+)?at\s+(?P<time>\d{1,2}(?::\d{2})?\s*(?:am|pm)?)(?:\s+today)?$",
            cleaned,
            re.IGNORECASE
        )
        if sched_match:
            t_str = sched_match.group("time").strip().upper()
            if ":" not in t_str:
                m_part = re.search(r"(\d{1,2})\s*(AM|PM)?", t_str)
                if m_part:
                    t_str = f"{m_part.group(1)}:00" + (f" {m_part.group(2)}" if m_part.group(2) else "")
            return "schedule_system_shutdown", {"target_time": t_str}, f"Scheduling system shutdown for {t_str}, Sir."

        # Conditional Shutdown:
        # e.g., "when this process is complete, you can shutdown the system", "when timer is done shutdown", "shutdown after vision completes"
        cond_match = re.search(
            r"(?:shut\s*down(?:\s+the\s+system)?\s+(?:when|after)\s+(?:the\s+|this\s+)?(?P<c1>process|timer|vision|task)|(?:when|after)\s+(?:the\s+|this\s+)?(?P<c2>process|timer|vision|task).*?shut\s*down)",
            cleaned,
            re.IGNORECASE
        )
        if cond_match:
            c_name = (cond_match.group("c1") or cond_match.group("c2") or "task").lower()
            return "shutdown_when_condition_met", {"condition": f"{c_name}_complete", "delay_seconds": 15}, f"Understood, Sir. I will automatically shut down the system when {c_name} completes."

        # Universal Fast App & Tool Launcher Pattern:
        # e.g., "Can you open the Stream app", "Open the calculator app", "Launch Discord", "Open Netflix"
        app_match = re.search(
            r"^(?:(?:hey\s+friday|friday|spidy|spidey|machan|bro|appu|suit)\s*[,:]?\s*)?(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?(?:open|launch|start|run|bring\s+up)\s+(?:the\s+)?(?P<app>[a-zA-Z0-9_\-\.\s]+?)(?:\s+app|\s+application|\s+software|\s+program|\s+tool|\s+game|\s+games|\s+file|\s+files|\s+for\s+me|\s+now)?$",
            cleaned,
            re.IGNORECASE
        ) or (clean_no_wake and re.search(
            r"^(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?(?:open|launch|start|run|bring\s+up)\s+(?:the\s+)?(?P<app>[a-zA-Z0-9_\-\.\s]+?)(?:\s+app|\s+application|\s+software|\s+program|\s+tool|\s+game|\s+games|\s+file|\s+files|\s+for\s+me|\s+now)?$",
            clean_no_wake,
            re.IGNORECASE
        ))
        if app_match:
            app_raw = app_match.group("app").strip().lower()

            # Handle new tab phrases attached to app name (e.g. "youtube in the new tab", "google in a new tab")
            is_new_tab = False
            for nt in ["in the new tab", "in a new tab", "in new tab", "in fresh tab", "in a fresh tab", "new tab", "fresh tab"]:
                if app_raw.endswith(nt):
                    app_raw = app_raw[:-len(nt)].strip()
                    is_new_tab = True
                    break

            if is_new_tab:
                if app_raw in ("youtube", "yt"):
                    return "open_youtube_search", {"query": "", "new_tab": True}, "Opening YouTube in a new tab, Sir!"
                elif app_raw in ("google", "chrome", "edge", "msedge", "browser"):
                    return "open_new_tab", {"url": "https://www.google.com"}, "Opening a new browser tab right away, Sir."
                elif app_raw in ("chatgpt", "openai"):
                    return "open_new_tab", {"url": "https://chatgpt.com"}, "Opening ChatGPT in a new tab, Sir!"
                elif app_raw in ("github",):
                    return "open_new_tab", {"url": "https://github.com"}, "Opening GitHub in a new tab, Sir!"
                elif app_raw in ("linkedin",):
                    return "open_new_tab", {"url": "https://www.linkedin.com"}, "Opening LinkedIn in a new tab, Sir!"

            # Disambiguate explicit agent requests caught by conversational prefix
            if "linkedin" in app_raw and any(k in app_raw for k in ["agent", "drawer", "studio"]):
                return "open_linkedin_drawer", {"tab": "studio"}, "Opening LinkedIn Creator Studio, Sir!"
            if "github" in app_raw and any(k in app_raw for k in ["agent", "drawer", "devops"]):
                return "open_github_drawer", {"tab": "devops"}, "Opening GitHub DevOps Agent suite, Sir!"
            if "code" in app_raw and any(k in app_raw for k in ["agent", "drawer"]):
                return "open_code_drawer", {}, "Opening Code Intelligence Agent, Sir!"
            if any(r in app_raw for r in ["knowledge", "rag", "document", "vault"]) and any(k in app_raw for k in ["agent", "drawer"]):
                return "open_rag_drawer", {}, "Opening Document Ingestion & Knowledge Vault Studio, Sir!"
            if any(h in app_raw for h in ["healing", "sentinel"]) and any(k in app_raw for k in ["agent", "drawer"]):
                return "open_healing_drawer", {}, "Opening Spider-Sense Self-Healing Agent, Sir!"
            if any(m in app_raw for m in ["mail", "email", "inbox"]) and any(k in app_raw for k in ["agent", "drawer"]):
                return "open_mail_drawer", {"filter": "urgent"}, "Opening Mail Intelligence & Priority Triage Studio, Sir!"
            if any(c in app_raw for c in ["career", "job", "pitch", "resume"]) and any(k in app_raw for k in ["agent", "drawer"]):
                return "open_career_drawer", {"tab": "pipeline"}, "Opening Career Hunter & Opportunity Acquisition Agent, Sir!"
            if any(v in app_raw for v in ["vapt", "pentest", "cyber", "recon"]) and any(k in app_raw for k in ["agent", "drawer", "suite"]):
                return "open_vapt_drawer", {"tab": "recon"}, "Opening Cybersecurity & VAPT Offensive Recon Suite, Sir!"
            if any(b in app_raw for b in ["bounty", "scope recon", "asset recon"]):
                return "open_vapt_drawer", {"tab": "bounty"}, "Initiating Assetnote-grade bug bounty scope reconnaissance, Sir!"
            if any(w in app_raw for w in ["writeup", "scribe", "walkthrough"]):
                return "open_vapt_drawer", {"tab": "writeup"}, "Opening TryHackMe and PortSwigger PTES Lab Scribe Studio, Sir!"
            if any(sec in app_raw for sec in ["secret shield", "scan secrets", "secret scan"]):
                return "open_vapt_drawer", {"tab": "secrets"}, "Running Zero-Trust Git Secret Shield & Shannon Entropy audit, Sir!"
            if any(t in app_raw for t in ["tata", "winter arc", "cyber sprint"]):
                return "open_career_drawer", {"tab": "winterarc"}, "Projecting Winter Arc TATA Cybersecurity Internship sprint progress, Sir!"
            if any(s in app_raw for s in ["sentry", "edith", "defense"]) and any(k in app_raw for k in ["agent", "drawer"]):
                return "open_sentry_drawer", {"tab": "status"}, "Opening E.D.I.T.H. Vision Sentry & Desk Defense System, Sir!"

            non_apps = {"agents", "agent", "swarm", "tab", "new tab", "drawer", "hud", "status", "report", "health"}
            if app_raw not in non_apps and not any(app_raw.endswith(f" {na}") for na in ["agent", "drawer", "suite", "hub"]):
                from backend.app_finder import APP_ALIASES
                canon_name = APP_ALIASES.get(app_raw, app_raw)
                return "open_app", {"app_name": canon_name}, f"Opening {canon_name.title()}, Sir."

        # Retry / Correction App Launcher Pattern:
        # e.g., "Discord is not opened. Open, please.", "Edge is not opened, please open it", "Steam is not open, open it"
        retry_match = re.search(
            r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:the\s+)?(?P<app>[a-zA-Z0-9_\-\.\s]+?)\s+(?:is\s+not\s+(?:opened|opening|open)|not\s+(?:opened|opening|open)|didn't\s+open)\.?,?\s*(?:(?:please\s+)?open(?:,?\s+(?:it|again|please))?|please\s+open)$",
            cleaned,
            re.IGNORECASE
        )
        if retry_match:
            app_raw = retry_match.group("app").strip()
            from backend.app_finder import APP_ALIASES
            canon_name = APP_ALIASES.get(app_raw.lower(), app_raw)
            return "open_app", {"app_name": canon_name}, f"Opening {canon_name.title()} right now, Sir."

        # Tamil Universal App Launcher Pattern:
        tamil_app_match = re.search(
            r"^(?:ப்ளீஸ்\s*)?(?P<app>[a-zA-Z0-9_\-\.\s]+?)(?:\s*ஆப்)?\s*(?:ஓபன்\s*பண்ணு|திற|ஸ்டார்ட்\s*பண்ணு)$",
            cleaned,
            re.IGNORECASE
        )
        if tamil_app_match:
            app_raw = tamil_app_match.group("app").strip()
            return "open_app", {"app_name": app_raw}, f"{app_raw.title()} ஓபன் பண்ணிட்டேன், Sir."

        return None


# Global fast lexer instance
fast_command_lexer = FastCommandLexer()

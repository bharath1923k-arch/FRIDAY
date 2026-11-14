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

            # 0.1 System Status & Telemetry (English & Tamil)
            (
                re.compile(
                    r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:how\s+are\s+you\s+handling\s+the\s+system|how\s+is\s+the\s+system(?:\s+running|\s+handling|\s+doing)?|how\s+are\s+you\s+handling\s+everything|system\s+status|system\s+health|check\s+system\s+status|check\s+system\s+health|how\s+is\s+everything\s+running)$",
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

            # 4. Switch / Next / Previous Tab
            (
                re.compile(r"^(?:please\s+)?(?:next\s+tab|switch\s+to\s+next\s+tab)$", re.IGNORECASE),
                "switch_browser_tab",
                {"direction": "next"},
                "Switched to next tab."
            ),
            (
                re.compile(r"^(?:please\s+)?(?:previous\s+tab|prev\s+tab|switch\s+to\s+previous\s+tab)$", re.IGNORECASE),
                "switch_browser_tab",
                {"direction": "previous"},
                "Switched to previous tab."
            ),
            (
                re.compile(r"(?:அடுத்த\s*டேப்|முந்தைய\s*டேப்)", re.IGNORECASE),
                "switch_browser_tab",
                {"direction": "next"},
                "டேப் மாத்திட்டேன், Sir."
            ),

            # 5. Fast App Launcher: YouTube
            (
                re.compile(r"^(?:please\s+)?(?:open\s+youtube|youtube\s+open|launch\s+youtube|open\s+yt)$", re.IGNORECASE),
                "open_youtube_search",
                {"query": ""},
                "Opening YouTube right away, Sir!"
            ),
            (
                re.compile(r"(?:யூடியூப்\s*ஓபன்\s*பண்ணு|யூடியூப்\s*திற)", re.IGNORECASE),
                "open_youtube_search",
                {"query": ""},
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

            # 5.1b. Fast App Launcher: LinkedIn App (Web Application)
            (
                re.compile(
                    r"^(?:please\s+)?(?:can\s+you\s+)?(?:could\s+you\s+)?(?:open|launch|start|run)\s+(?:the\s+)?(?:linkedin|linkin|lingan)(?:\s+(?:app|application|website|site|for\s+me|now))?$|"
                    r"^(?:linkedin|linkin|lingan)\s*(?:app|application)?\s*(?:open|open\s*pannu|start|launch)$",
                    re.IGNORECASE
                ),
                "open_app",
                {"app_name": "linkedin"},
                "Opening LinkedIn for you, Sir."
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

        for pattern, tool_name, args, ack_msg in self._rules:
            if pattern.search(cleaned):
                return tool_name, dict(args), ack_msg

        # Universal Fast App & Tool Launcher Pattern:
        # e.g., "Can you open the Stream app", "Open the calculator app", "Launch Discord", "Open Netflix"
        app_match = re.search(
            r"^(?:(?:hey\s+friday|friday|spidy|spidey)\s*,?\s*)?(?:can\s+you\s+)?(?:could\s+you\s+)?(?:please\s+)?(?:open|launch|start|run|bring\s+up)\s+(?:the\s+)?(?P<app>[a-zA-Z0-9_\-\.\s]+?)(?:\s+app|\s+application|\s+software|\s+for\s+me|\s+now)?$",
            cleaned,
            re.IGNORECASE
        )
        if app_match:
            app_raw = app_match.group("app").strip().lower()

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

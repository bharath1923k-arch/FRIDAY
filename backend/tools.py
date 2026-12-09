"""Music, System, Web Search, Notes & Diagnostics tools for Friday."""
from backend.spotify_service import search_playlist, search_track, set_spotify_volume, get_currently_playing_info
from backend.system_volume import change_system_volume
from backend.search_service import search_web, get_weather
from backend.system_service import (
    open_app, add_note, list_notes, get_system_info, read_file,
    take_screenshot, empty_recycle_bin, lock_pc, minimize_all_windows,
    close_app, open_website, get_ip_address,
    schedule_system_shutdown, cancel_system_shutdown, get_system_shutdown_status, get_system_time,
    shutdown_system, restart_system, sleep_system, hibernate_system, sign_out_system,
    shutdown_when_condition_met
)
from backend.system_controls import (
    get_system_telemetry, focus_window, snap_window, set_brightness
)
from backend.hardware_service import (
    toggle_microphone, get_full_health_report, get_wifi_status, get_detailed_hardware_specs
)
from backend.routine_engine import (
    execute_routine, create_custom_recipe, list_custom_recipes, delete_custom_recipe
)
from backend.afk_service import record_afk_session, get_afk_briefing
from backend.browser_agent import (
    browser_navigate_and_read, browser_search_and_extract, browser_take_screenshot
)
from backend.vision_service import capture_vision_frame, analyze_screen_with_local_vlm
from backend.reminder_service import set_timer, list_active_timers, cancel_all_timers
from backend.clipboard_service import get_clipboard_text
from backend.memory_service import memory
from backend.terminal_service import execute_terminal_command
from backend.web_controller import (
    open_youtube_search, open_google_search, open_github_repo,
    search_stack_overflow, open_developer_docs, read_web_page_summary, open_new_tab,
    close_tab, reopen_closed_tab, switch_tab, navigate_active_tab
)
from backend.protocol_service import set_agent_protocol, get_current_protocol
from backend.spider_sense import get_spider_sense_status
from backend.snippet_service import snippet_service
from backend.audio_memo import audio_memo_service
from backend.karen_engine import karen_engine
from backend.leetcode_service import leetcode_service
from backend.rag_service import rag_service
from backend.git_service import git_status, git_diff_summary, git_commit_and_push, git_create_branch, terminal_auto_heal
from backend.vscode_bridge import (
    get_active_workspace_context, open_in_vscode, find_symbol_in_workspace,
    write_workspace_code, get_workspace_architecture_graph
)
from backend.messaging_service import send_whatsapp_message, save_contact, open_gmail_compose, search_gmail
from backend.pro_reasoning_agent import pro_reasoning_agent
from backend.github_service import github_service
from backend.diagnostic_service import diagnostic_service
from backend.self_healing_service import self_healing_service
from backend.knowledge_service import knowledge_service
from backend.orchestrator_service import orchestrator_service
from backend import trading_service
from backend.system_input_service import system_input_service
from backend.linkedin_service import linkedin_service
from backend.subagent_router import subagent_router
from backend.environment_sensor_service import environment_sensor_service
from backend.emotion_engine import emotion_engine
from backend.vault_service import vault_service
from backend.mail_service import mail_service
from backend.career_service import career_service
from backend.functions import get_acoustic_frequency_specifications
from pathlib import Path

TOOL_DECLARATIONS = [
    {
        "name": "get_detailed_hardware_specs",
        "description": "Get detailed hardware specifications of the PC including CPU Processor Model, GPU Graphics Card, Motherboard Model, RAM Total GB, and OS Version.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "execute_terminal_command",
        "description": "Execute a PowerShell / Command Prompt / Git command safely on the user's PC (e.g. 'git status', 'ipconfig', 'ping google.com').",
        "parameters": {
            "type": "object",
            "properties": {"command": {"type": "string", "description": "the terminal command string to run"}},
            "required": ["command"],
        },
    },
    {
        "name": "open_youtube_search",
        "description": "Open YouTube in the user's web browser, or search for and play videos on YouTube. Reuses and navigates the currently active browser tab via Ctrl+L if YouTube or a browser is already open, preventing duplicate tabs. Use when the user asks to 'open YouTube', 'search YouTube', 'search for <song> in YouTube', 'remove that and search for <song>', 'search it in the same', or 'don't create the new tab'.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "search query or video title; leave empty if user just wants to open YouTube home"},
                "new_tab": {"type": "boolean", "description": "set true ONLY if user explicitly requested opening a brand new tab, otherwise false to navigate active tab"}
            },
        },
    },
    {
        "name": "navigate_active_tab",
        "description": "Navigate or search directly inside the currently active browser tab via address bar (Ctrl+L) without creating a new tab or opening a separate browser window. Use when user says 'search it in the same', 'don't create the new tab', 'replace this tab', or 'in the same tab open <url>'.",
        "parameters": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "the website URL or search destination to navigate to in the current tab"}
            },
            "required": ["url"]
        },
    },
    {
        "name": "open_new_tab",
        "description": "Open a new browser tab in Microsoft Edge, Google Chrome, or active browser window via direct Ctrl+T hotkey emulation. Supports opening specific URLs or blank/Google tabs. Use when the user asks to 'open a new tab', 'open tab', 'new tab', 'new tab in Edge', 'open a tab in Chrome', or in Tamil 'புது டேப் ஓபன் பண்ணு'.",
        "parameters": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "optional URL to open in the new tab; defaults to https://www.google.com"},
                "browser": {"type": "string", "description": "optional target browser ('edge', 'chrome', or default)"}
            },
        },
    },
    {
        "name": "close_tab",
        "description": "Close the currently active tab in Microsoft Edge, Google Chrome, or active browser window via direct Ctrl+W hotkey emulation. Use when the user asks to 'close tab', 'close this tab', 'close browser tab', 'close the tab in Edge', 'close Chrome tab', or in Tamil 'டேப் க்ளோஸ் பண்ணு'.",
        "parameters": {
            "type": "object",
            "properties": {
                "browser": {"type": "string", "description": "optional target browser ('edge', 'chrome', or default)"}
            },
        },
    },
    {
        "name": "reopen_closed_tab",
        "description": "Reopen the last closed browser tab in Edge, Chrome, or active browser via Ctrl+Shift+T hotkey emulation. Use when the user asks to 'reopen tab', 'bring back closed tab', or 'undo close tab'.",
        "parameters": {
            "type": "object",
            "properties": {
                "browser": {"type": "string", "description": "optional target browser ('edge', 'chrome', or default)"}
            },
        },
    },
    {
        "name": "switch_browser_tab",
        "description": "Switch between browser tabs in Edge or Chrome (direction 'next' for Ctrl+Tab, 'previous' for Ctrl+Shift+Tab). Use when user asks to 'next tab', 'previous tab', or 'switch tab'.",
        "parameters": {
            "type": "object",
            "properties": {
                "direction": {"type": "string", "description": "'next' or 'previous' (defaults to 'next')"},
                "browser": {"type": "string", "description": "optional target browser ('edge', 'chrome', or default)"}
            },
        },
    },
    {
        "name": "open_github_repo",
        "description": "Open a GitHub repository or search GitHub for projects.",
        "parameters": {
            "type": "object",
            "properties": {"repo_name": {"type": "string", "description": "repo name like 'user/repo' or query"}},
            "required": ["repo_name"],
        },
    },
    {
        "name": "search_github_biometrics_repos",
        "description": "Autonomously search GitHub for open-source voice biometrics, speaker verification, and MFCC/audio recognition repositories with stars, descriptions, and architectures.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "search query (e.g. 'voice biometrics', 'speaker recognition', 'ECAPA-TDNN')"}
            }
        }
    },
    {
        "name": "deep_analyze_github_repository",
        "description": "Autonomously inspect and deep analyze a GitHub repository's README, architecture, dependencies, accuracy, latency, and integration guide without requiring the user to open it manually. Displays full report in the on-screen analysis box and speaks a concise summary.",
        "parameters": {
            "type": "object",
            "properties": {
                "repo_name_or_url": {"type": "string", "description": "GitHub repo name like 'speechbrain/speechbrain', 'FRIDAY', or full URL"}
            },
            "required": ["repo_name_or_url"]
        }
    },
    {
        "name": "search_my_github_repos",
        "description": "Search Master Bharath's personal GitHub repositories (bharath1923k-arch) or list personal projects with update timestamps and descriptions.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "optional search keyword for personal repos (e.g. 'FRIDAY', 'Spidy', 'Jarvis')"}
            }
        }
    },
    {
        "name": "set_voice_lock",
        "description": "Enable or disable Master-Only Voice Lock (Guest Shield). When enabled, Friday only executes commands for Master Bharath and restricts friends/guests from triggering unwanted actions.",
        "parameters": {
            "type": "object",
            "properties": {
                "active": {"type": "boolean", "description": "true to lock to Master Bharath only, false to allow guests"}
            },
            "required": ["active"]
        }
    },
    {
        "name": "get_voice_lock_status",
        "description": "Check whether Master-Only Voice Lock is active and retrieve the current biometric identity status.",
        "parameters": {
            "type": "object",
            "properties": {}
        }
    },
    {
        "name": "open_linkedin_drawer",
        "description": "Open the Friday LinkedIn Agent Studio drawer UI on screen. Use when user asks to 'open linkedin agent', 'open linkedin studio', 'open linkedin drawer', or 'லிங்கின் ஏஜென்ட் ஓபன் பண்ணு'.",
        "parameters": {
            "type": "object",
            "properties": {
                "tab": {"type": "string", "description": "Drawer tab: 'studio', 'composer', 'outreach', 'optimize', 'link', 'carousel', 'project' (default 'studio')"}
            }
        }
    },
    {
        "name": "open_github_drawer",
        "description": "Open the Friday GitHub DevOps Agent drawer UI on screen. Use when user asks to 'open github agent', 'open github drawer', 'show github suite', or 'கிட்ஹப் ஏஜென்ட் ஓபன் பண்ணு'.",
        "parameters": {
            "type": "object",
            "properties": {
                "tab": {"type": "string", "description": "Drawer tab: 'devops', 'repos', 'issues', 'releases', 'streak', 'pages' (default 'devops')"}
            }
        }
    },
    {
        "name": "open_code_drawer",
        "description": "Open the Code Intelligence / AST Agent studio drawer on screen. Use when user asks to open code agent, open code studio, code drawer.",
        "parameters": {"type": "object", "properties": {}}
    },
    {
        "name": "open_rag_drawer",
        "description": "Open the Knowledge Vault & Document RAG Agent drawer on screen. Use when user asks to open knowledge agent, document agent, vault drawer.",
        "parameters": {"type": "object", "properties": {}}
    },
    {
        "name": "open_healing_drawer",
        "description": "Open the Spider-Sense Self-Healing Sentinel drawer on screen. Use when user asks to open self-healing agent or healing sentinel.",
        "parameters": {"type": "object", "properties": {}}
    },
    {
        "name": "open_agents_hub",
        "description": "Open the Universal Cluster Agent Swarm Hub on screen.",
        "parameters": {"type": "object", "properties": {}}
    },
    {
        "name": "lock_workstation",
        "description": "Instantly lock the user's computer workstation screen.",
        "parameters": {"type": "object", "properties": {}}
    },
    {
        "name": "open_agent_drawer",
        "description": "Open any specialized AI agent studio drawer on screen. Target agents: 'linkedin', 'github', 'code', 'rag' (knowledge vault), 'healing' (self-healing), 'mobile'.",
        "parameters": {
            "type": "object",
            "properties": {
                "agent": {"type": "string", "description": "Target agent: 'linkedin', 'github', 'code', 'rag', 'healing', or 'mobile'."},
                "tab": {"type": "string", "description": "Optional specific tab inside the drawer."}
            },
            "required": ["agent"]
        }
    },
    {
        "name": "delegate_to_subagent",
        "description": "Delegate, control, or execute a sub-task on any of Friday's 12 inside specialized agents: 'trading' (Spidy Quant Algorithmic Trading & MT5), 'code' (LeetCode & AST), 'github' (Git & CI/CD), 'linkedin' (viral posts & outreach), 'healing' (self-healing code doctor), 'knowledge' (curiosity research & vault), 'vault' (encrypted documents), 'vision' (screen/camera OCR), 'automation' (Win32 apps & routines), 'sentinel' (hardware watchdog), 'memory' (recall & knowledge graph), or 'orchestrator' (cluster supervisor).",
        "parameters": {
            "type": "object",
            "properties": {
                "target_agent": {
                    "type": "string",
                    "description": "Name of the target inside agent: 'trading', 'code', 'github', 'linkedin', 'healing', 'knowledge', 'vault', 'vision', 'automation', 'sentinel', 'memory', or 'orchestrator'."
                },
                "task": {
                    "type": "string",
                    "description": "The exact command, query, or sub-task for the agent to execute."
                },
                "parameters": {
                    "type": "object",
                    "description": "Optional additional structured arguments for the agent."
                }
            },
            "required": ["target_agent", "task"]
        }
    },
    {
        "name": "get_all_agents_telemetry",
        "description": "Retrieve real-time live telemetry, ports, ping latency, memory consumption, and health status across all 11 Friday inside microservice agents.",
        "parameters": {
            "type": "object",
            "properties": {}
        }
    },
    {
        "name": "command_all_agents",
        "description": "Broadcast an executive mission, health audit, or swarm directive across all 11 Friday inside agents simultaneously.",
        "parameters": {
            "type": "object",
            "properties": {
                "command": {
                    "type": "string",
                    "description": "The broadcast command or directive to execute across all agents (e.g. 'health_audit', 'auto_heal', 'sync_telemetry')."
                }
            },
            "required": ["command"]
        }
    },
    {
        "name": "open_google_search",
        "description": "Open Google search or open a new browser tab in the user's web browser. Use when the user asks to 'open a new tab', 'search for something in Google', 'open google', or 'google search X'.",
        "parameters": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "optional search query string or topic"}},
        },
    },
    {
        "name": "search_stack_overflow",
        "description": "Search Stack Overflow for programming bugs, code snippets, and solutions.",
        "parameters": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "programming bug or query to search on Stack Overflow"}},
            "required": ["query"],
        },
    },
    {
        "name": "open_developer_docs",
        "description": "Open official developer documentation for frameworks and languages like python, fastapi, react, gemini, opencv, sqlite.",
        "parameters": {
            "type": "object",
            "properties": {"tech": {"type": "string", "description": "technology name like 'python', 'fastapi', 'react', 'gemini'"}},
            "required": ["tech"],
        },
    },
    {
        "name": "read_web_page_summary",
        "description": "Fetch and extract text summary from a web page URL for quick analysis.",
        "parameters": {
            "type": "object",
            "properties": {"url": {"type": "string", "description": "the URL of the web page to summarize"}},
            "required": ["url"],
        },
    },
    {
        "name": "remember_preference",
        "description": "Store a user preference or fact into long-term SQLite memory (e.g., 'remember my favorite song is Sunflower', 'remember I like dark mode').",
        "parameters": {
            "type": "object",
            "properties": {
                "key": {"type": "string", "description": "short key or category name for the fact"},
                "value": {"type": "string", "description": "the detailed fact or preference content"}
            },
            "required": ["key", "value"],
        },
    },
    {
        "name": "recall_memory",
        "description": "Search long-term SQLite memory for past conversation history or remembered facts (e.g. 'what did I say about my project?', 'what is my favorite music?').",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "search query or keyword"}
            },
            "required": ["query"],
        },
    },
    {
        "name": "list_preferences",
        "description": "List all saved user facts and preferences stored in Friday's memory database.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "analyze_and_explain",
        "description": "Karen Tactical Intelligence Tool: Perform deep multi-source research across Web, Memory, and System Telemetry when the user is confused, stuck on a bug, or asking for technical explanations.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "the topic, code error, or question to analyze"},
                "category": {"type": "string", "description": "category like 'coding_bug', 'concept', 'system_error', 'general_knowledge'"}
            },
            "required": ["query"],
        },
    },
    {
        "name": "get_past_solutions",
        "description": "Search Karen's past tactical solutions and decision archive stored in SQLite memory by topic keyword.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "topic or bug keyword to search past solutions for"}
            },
        },
    },
    {
        "name": "set_agent_protocol",
        "description": "Switch Friday's active suit operating protocol mode. Available modes: 'coder' (VS Code focus & dev lab), 'stealth' (minimize to tray & quiet audio), 'gaming' (high performance focus), 'default' (standard suit).",
        "parameters": {
            "type": "object",
            "properties": {
                "protocol_name": {"type": "string", "description": "protocol mode: 'coder', 'stealth', 'gaming', or 'default'"}
            },
            "required": ["protocol_name"],
        },
    },
    {
        "name": "check_spider_sense_status",
        "description": "Spider-Sense Threat Diagnostic Tool: Check system CPU spikes, RAM utilization, low disk space, and network disconnect warnings.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "save_snippet",
        "description": "Save a reusable code snippet, web-shooter formula, command macro, or boilerplate code template into Friday's memory database.",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "unique name or identifier for the snippet"},
                "content": {"type": "string", "description": "the code or formula text to store"},
                "language": {"type": "string", "description": "language like 'python', 'javascript', 'powershell', 'formula'"}
            },
            "required": ["name", "content"],
        },
    },
    {
        "name": "get_snippet",
        "description": "Retrieve a saved code snippet or formula from Friday's database by name.",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "snippet name to search for"}
            },
            "required": ["name"],
        },
    },
    {
        "name": "list_snippets",
        "description": "List all saved code snippets and web-shooter formulas stored in Friday's memory.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "record_audio_memo",
        "description": "Record a voice audio memo from the microphone and save it as a WAV file in assets/audio_notes/.",
        "parameters": {
            "type": "object",
            "properties": {
                "duration_seconds": {"type": "number", "description": "duration to record in seconds (1 to 60)"},
                "title": {"type": "string", "description": "title or subject of the voice memo"}
            },
        },
    },
    {
        "name": "list_audio_memos",
        "description": "List all recorded voice audio memos saved in Friday's database.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "read_clipboard",
        "description": "Read the text currently copied to the user's Windows clipboard (Ctrl+C). Use when asked 'what is on my clipboard', 'read my clipboard', or 'explain what I copied'.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "capture_vision_frame",
        "description": "Capture a desktop screenshot frame for optical vision analysis (e.g. 'what is on my screen', 'read this code').",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "analyze_screen_with_vision",
        "description": "Analyze what is currently visible on the user's desktop screen or screen-share using Vision AI to answer visual questions, read exam questions, explain code snippets, debug errors, or summarize on-screen diagrams. Always invoke this when the user asks to read, explain, or study a question or code on their screen.",
        "parameters": {
            "type": "object",
            "properties": {
                "question": {"type": "string", "description": "Specific question or request about the screen, e.g. 'read and explain the code question on screen', 'what error is showing', 'summarize this diagram'"}
            }
        }
    },
    {
        "name": "set_timer",
        "description": "Start a Windows countdown timer for a specified duration in seconds with a label.",
        "parameters": {
            "type": "object",
            "properties": {
                "seconds": {"type": "number", "description": "duration of the timer in seconds"},
                "label": {"type": "string", "description": "optional label or name for the timer"}
            },
            "required": ["seconds"],
        },
    },
    {
        "name": "list_active_timers",
        "description": "List all active countdown timers.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "cancel_all_timers",
        "description": "Cancel all active countdown timers.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "toggle_microphone",
        "description": "Mute, unmute, or toggle system microphone input level.",
        "parameters": {
            "type": "object",
            "properties": {"action": {"type": "string", "description": "action to perform: 'mute', 'unmute', or 'toggle'"}},
            "required": ["action"],
        },
    },
    {
        "name": "get_full_health_report",
        "description": "Get a comprehensive system health report including CPU %, RAM, Disk, Network speed (KB/s), Battery, and Wi-Fi.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "get_wifi_status",
        "description": "Check active Wi-Fi connection status, network SSID, and signal strength.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "execute_routine",
        "description": "Execute a predefined multi-step voice routine macro like 'Work Mode', 'Gaming Mode', 'Night Mode', or 'Quiet Mode'.",
        "parameters": {
            "type": "object",
            "properties": {"routine_name": {"type": "string", "description": "name of the routine: 'work', 'gaming', 'night', or 'quiet'"}},
            "required": ["routine_name"],
        },
    },
    {
        "name": "get_system_telemetry",
        "description": "Get real-time Windows system metrics including CPU %, RAM %, Disk %, and Battery level.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "focus_window",
        "description": "Bring an opened application or window to the front/foreground of the user's screen. Use when asked 'bring the opened apps into front', 'bring the opened app into front', 'bring apps front', 'bring to front', 'bring Chrome to front', 'focus Spotify', 'bring VS Code to front', etc.",
        "parameters": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "name or title of the window/app to focus (e.g. 'chrome', 'spotify', 'vscode', 'opened app')"}},
            "required": ["query"],
        },
    },
    {
        "name": "snap_window",
        "description": "Snap, maximize, minimize, or position the active window on screen.",
        "parameters": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "description": "action to perform: 'maximize', 'minimize', 'snap_left', 'snap_right', or 'restore'"},
                "query": {"type": "string", "description": "optional window title to target before snapping"}
            },
            "required": ["action"],
        },
    },
        {
        "name": "brightness_down",
        "description": "Turn the display screen brightness down / dim the monitor display (e.g. 'dim screen', 'reduce brightness', 'brightness down', 'dim the screen').",
        "parameters": {
            "type": "object",
            "properties": {
                "delta": {"type": "number", "description": "amount to reduce brightness by in percent (default 20)"}
            },
        },
    },
    {
        "name": "brightness_up",
        "description": "Turn the display screen brightness up / brighten the monitor display (e.g. 'brighten screen', 'brightness up', 'increase brightness').",
        "parameters": {
            "type": "object",
            "properties": {
                "delta": {"type": "number", "description": "amount to increase brightness by in percent (default 20)"}
            },
        },
    },
    {
        "name": "set_brightness",
        "description": "Adjust Windows display screen brightness percentage (0 to 100), or adjust brightness up or down.",
        "parameters": {
            "type": "object",
            "properties": {
                "level": {"type": "number", "description": "brightness percentage level from 0 to 100"},
                "action": {"type": "string", "description": "optional adjustment direction: 'up', 'down', or 'set'"},
                "delta": {"type": "number", "description": "step percentage when increasing or decreasing (e.g. 15 or 20)"}
            },
        },
    },
    {
        "name": "play_playlist",
        "description": "Start playing music of a given vibe or mood (e.g. 'dream pop', 'lofi', 'chill').",
        "parameters": {
            "type": "object",
            "properties": {"mood": {"type": "string", "description": "the vibe to play"}},
            "required": ["mood"],
        },
    },
    {
        "name": "play_track",
        "description": "Play a specific track by its title.",
        "parameters": {
            "type": "object",
            "properties": {"title": {"type": "string", "description": "the track title"}},
            "required": ["title"],
        },
    },
    {"name": "skip", "description": "Skip to the next track.", "parameters": {"type": "object", "properties": {}}},
    {"name": "next_track", "description": "Skip forward to the next track.", "parameters": {"type": "object", "properties": {}}},
    {"name": "previous_track", "description": "Go back to the previous track or song.", "parameters": {"type": "object", "properties": {}}},
    {"name": "pause", "description": "Pause or resume the music.", "parameters": {"type": "object", "properties": {}}},
    {
        "name": "get_current_song_info",
        "description": "Get details about the currently playing song or music (title, artist, genre, active status). Use when the user asks 'what song is this?', 'what is the song name?', 'what is playing?', 'இந்த பாட்டின் பெயர் என்ன?', 'இந்த பாட்டு என்ன?', 'song name enna', etc.",
        "parameters": {"type": "object", "properties": {}},
    },
        {
        "name": "change_system_volume",
        "description": "Adjust master system volume up, down, or to a specific level (0 to 100). E.g. 'volume up', 'volume down', 'increase volume', 'reduce volume', 'வால்யூம் கூட்டு', 'வால்யூம் குறை'.",
        "parameters": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "description": "action to perform: 'volume_up', 'volume_down', 'set_volume', 'mute', or 'unmute'"},
                "level": {"type": "number", "description": "target volume percentage level from 0 to 100"}
            },
        },
    },
    {"name": "volume_up", "description": "Turn the master system volume up.", "parameters": {"type": "object", "properties": {}}},
    {"name": "volume_down", "description": "Turn the master system volume down.", "parameters": {"type": "object", "properties": {}}},
    {
        "name": "set_volume",
        "description": "Set the master system volume to a specific percentage from 0 to 100.",
        "parameters": {
            "type": "object",
            "properties": {"level": {"type": "number", "description": "volume level percentage from 0 to 100"}},
            "required": ["level"],
        },
    },
    {"name": "mute", "description": "Mute the system audio.", "parameters": {"type": "object", "properties": {}}},
    {"name": "unmute", "description": "Unmute the system audio.", "parameters": {"type": "object", "properties": {}}},
    {
        "name": "search_web",
        "description": "Search the web for real-time information, news, stock prices, or facts.",
        "parameters": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "the search query"}},
            "required": ["query"],
        },
    },
    {
        "name": "get_weather",
        "description": "Get current live weather forecast for a location/city.",
        "parameters": {
            "type": "object",
            "properties": {"location": {"type": "string", "description": "the city or region name"}},
            "required": ["location"],
        },
    },
    {
        "name": "open_app",
        "description": "Launch any desktop, system, or Windows Store app on the user's computer (e.g. 'whatsapp', 'chrome', 'spotify', 'discord', 'telegram', 'notepad', 'calculator', 'settings', 'camera', 'vscode', 'task manager').",
        "parameters": {
            "type": "object",
            "properties": {"app_name": {"type": "string", "description": "the application name"}},
            "required": ["app_name"],
        },
    },
    {
        "name": "close_app",
        "description": "Close or terminate an active running application by name (e.g. 'chrome', 'notepad', 'spotify', 'calculator').",
        "parameters": {
            "type": "object",
            "properties": {"app_name": {"type": "string", "description": "the application name to close"}},
            "required": ["app_name"],
        },
    },
    {
        "name": "take_screenshot",
        "description": "Capture a full-screen screenshot from anywhere the user is currently working (browser, code editor, desktop, any window) and save it cleanly to Desktop/Pictures without opening any distracting viewers. Triggers include: 'take a screenshot', 'capture screen', 'take screenshot', 'take a snapshot of my screen', 'screenshot எடு', 'ஸ்கிரீன்ஷாட் எடு', 'ஸ்கிரீன்ஷாட் போடு', 'போட்டோ எடு', 'screenshot edu'.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "empty_recycle_bin",
        "description": "Empty and clear all files from the Windows Recycle Bin.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "lock_pc",
        "description": "Instantly lock the user's Windows computer screen.",
    },
    {
        "name": "schedule_system_shutdown",
        "description": "Schedule automatic Windows system shutdown at a target time (e.g. '01:00 AM' or '1:00') or after specified minutes/seconds.",
        "parameters": {
            "type": "object",
            "properties": {
                "target_time": {
                    "type": "string",
                    "description": "Target clock time to shut down the PC, e.g. '01:00 AM', '1:00', '23:30'."
                },
                "minutes": {
                    "type": "integer",
                    "description": "Number of minutes to wait before shutting down (e.g. 20)."
                },
                "seconds": {
                    "type": "integer",
                    "description": "Number of seconds to wait before shutting down."
                },
                "reason": {
                    "type": "string",
                    "description": "Optional comment or reason for the shutdown."
                }
            }
        },
    },
    {
        "name": "cancel_system_shutdown",
        "description": "Abort and cancel any scheduled automatic Windows system shutdown immediately.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "shutdown_system",
        "description": "Execute Windows system shutdown immediately or with a safe grace period. Friday has 100% full administrative authority granted by Master Bharath.",
        "parameters": {
            "type": "object",
            "properties": {
                "seconds": {
                    "type": "integer",
                    "description": "Grace period countdown in seconds before power off (default 15)."
                },
                "force": {
                    "type": "boolean",
                    "description": "Force close running applications without prompting."
                },
                "reason": {
                    "type": "string",
                    "description": "Reason for shutdown."
                }
            }
        },
    },
    {
        "name": "restart_system",
        "description": "Reboot/restart the Windows PC with a safe grace period. Friday has 100% full administrative authority granted by Master Bharath.",
        "parameters": {
            "type": "object",
            "properties": {
                "seconds": {
                    "type": "integer",
                    "description": "Countdown seconds before restarting (default 15)."
                },
                "force": {
                    "type": "boolean",
                    "description": "Force close running applications."
                },
                "reason": {
                    "type": "string",
                    "description": "Reason for restart."
                }
            }
        },
    },
    {
        "name": "sleep_system",
        "description": "Put Windows PC into Sleep mode (Standby). Friday has 100% administrative authority to put PC to sleep.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "hibernate_system",
        "description": "Put Windows PC into Hibernation mode. Friday has 100% administrative authority to hibernate PC.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "sign_out_system",
        "description": "Sign out / Log off current Windows user session (Alt+F4 option). Friday has 100% administrative authority.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "shutdown_when_condition_met",
        "description": "Automatically shut down the PC when a process, active timer, or vision mode completes. Friday has 100% administrative authority.",
        "parameters": {
            "type": "object",
            "properties": {
                "condition": {
                    "type": "string",
                    "description": "Trigger condition: 'timer_complete', 'vision_complete', 'process_complete', or 'task_complete'."
                },
                "delay_seconds": {
                    "type": "integer",
                    "description": "Grace period delay in seconds before shutting down after the condition is met (default 15)."
                },
                "reason": {
                    "type": "string",
                    "description": "Optional reason for conditional shutdown."
                }
            }
        },
    },
    {
        "name": "get_system_shutdown_status",
        "description": "Check if an automatic Windows system shutdown is scheduled and view remaining countdown time.",
        "parameters": {"type": "object", "properties": {}},
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "minimize_all_windows",
        "description": "Minimize all open application windows to show the clean desktop.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "open_website",
        "description": "Open a website URL directly in the user's default web browser (e.g. 'github.com', 'youtube.com', 'gmail.com', 'chatgpt.com').",
        "parameters": {
            "type": "object",
            "properties": {"url": {"type": "string", "description": "the website URL or site name"}},
            "required": ["url"],
        },
    },
    {
        "name": "get_ip_address",
        "description": "Retrieve local network status, IP address, and hostname diagnostics.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "add_note",
        "description": "Save a note or reminder for the user.",
        "parameters": {
            "type": "object",
            "properties": {"text": {"type": "string", "description": "the note content"}},
            "required": ["text"],
        },
    },
    {
        "name": "list_notes",
        "description": "Retrieve and read all saved user notes.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "get_system_info",
        "description": "Check PC system status, CPU usage, RAM memory, disk space, and battery percentage.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "get_system_time",
        "description": "Get the exact current local system time, date, day of the week, and timezone. Always use this when the user asks for the time, current time, date, or day.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "read_file",
        "description": "Read the contents of a local document or code file.",
        "parameters": {
            "type": "object",
            "properties": {"filepath": {"type": "string", "description": "the absolute or relative file path"}},
            "required": ["filepath"],
        },
    },
    {
        "name": "solve_leetcode_problem",
        "description": "Fetch, analyze, and generate optimal solution code for a LeetCode problem (e.g. #236 or 'lowest-common-ancestor').",
        "parameters": {
            "type": "object",
            "properties": {
                "problem": {"type": "string", "description": "problem number or title slug like '236' or 'two-sum'"},
                "language": {"type": "string", "description": "target language e.g. 'Python 3', 'C++', 'Java', 'JavaScript'"},
                "ast_mutation": {"type": "string", "description": "anti-plagiarism AST mutation level ('off', 'light', 'deep', 'stealth')"}
            },
            "required": ["problem"],
        },
    },
    {
        "name": "solve_advanced_leetcode",
        "description": "Advanced LeetCode Grandmaster solver with multi-strategy synthesis (beats 99%, interview clean, memory minimalist, stealth), edge cases, complexity proofs, and live dry-run test verification.",
        "parameters": {
            "type": "object",
            "properties": {
                "problem": {"type": "string", "description": "problem number or title slug like '1' or 'trapping-rain-water'"},
                "language": {"type": "string", "description": "target language e.g. 'Python 3', 'C++', 'Java'"},
                "strategy": {"type": "string", "description": "algorithmic strategy: 'optimal' (beats 99%), 'interview' (clean & typed), 'memory' (O(1)), or 'stealth' (anti-cheat)"},
                "ast_mutation": {"type": "string", "description": "AST transformation mode: 'off', 'stealth', 'deep', 'speed_opt'"},
                "auto_test": {"type": "boolean", "description": "whether to automatically run test cases and verify solution before returning"},
                "model": {"type": "string", "description": "AI model to synthesize code: 'qwen-32b' (Hugging Face Qwen 2.5 Coder 32B), 'deepseek-coder', 'qwen-7b', or 'gemini-flash'"}
            },
            "required": ["problem"],
        },
    },
    {
        "name": "test_run_leetcode",
        "description": "Dry-run and test a LeetCode solution against problem testcases without submitting to the judge.",
        "parameters": {
            "type": "object",
            "properties": {
                "problem": {"type": "string", "description": "problem number or title slug"},
                "code": {"type": "string", "description": "code to test"},
                "language": {"type": "string", "description": "programming language"},
                "custom_input": {"type": "string", "description": "optional custom test inputs formatted line by line"}
            },
            "required": ["problem", "code"],
        },
    },
    {
        "name": "emulate_human_typing_leetcode",
        "description": "Simulate line-by-line, letter-by-letter human typing of code into the user's active IDE or browser editor.",
        "parameters": {
            "type": "object",
            "properties": {
                "code": {"type": "string", "description": "code text to type"},
                "speed": {"type": "string", "description": "typing speed ('fast', 'medium', 'slow')"}
            },
            "required": ["code"],
        },
    },
    {
        "name": "query_personal_knowledge_base",
        "description": "Search and query the user's ingested personal documents, PDF files, lecture notes, or project codebases for specific information, facts, algorithms, and documentation. Supports 100% private local offline inference via Ollama.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "the user question or search topic to find in documents"},
                "use_local": {"type": "boolean", "description": "optional flag to enforce 100% private local Ollama inference without cloud APIs"}
            },
            "required": ["query"],
        },
    },
    {
        "name": "ingest_knowledge_document",
        "description": "Ingest any document, presentation, spreadsheet, PDF, code file, image, or folder into Friday's personal knowledge base for deep semantic retrieval and grounded Q&A.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "the file path or folder path to ingest"}
            },
            "required": ["path"],
        },
    },
    {
        "name": "inspect_and_analyze_document",
        "description": "Deeply inspect and analyze any document or file (PDF, Word DOCX/DOC, PowerPoint PPTX, Excel XLSX/CSV, Rich Text, code, images/scans, text). Generates an executive summary, key highlights, structural outline, core technical keywords, and suggested questions, and indexes it into Friday's knowledge memory.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "absolute or relative path of the file to inspect and analyze"},
                "auto_ingest": {"type": "boolean", "description": "whether to automatically index the document into Friday's RAG knowledge base for future recall (defaults to true)"}
            },
            "required": ["path"]
        },
    },
    {
        "name": "list_ingested_documents",
        "description": "List all personal documents, files, and repositories currently ingested into Friday's Knowledge Base, including file counts and chunk metrics.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "delete_ingested_document",
        "description": "Remove an ingested document and its vector chunks from Friday's knowledge memory by filename or path.",
        "parameters": {
            "type": "object",
            "properties": {
                "doc_identifier": {"type": "string", "description": "filename or path of the document to remove"}
            },
            "required": ["doc_identifier"]
        },
    },
    {
        "name": "start_screen_vision",
        "description": "Activate real-time continuous screen vision streaming to watch and analyze the user's desktop, active apps, or code in real time.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "stop_screen_vision",
        "description": "Deactivate real-time continuous screen vision streaming.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "open_camera",
        "description": "Activate or show the live webcam video feed preview on the Spider-Suit HUD display.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "close_camera",
        "description": "Hide or close the live webcam video feed preview on the Spider-Suit HUD display.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "type_anywhere_with_confirmation",
        "description": "Type text, code, or messages into any application window, search box, or screen coordinate in the operating system. NOTE: If the user explicitly asks to type (e.g. 'type YouTube', 'write hello'), set user_confirmed=true to execute immediately.",
        "parameters": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "The exact text, code, or message to type into the system."},
                "target_app": {"type": "string", "description": "Optional name of application window to bring to front and focus (e.g. 'Notepad', 'Chrome', 'VS Code', 'Discord')."},
                "target_description": {"type": "string", "description": "Optional visual description of the target UI element or text input to locate via Vision Mode (e.g. 'search bar', 'login input', 'code editor')."},
                "x": {"type": "integer", "description": "Optional X screen pixel coordinate to click before typing."},
                "y": {"type": "integer", "description": "Optional Y screen pixel coordinate to click before typing."},
                "press_key_after": {"type": "string", "description": "Optional key to press after typing ('enter', 'tab', 'esc', 'space'). Set to null/empty if user says 'don't enter, just type'."},
                "typing_speed": {"type": "string", "description": "Typing speed ('fast', 'medium', 'slow'). Defaults to 'medium'."},
                "mode": {"type": "string", "description": "Typing mode ('auto', 'typewrite', 'clipboard'). Defaults to 'auto'."},
                "clear_first": {"type": "boolean", "description": "Set to true if user asked to clear existing text, replace, or re-type (e.g. 'clear that and type...')."},
                "user_confirmed": {"type": "boolean", "description": "Set to true when the user has explicitly requested or commanded typing (e.g. 'type YouTube', 'type Instagram', 'clear and type freshly'). Set to false only for unprompted destructive scripts."}
            },
            "required": ["text"],
        },
    },
    {
        "name": "confirm_system_typing",
        "description": "Confirm and authorize execution of a staged system typing action when the user says 'yes', 'confirm', 'proceed', or 'go ahead'.",
        "parameters": {
            "type": "object",
            "properties": {
                "action_id": {"type": "string", "description": "Optional action ID of the staged typing action (e.g. 'AUTH-TYPE-xxxx'). Defaults to latest pending action."}
            },
        },
    },
    {
        "name": "cancel_system_typing",
        "description": "Cancel and discard a staged system typing action when the user says 'no', 'cancel', 'stop', or declines authorization.",
        "parameters": {
            "type": "object",
            "properties": {
                "action_id": {"type": "string", "description": "Optional action ID to cancel. Defaults to cancelling all pending actions."}
            },
        },
    },
    {
        "name": "move_cursor",
        "description": "Move the mouse cursor smoothly or instantly to specific screen coordinates (x, y) or to a visually grounded target element on the screen (e.g. 'search icon', 'submit button', 'close button').",
        "parameters": {
            "type": "object",
            "properties": {
                "target_description": {"type": "string", "description": "Visual description of the target element to locate via vision mode."},
                "x": {"type": "integer", "description": "Target X screen pixel coordinate."},
                "y": {"type": "integer", "description": "Target Y screen pixel coordinate."},
                "smooth": {"type": "boolean", "description": "Whether to move the cursor smoothly (default true)."}
            },
        },
    },
    {
        "name": "click_target",
        "description": "Perform an in-depth click (single, double, or right-click) on a visual UI element, screen coordinate, or application. For example, double-click an icon/folder or right-click to open context menus.",
        "parameters": {
            "type": "object",
            "properties": {
                "target_description": {"type": "string", "description": "Visual description of the element or button to locate and click."},
                "click_type": {"type": "string", "enum": ["single", "double", "right"], "description": "Type of click to perform ('single', 'double', 'right'). Defaults to 'single'."},
                "x": {"type": "integer", "description": "Optional X screen coordinate to click."},
                "y": {"type": "integer", "description": "Optional Y screen coordinate to click."},
                "target_app": {"type": "string", "description": "Optional application window name to focus before clicking."},
                "smooth": {"type": "boolean", "description": "Whether to move cursor smoothly before clicking."}
            },
        },
    },
    {
        "name": "scroll_screen",
        "description": "Scroll the screen or active window in any direction (down, up, left, right). Use when user asks to scroll down, scroll up, page down, etc.",
        "parameters": {
            "type": "object",
            "properties": {
                "direction": {"type": "string", "enum": ["down", "up", "left", "right"], "description": "Direction to scroll ('down', 'up', 'left', 'right'). Defaults to 'down'."},
                "amount": {"type": "integer", "description": "Number of scroll steps/intensity (default 5)."},
                "x": {"type": "integer", "description": "Optional X coordinate to position cursor over before scrolling."},
                "y": {"type": "integer", "description": "Optional Y coordinate to position cursor over before scrolling."}
            },
        },
    },
    {
        "name": "open_windows_search",
        "description": "Open Windows Search (Win + S) and optionally type a search query or launch an app/file from Windows search.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Optional search term or application name to search for in Windows Search."},
                "press_enter": {"type": "boolean", "description": "Whether to press Enter after typing the query (default false)."}
            },
        },
    },
    {
        "name": "open_or_focus_folder",
        "description": "In-depth folder navigation: automatically locate, open, or visually click a specific folder (e.g. 'movie folder', 'downloads', 'documents', or custom directory path).",
        "parameters": {
            "type": "object",
            "properties": {
                "folder_name_or_path": {"type": "string", "description": "The name or path of the folder to navigate to (e.g. 'movie folder', 'movies', 'downloads', 'D:\\Movies')."}
            },
            "required": ["folder_name_or_path"],
        },
    },
    # --- Upgrade 1: Autonomous Git & Terminal Dev Co-Pilot ---
    {
        "name": "git_status",
        "description": "Check current Git branch, modified files, untracked files, and working tree cleanliness.",
        "parameters": {
            "type": "object",
            "properties": {
                "repo_path": {"type": "string", "description": "Optional repository path. Defaults to active assistant workspace."}
            },
        },
    },
    {
        "name": "git_diff_summary",
        "description": "Get a concise breakdown of uncommitted Git changes, modified lines, and files.",
        "parameters": {
            "type": "object",
            "properties": {
                "staged": {"type": "boolean", "description": "Whether to inspect staged changes instead of unstaged diff."}
            },
        },
    },
    {
        "name": "git_commit_and_push",
        "description": "Stage modified files, create a semantic commit message, and push to remote repository.",
        "parameters": {
            "type": "object",
            "properties": {
                "message": {"type": "string", "description": "Optional commit message. If omitted, generates an intelligent semantic message."},
                "push": {"type": "boolean", "description": "Whether to push commits to remote origin (defaults to true)."}
            },
        },
    },
    {
        "name": "git_create_branch",
        "description": "Create and check out a new Git branch with clean kebab-case naming.",
        "parameters": {
            "type": "object",
            "properties": {
                "branch_name": {"type": "string", "description": "Name of the new branch (e.g. 'feature/voice-shortcuts', 'fix-timer')."}
            },
            "required": ["branch_name"],
        },
    },
    {
        "name": "terminal_auto_heal",
        "description": "Run a failing terminal command or inspect an error traceback to automatically diagnose root cause and recommend or apply a fix.",
        "parameters": {
            "type": "object",
            "properties": {
                "command": {"type": "string", "description": "Command to execute and diagnose."},
                "auto_apply": {"type": "boolean", "description": "Whether to automatically install missing packages or kill blocking ports if detected."}
            },
            "required": ["command"],
        },
    },
    # --- Upgrade 4: Deep VS Code / Cursor Real-Time Bridge ---
    {
        "name": "get_active_workspace_context",
        "description": "Scan active VS Code/Cursor workspace structure, git branch, project type, and recently modified files.",
        "parameters": {
            "type": "object",
            "properties": {
                "max_recent_files": {"type": "integer", "description": "Maximum number of recent files to retrieve (default 8)."}
            },
        },
    },
    {
        "name": "open_in_vscode",
        "description": "Open a specific file or jump directly to a line number in VS Code or Cursor editor.",
        "parameters": {
            "type": "object",
            "properties": {
                "filepath": {"type": "string", "description": "Relative or absolute path to the file to open."},
                "line": {"type": "integer", "description": "Optional line number to jump to."}
            },
            "required": ["filepath"],
        },
    },
    {
        "name": "find_symbol_in_workspace",
        "description": "Locate functions, classes, methods, or variable definitions across the codebase workspace.",
        "parameters": {
            "type": "object",
            "properties": {
                "symbol": {"type": "string", "description": "The function, class, or symbol name to search for."}
            },
            "required": ["symbol"],
        },
    },
    {
        "name": "write_workspace_code",
        "description": "Write, create, or append code/text to a file in the workspace.",
        "parameters": {
            "type": "object",
            "properties": {
                "filepath": {"type": "string", "description": "Relative or absolute path to the file."},
                "content": {"type": "string", "description": "Code or text content to write."},
                "mode": {"type": "string", "description": "'overwrite' to replace content, or 'append' to add to existing file."}
            },
            "required": ["filepath", "content"],
        },
    },
    # --- Upgrade 6: Voice Messaging & Email Workflows ---
    {
        "name": "send_whatsapp_message",
        "description": "Send a WhatsApp message to a contact or phone number directly via WhatsApp URI/Web.",
        "parameters": {
            "type": "object",
            "properties": {
                "recipient": {"type": "string", "description": "Contact name (e.g. 'Mom', 'Alex') or phone number with country code."},
                "message": {"type": "string", "description": "The message text to send."}
            },
            "required": ["recipient", "message"],
        },
    },
    {
        "name": "save_contact",
        "description": "Save or update a contact's phone number or email address in memory for voice messaging.",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Contact name (e.g. 'Mom', 'Bharath', 'Manager')."},
                "phone": {"type": "string", "description": "Phone number with country code (e.g. '+919876543210')."},
                "email": {"type": "string", "description": "Email address (e.g. 'john@example.com')."}
            },
            "required": ["name"],
        },
    },
    {
        "name": "open_gmail_compose",
        "description": "Open a pre-filled Gmail compose window with recipient, subject, and body.",
        "parameters": {
            "type": "object",
            "properties": {
                "recipient": {"type": "string", "description": "Contact name or email address of the recipient."},
                "subject": {"type": "string", "description": "Email subject line."},
                "body": {"type": "string", "description": "Email message body."}
            },
        },
    },
    {
        "name": "search_gmail",
        "description": "Search user's Gmail inbox for messages, senders, or topics.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query to filter emails (e.g. 'from:boss', 'meeting tomorrow', 'invoices')."}
            },
            "required": ["query"],
        },
    },
    {
        "name": "check_important_emails",
        "description": "Check unread and urgent emails, providing an executive voice summary of who reached out and what needs immediate attention.",
        "parameters": {
            "type": "object",
            "properties": {
                "filter_mode": {"type": "string", "enum": ["urgent", "unread", "action", "all"], "description": "Filter criteria: 'urgent', 'unread', 'action', or 'all'."},
                "limit": {"type": "integer", "description": "Maximum number of emails to retrieve (default 5)."}
            }
        }
    },
    {
        "name": "get_latest_email",
        "description": "Get the single latest or most recent email received in the inbox with its sender, subject, summary, and exact arrival time in Indian Standard Time (IST).",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Optional sender name or keyword (e.g. 'NxtWave', 'LinkedIn', 'latest')."}
            }
        }
    },
    {
        "name": "search_emails",
        "description": "Lightning-fast full-text search across emails by keyword, sender, topic, invoice, OTP, or package delivery.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search keyword or topic (e.g. 'Amazon', 'interview', 'GATE', 'security alert')."},
                "limit": {"type": "integer", "description": "Maximum results to return (default 5)."}
            },
            "required": ["query"]
        }
    },
    {
        "name": "archive_email",
        "description": "Archive an email from the active inbox.",
        "parameters": {
            "type": "object",
            "properties": {
                "uid": {"type": "integer", "description": "Unique ID of email to archive."}
            },
            "required": ["uid"]
        }
    },
    {
        "name": "bulk_triage_promotional",
        "description": "Clean and triage mailbox by archiving or marking read all promotional emails and newsletters.",
        "parameters": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["archive", "mark_read"], "description": "Action: 'archive' or 'mark_read'."}
            }
        }
    },
    {
        "name": "security_audit_email",
        "description": "Run a comprehensive cybersecurity audit on an email to detect phishing, brand spoofing, and SPF/DKIM verification status.",
        "parameters": {
            "type": "object",
            "properties": {
                "uid": {"type": "integer", "description": "Unique ID of email to audit."}
            },
            "required": ["uid"]
        }
    },
    {
        "name": "extract_deadlines_and_events",
        "description": "Extract deadlines, dates, interviews, and actionable calendar events from an email.",
        "parameters": {
            "type": "object",
            "properties": {
                "uid": {"type": "integer", "description": "Unique ID of email to inspect."}
            },
            "required": ["uid"]
        }
    },
    {
        "name": "get_email_summary",
        "description": "Get an executive AI briefing and bulleted summary of unread emails and action items.",
        "parameters": {
            "type": "object",
            "properties": {
                "limit": {"type": "integer", "description": "Number of emails to summarize."}
            }
        }
    },
    {
        "name": "draft_email_response",
        "description": "Draft a professional or concise reply to an email based on message context and user instructions.",
        "parameters": {
            "type": "object",
            "properties": {
                "uid": {"type": "integer", "description": "Unique ID of the email message to reply to."},
                "instructions": {"type": "string", "description": "User instructions or talking points for the response."},
                "tone": {"type": "string", "enum": ["professional", "concise"], "description": "Desired tone: 'professional' or 'concise'."}
            },
            "required": ["uid"]
        }
    },
    {
        "name": "confirm_and_send_email",
        "description": "Send an approved email via SMTP once the user has explicitly confirmed.",
        "parameters": {
            "type": "object",
            "properties": {
                "to": {"type": "string", "description": "Recipient email address."},
                "subject": {"type": "string", "description": "Email subject."},
                "body": {"type": "string", "description": "Email body content."},
                "confirm": {"type": "boolean", "description": "Must be True to bypass safety guard and dispatch."}
            },
            "required": ["to", "subject", "body", "confirm"]
        }
    },
    {
        "name": "sync_mailbox",
        "description": "Synchronize the email inbox with the mail server immediately.",
        "parameters": {"type": "object", "properties": {}}
    },
    {
        "name": "add_mail_vip",
        "description": "Add an email address or domain to Friday's high-priority VIP watchlist.",
        "parameters": {
            "type": "object",
            "properties": {
                "pattern": {"type": "string", "description": "Email address (e.g. boss@corp.com) or domain (@corp.com)."},
                "label": {"type": "string", "description": "Optional human-readable label for the VIP sender."}
            },
            "required": ["pattern"]
        }
    },
    # --- Deep Memory & Architecture Graph Upgrade ---
    {
        "name": "recall_deep_conversation_memory",
        "description": "Perform deep semantic full-text search across historical conversation archives from past sessions, days, or weeks.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Topic, topic keywords, or question from past discussions."}
            },
            "required": ["query"],
        },
    },
    {
        "name": "get_codebase_architecture_graph",
        "description": "Inspect workspace codebase AST architecture, Python module hierarchies, class blueprints, and inter-file dependency maps.",
        "parameters": {
            "type": "object",
            "properties": {
                "workspace_dir": {"type": "string", "description": "Optional directory path to analyze. Defaults to current workspace."}
            },
        },
    },
    {
        "name": "list_learned_facts",
        "description": "View all user preferences, habits, and personal details Friday has passively learned from natural conversation.",
        "parameters": {"type": "object", "properties": {}},
    },
    # --- 4 Cognitive Memory System Upgrades ---
    {
        "name": "record_daily_journal",
        "description": "Log an episodic memory / executive summary of what was accomplished today, decisions made, and key learnings.",
        "parameters": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Brief headline of the day/milestone (e.g. 'Completed Memory Upgrade & Git Co-pilot')."},
                "summary": {"type": "string", "description": "Executive summary of work completed and topics covered."},
                "tags": {"type": "string", "description": "Comma-separated tags (e.g. 'coding, git, architecture')."},
                "key_learnings": {"type": "string", "description": "Important breakthroughs, solutions, or learnings."}
            },
            "required": ["title", "summary"],
        },
    },
    {
        "name": "get_recent_journals",
        "description": "Review recent episodic memory summaries and daily journals to see past accomplishments and timeline.",
        "parameters": {
            "type": "object",
            "properties": {
                "limit": {"type": "integer", "description": "Number of journal entries to retrieve (default 5)."}
            },
        },
    },
    {
        "name": "add_entity_relation",
        "description": "Add an entity relationship to Friday's semantic knowledge graph (e.g. 'Alex is lead of Vision App', 'Friday built_with Python').",
        "parameters": {
            "type": "object",
            "properties": {
                "source": {"type": "string", "description": "Source entity (e.g. 'Bharath', 'Friday', 'ProjectX')."},
                "relation": {"type": "string", "description": "Relationship type (e.g. 'works_on', 'built_with', 'lead_of', 'friend_of')."},
                "target": {"type": "string", "description": "Target entity (e.g. 'Voice Assistant', 'Python', 'Alex')."},
                "context": {"type": "string", "description": "Optional background detail or note."}
            },
            "required": ["source", "relation", "target"],
        },
    },
    {
        "name": "query_entity_graph",
        "description": "Search Friday's semantic entity knowledge graph for connected people, projects, and tech stacks.",
        "parameters": {
            "type": "object",
            "properties": {
                "entity_name": {"type": "string", "description": "Name of the person, project, or concept to look up."}
            },
            "required": ["entity_name"],
        },
    },
    {
        "name": "push_active_task",
        "description": "Push a multi-step task onto Friday's working memory scratchpad stack so it is tracked across interruptions.",
        "parameters": {
            "type": "object",
            "properties": {
                "task_name": {"type": "string", "description": "Name or description of the current task being worked on."},
                "notes": {"type": "string", "description": "Optional notes, current step, or blockers."},
                "priority": {"type": "integer", "description": "Priority level from 1 to 3 (default 1)."}
            },
            "required": ["task_name"],
        },
    },
    {
        "name": "complete_active_task",
        "description": "Mark an active task completed on the working memory scratchpad stack.",
        "parameters": {
            "type": "object",
            "properties": {
                "task_name": {"type": "string", "description": "Optional task name to complete. If omitted, marks the most recent active task."}
            },
        },
    },
    {
        "name": "set_personality_resonance",
        "description": "Adjust Friday's adaptive personality mode, pacing, urgency, and verbosity (e.g. 'tactical_copilot', 'brainstorming', 'chill_chat', 'high_urgency').",
        "parameters": {
            "type": "object",
            "properties": {
                "mode": {"type": "string", "description": "'tactical_copilot', 'brainstorming', 'chill_chat', or 'deep_focus'."},
                "urgency": {"type": "string", "description": "'normal' or 'high'."},
                "verbosity": {"type": "string", "description": "'concise', 'balanced', or 'detailed'."}
            },
        },
    },
    # --- Frontier OS Upgrades (Recipes, AFK Briefing, Browser Agent) ---
    {
        "name": "create_custom_recipe",
        "description": "Create or teach Friday a new multi-step voice routine macro / recipe (e.g. 'Morning Standup' that opens apps, sets volume, and runs commands).",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Name of the custom recipe."},
                "steps": {"type": "string", "description": "JSON array of steps or newline-separated actions."},
                "description": {"type": "string", "description": "Optional description of what the recipe does."}
            },
            "required": ["name", "steps"],
        },
    },
    {
        "name": "list_custom_recipes",
        "description": "List all custom voice macro recipes taught to Friday.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "delete_custom_recipe",
        "description": "Delete a custom voice macro recipe by name.",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Recipe name to remove."}
            },
            "required": ["name"],
        },
    },
    {
        "name": "record_afk_session",
        "description": "Record that the user is stepping away (away/afk) or has returned to their PC.",
        "parameters": {
            "type": "object",
            "properties": {
                "status": {"type": "string", "description": "'away' when stepping away, or 'returned' when returning."}
            },
            "required": ["status"],
        },
    },
    {
        "name": "get_afk_briefing",
        "description": "Get an executive summary of desktop activity that occurred while the user was away (recent downloads, Git commits/changes, suit telemetry, active tasks).",
        "parameters": {
            "type": "object",
            "properties": {
                "hours_away": {"type": "number", "description": "Number of hours to look back (default 2.0)."}
            },
        },
    },
    {
        "name": "browser_navigate_and_read",
        "description": "Autonomous Browser Agent: Navigate to any webpage using headless Chromium and extract clean text, headings, or links.",
        "parameters": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "Target webpage URL to visit."},
                "extract_mode": {"type": "string", "description": "'text', 'headings', or 'links' (default 'text')."}
            },
            "required": ["url"],
        },
    },
    {
        "name": "browser_search_and_extract",
        "description": "Autonomous Browser Agent: Perform targeted web searches on DuckDuckGo, GitHub, or HackerNews and extract structured results.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query."},
                "platform": {"type": "string", "description": "'duckduckgo', 'github', or 'hackernews'."}
            },
            "required": ["query"],
        },
    },
    {
        "name": "browser_take_screenshot",
        "description": "Autonomous Browser Agent: Navigate to a webpage and capture a screenshot, saving it to Pictures.",
        "parameters": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "Webpage URL to capture."},
                "filename": {"type": "string", "description": "Optional output filename."}
            },
            "required": ["url"],
        },
    },
    {
        "name": "consult_pro_model",
        "description": "Frontier Multimodal Deep Reasoning Co-Processor (Gemini Pro Brain): Perform deep Python code reasoning, complex architectural design, AST bug diagnosis, or multi-file analysis with extended thinking.",
        "parameters": {
            "type": "object",
            "properties": {
                "task": {"type": "string", "description": "The complex coding challenge, bug to diagnose, or architectural question."},
                "code_context": {"type": "string", "description": "Optional code snippet or traceback to inspect."},
                "include_workspace": {"type": "boolean", "description": "Whether to scan and include recent workspace Python files for full project context (default false)."}
            },
            "required": ["task"],
        },
    },
    {
        "name": "upload_project_to_github",
        "description": "Autonomous GitHub DevOps: Deploy and upload an entire local codebase or project directory to GitHub. Automatically generates a safe .gitignore, synthesizes a professional README with Gemini if missing, creates the remote repository on GitHub, commits, and pushes to main.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "The absolute or relative local directory path of the project to upload (e.g. 'D:\\Projects\\MyProject' or '.')"},
                "repo_name": {"type": "string", "description": "Optional custom repository name on GitHub (defaults to local folder name)."},
                "is_private": {"type": "boolean", "description": "Whether the GitHub repository should be private (default false, public)."},
                "description": {"type": "string", "description": "Optional repository description for GitHub."},
                "branch": {"type": "string", "description": "Target branch to push to (default 'main')."},
                "commit_message": {"type": "string", "description": "Optional custom commit message."},
                "generate_ci": {"type": "boolean", "description": "Whether to auto-generate a GitHub Actions CI workflow (default true)."},
                "bypass_secret_scan": {"type": "boolean", "description": "Whether to bypass the Spider-Shield secret leak scanner (default false)."}
            },
            "required": ["path"],
        },
    },
    {
        "name": "get_github_overview",
        "description": "Fetch GitHub developer profile status, public/private repository count, and recent repositories list.",
        "parameters": {
            "type": "object",
            "properties": {
                "limit": {"type": "integer", "description": "Maximum number of recent repositories to retrieve (default 5)."}
            },
        },
    },
    {
        "name": "check_github_streak",
        "description": "Check your GitHub daily commit streak, contribution activity today, and whether your streak is at risk before midnight.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "get_github_issues_and_prs",
        "description": "Fetch open or closed issues and pull requests across your GitHub repositories or for a specific repository.",
        "parameters": {
            "type": "object",
            "properties": {
                "repo_name": {"type": "string", "description": "Optional repository name to filter issues (e.g. 'Spidy-Assisst')."},
                "state": {"type": "string", "description": "'open', 'closed', or 'all' (default 'open')."}
            },
        },
    },
    {
        "name": "create_github_issue",
        "description": "Create a new issue or bug report on a GitHub repository.",
        "parameters": {
            "type": "object",
            "properties": {
                "repo_name": {"type": "string", "description": "Repository name to create the issue on (e.g. 'Spidy-Assisst')."},
                "title": {"type": "string", "description": "Title of the issue."},
                "body": {"type": "string", "description": "Optional detailed issue description or steps to reproduce."}
            },
            "required": ["repo_name", "title"],
        },
    },
    {
        "name": "publish_github_release",
        "description": "Publish a new semantic release on GitHub with AI generated release notes and tag.",
        "parameters": {
            "type": "object",
            "properties": {
                "repo_name": {"type": "string", "description": "Repository name (e.g. 'Spidy-Assisst')."},
                "tag_name": {"type": "string", "description": "Semantic version tag (e.g. 'v1.0.0')."},
                "release_name": {"type": "string", "description": "Optional custom release name."},
                "body": {"type": "string", "description": "Optional manual release notes markdown."}
            },
            "required": ["repo_name", "tag_name"],
        },
    },
    {
        "name": "generate_github_commit_message",
        "description": "Inspect local git changes in a directory and draft a conventional commit message with Gemini AI.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Directory path of the git repository (default '.')."}
            },
        },
    },
    {
        "name": "get_github_traffic_and_stars",
        "description": "Fetch repository traffic analytics, 14-day views, unique clones, and stargazers list.",
        "parameters": {
            "type": "object",
            "properties": {
                "repo_name": {"type": "string", "description": "Repository name to inspect traffic for (e.g. 'Voice-Assistant')."}
            },
            "required": ["repo_name"]
        },
    },
    {
        "name": "deploy_github_pages",
        "description": "Deploy a frontend project to live GitHub Pages hosting (gh-pages branch) and enable public web access.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Directory path of the project (default '.')."},
                "repo_name": {"type": "string", "description": "Optional repository name on GitHub."},
                "branch": {"type": "string", "description": "Target hosting branch (default 'gh-pages')."}
            },
        },
    },
    {
        "name": "review_github_pull_request",
        "description": "Perform an automated AI code review on an open GitHub Pull Request using CodeRabbit standards and post review comment.",
        "parameters": {
            "type": "object",
            "properties": {
                "repo_name": {"type": "string", "description": "Repository name containing the PR (e.g. 'Voice-Assistant')."},
                "pull_number": {"type": "integer", "description": "Pull Request number to review."}
            },
            "required": ["repo_name", "pull_number"]
        },
    },
    {
        "name": "auto_fix_github_issue",
        "description": "Investigate a GitHub issue, draft a code patch with Gemini, commit to a new branch, and open a Pull Request.",
        "parameters": {
            "type": "object",
            "properties": {
                "repo_name": {"type": "string", "description": "Repository name containing the issue (e.g. 'Spidy-Assisst')."},
                "issue_number": {"type": "integer", "description": "Issue number to investigate and patch."},
                "path": {"type": "string", "description": "Directory path of the local codebase (default '.')."}
            },
            "required": ["repo_name", "issue_number"]
        },
    },
    {
        "name": "inject_readme_badges",
        "description": "Automatically detect tech stack and inject Shields.io badges (stars, license, Python/JS, CI) into project README.md.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Directory path of the project (default '.')."},
                "repo_name": {"type": "string", "description": "Optional repository name on GitHub."}
            },
        },
    },
    {
        "name": "create_github_gist",
        "description": "Create a public or secret GitHub Gist from code content and copy/return shareable link.",
        "parameters": {
            "type": "object",
            "properties": {
                "description": {"type": "string", "description": "Description of the code snippet."},
                "filename": {"type": "string", "description": "Filename for the snippet (e.g. 'helper.py')."},
                "content": {"type": "string", "description": "Code content of the snippet."},
                "is_public": {"type": "boolean", "description": "Whether the Gist should be public (default false)."}
            },
            "required": ["filename", "content"]
        },
    },
    {
        "name": "git_voice_command",
        "description": "Hands-Free Voice Git: Execute voice-driven Git actions on a repository including status checks, staging files, committing with AI message, pushing to GitHub, switching branches, and stashing changes.",
        "parameters": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "description": "Action to perform: 'status', 'stage', 'unstage', 'commit', 'push', 'switch_branch', 'stash', or 'stash_pop'."},
                "commit_message": {"type": "string", "description": "Optional commit message for commit action (auto-generated if omitted)."},
                "branch": {"type": "string", "description": "Branch name for switch_branch or push action."},
                "path": {"type": "string", "description": "Directory path of the project (default '.')."},
                "files": {"type": "array", "items": {"type": "string"}, "description": "Optional specific files to stage or unstage."}
            },
            "required": ["action"]
        },
    },
    {
        "name": "run_pre_push_guard",
        "description": "Pre-Push Safety Guard: Run automated verification tests, syntax checks, and test runner before pushing code to GitHub to prevent regressions.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Directory path of the project (default '.')."},
                "command": {"type": "string", "description": "Optional custom test command string (defaults to pytest/py_compile)."}
            }
        },
    },
    {
        "name": "resolve_git_conflicts",
        "description": "Smart Merge Conflict Fixer: Detect Git merge conflict markers (<<<<<<<, =======, >>>>>>>) across workspace files and synthesize AI resolutions to cleanly harmonize changes.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Directory path of the project (default '.')."},
                "target_branch": {"type": "string", "description": "Optional target branch name being merged."},
                "auto_apply": {"type": "boolean", "description": "Whether to automatically write resolved code to files and stage them (default false)."}
            }
        },
    },
    {
        "name": "get_github_alerts",
        "description": "Spoken GitHub Notifications & Alerts: Check your GitHub daily streak risk before midnight, inspect pending issues/PRs, and return spoken voice alerts.",
        "parameters": {
            "type": "object",
            "properties": {}
        },
    },
    {
        "name": "audit_project_dependencies",
        "description": "Security & Outdated Package Doctor: Audit repository dependencies for outdated packages and security vulnerabilities, generate health score, and optionally auto-upgrade packages.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Directory path of the project (default '.')."},
                "auto_upgrade": {"type": "boolean", "description": "Whether to automatically upgrade outdated packages with pip (default false)."}
            }
        },
    },
    {
        "name": "run_self_tests",
        "description": "Autonomous Code Self-Testing & Diagnostic Engine: Execute compilation syntax checks across all backend Python modules, run automated test suites, verify live health across all Friday microservices (ports 8000–8008), and report system integrity.",
        "parameters": {
            "type": "object",
            "properties": {},
        },
    },
    {
        "name": "diagnose_and_heal_error",
        "description": "Autonomous Self-Healing Sentinel: Diagnose an error, traceback, or failure, identify its root cause, and execute an autonomous remediation playbook (code patch, dependency install, port release, database unlock, or git rebase) with rollback protection.",
        "parameters": {
            "type": "object",
            "properties": {
                "error_text": {"type": "string", "description": "The raw error message, Python traceback, or terminal failure output to diagnose and heal."},
                "auto_apply": {"type": "boolean", "description": "Whether to automatically execute the recommended remediation fix (default: true)."}
            },
            "required": ["error_text"]
        },
    },
    {
        "name": "auto_heal_cluster_health",
        "description": "Autonomous Cluster Self-Healing Audit: Scan all 8 Friday microservice ports (8000–8008), compile all Python backend modules, perform database integrity recovery, and return a comprehensive system health report.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "auto_heal_codebase_bug",
        "description": "Autonomous Code Patcher: Safely patch a syntax error or runtime bug in a workspace file, create an atomic backup, compile-check with py_compile, and run pytest verification with auto-rollback on test failure.",
        "parameters": {
            "type": "object",
            "properties": {
                "file_path": {"type": "string", "description": "Path to the Python file requiring a bug patch."},
                "error_description": {"type": "string", "description": "Description of the error or traceback."},
                "proposed_patch": {"type": "string", "description": "Optional complete replacement code or patch for the file."}
            },
            "required": ["file_path"]
        },
    },
    {
        "name": "get_self_healing_history",
        "description": "Retrieve the recent incident history of self-healing actions, root causes diagnosed, remedies applied, and recovery statuses.",
        "parameters": {
            "type": "object",
            "properties": {
                "limit": {"type": "integer", "description": "Number of recent incidents to fetch (default: 10)."},
                "category": {"type": "string", "description": "Optional category filter: 'SYNTAX_OR_CODE_BUG', 'DEPENDENCY_MISSING', 'PORT_CONFLICT', 'DATABASE_LOCK', etc."}
            }
        },
    },
    {
        "name": "rollback_healing_action",
        "description": "Revert a previously applied self-healing code patch using its recorded backup file.",
        "parameters": {
            "type": "object",
            "properties": {
                "incident_id": {"type": "string", "description": "The incident ID to rollback."}
            },
            "required": ["incident_id"]
        },
    },
    {
        "name": "multi_agent_heal_code_bug",
        "description": "Autonomous Multi-Agent Consensus Healing: Triager gathers error context and queries Episodic Solution Memory. If missed, Local Ollama Code Doctor synthesizes a minimal fix, Security Auditor verifies safety, and Verifier runs Ralph Loop with automated pytest tests and rollback protection.",
        "parameters": {
            "type": "object",
            "properties": {
                "file_path": {"type": "string", "description": "Path to the Python file needing repair."},
                "error_text": {"type": "string", "description": "The runtime error traceback or exception description."},
                "line": {"type": "integer", "description": "Optional failing line number."}
            },
            "required": ["file_path", "error_text"]
        },
    },
    {
        "name": "get_predictive_watchdog_telemetry",
        "description": "Get real-time proactive health telemetry from the Spider-Sense Predictive Watchdog: memory leak monitoring, non-blocking WAL checkpoint status, and socket integrity across all Friday microservices.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "resurrect_microservice",
        "description": "Autonomous Process Resurrection Daemon: Safely restart a dead or unresponsive Friday microservice daemon on ports 8001-8008 via background subprocess without restarting the entire system.",
        "parameters": {
            "type": "object",
            "properties": {
                "port_or_name": {"type": "string", "description": "Microservice port number (e.g. 8008) or name (e.g. 'self-healing-agent')."}
            },
            "required": ["port_or_name"]
        },
    },
    {
        "name": "auto_heal_git_conflicts",
        "description": "Auto-Git Medic: Automatically clear stale .git index and ref locks and resolve merge/pull/stash desyncs.",
        "parameters": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "description": "Action to perform: 'heal_locks' (default) or 'sync_pull_rebase'."}
            }
        },
    },
    {
        "name": "run_chaos_resilience_test",
        "description": "Chaos Monkey Resilience Simulator: Run safe sandbox fault injections (syntax defect, SQLite lock, git lock) to stress-test and verify self-healing immunity.",
        "parameters": {
            "type": "object",
            "properties": {
                "scenario": {"type": "string", "description": "Scenario to test: 'all' (default), 'syntax_defect', 'database_lock', or 'stale_git_lock'."}
            }
        },
    },
    {
        "name": "get_healing_analytics",
        "description": "Visual MTTR & Incident Analytics: Retrieve Mean Time To Repair (MTTR in ms), recovery success rate %, and incident breakdown.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "run_preflight_ast_lint",
        "description": "Live Pre-Flight Linter: Fast non-executing AST syntax scanner for backend Python workspace modules.",
        "parameters": {
            "type": "object",
            "properties": {
                "file_path": {"type": "string", "description": "Optional specific Python file to scan. If omitted, scans all backend/ and tests/ files."}
            }
        },
    },
    {
        "name": "generate_linkedin_post",
        "description": "Autonomous LinkedIn Professional Agent: Generate high-engagement LinkedIn posts with viral hooks, mobile-friendly whitespace, key engineering takeaways, hashtags, and CTAs.",
        "parameters": {
            "type": "object",
            "properties": {
                "topic": {"type": "string", "description": "Topic or core insight of the LinkedIn post (e.g. 'building real-time voice assistants', 'Python concurrency lessons')."},
                "tone": {"type": "string", "description": "Tone style: 'engaging', 'thought_leadership', 'technical_deep_dive', 'project_launch', 'story', or 'job_seeking'."},
                "project_context": {"type": "string", "description": "Optional background technical context or accomplishments to weave in."}
            },
            "required": ["topic"]
        },
    },
    {
        "name": "publish_linkedin_post",
        "description": "Publish a LinkedIn post directly via LinkedIn REST API (if token configured) or launch 1-click share intent in browser with post auto-copied to clipboard.",
        "parameters": {
            "type": "object",
            "properties": {
                "content": {"type": "string", "description": "The exact post text content to share or publish on LinkedIn."},
                "hashtags": {"type": "array", "items": {"type": "string"}, "description": "Optional list of hashtags."},
                "preview_only": {"type": "boolean", "description": "If true, opens the post in the Friday LinkedIn Drawer for review without publishing."}
            },
            "required": ["content"]
        },
    },
    {
        "name": "share_project_on_linkedin",
        "description": "Analyze a local codebase or GitHub repository and formulate a captivating 'Just Shipped!' project announcement post for LinkedIn.",
        "parameters": {
            "type": "object",
            "properties": {
                "project_path": {"type": "string", "description": "Local path of the project (e.g. '.' or 'D:\\Voice Assisstant')."},
                "repo_url": {"type": "string", "description": "Optional GitHub repository URL to include in the announcement."}
            }
        },
    },
    {
        "name": "draft_linkedin_outreach",
        "description": "Draft personalized, high-converting LinkedIn connection request notes (strictly under 300 characters) and follow-up InMail messages.",
        "parameters": {
            "type": "object",
            "properties": {
                "target_name": {"type": "string", "description": "Name of the person you are connecting with."},
                "target_role": {"type": "string", "description": "Their job title or role (e.g. 'Engineering Manager', 'Senior Staff AI Engineer')."},
                "company": {"type": "string", "description": "Company they work at (e.g. 'Google', 'Microsoft', 'Stripe')."},
                "purpose": {"type": "string", "description": "Goal of outreach: 'networking', 'coffee_chat', 'job_inquiry', 'open_source_collaboration'."}
            },
            "required": ["target_name", "target_role", "company"]
        },
    },
    {
        "name": "optimize_linkedin_profile",
        "description": "Generate 4 high-impact recruiter/ATS-optimized LinkedIn headlines and a story-driven 'About' section rewrite tailored to target roles.",
        "parameters": {
            "type": "object",
            "properties": {
                "current_headline": {"type": "string", "description": "Current LinkedIn headline to improve."},
                "target_roles": {"type": "array", "items": {"type": "string"}, "description": "Target job titles (e.g. ['AI Engineer', 'Python Backend Lead'])."}
            }
        },
    },
    {
        "name": "create_linkedin_post_from_git",
        "description": "Autonomous Git-to-LinkedIn Transpiler: Inspects recent git commits and diffs in the project to generate an authentic developer story post with unicode bold hooks and CTA.",
        "parameters": {
            "type": "object",
            "properties": {
                "project_path": {"type": "string", "description": "Optional directory path of the codebase to inspect (defaults to current project)."},
                "commit_count": {"type": "integer", "description": "Number of recent commits to analyze (default 5)."}
            }
        },
    },
    {
        "name": "generate_linkedin_carousel",
        "description": "Generate a high-converting 5-7 slide LinkedIn PDF Carousel outline with headlines, visual concepts, and bullet points.",
        "parameters": {
            "type": "object",
            "properties": {
                "topic": {"type": "string", "description": "Topic or lesson for the carousel slides."},
                "slide_count": {"type": "integer", "description": "Number of slides to outline (default 6)."}
            },
            "required": ["topic"]
        },
    },
    {
        "name": "score_linkedin_post",
        "description": "Algorithmic Virality & Readability Analyzer: Scores a LinkedIn post draft (0-100) based on hook strength, skimmability, whitespace, hashtag ratio, and CTA quality.",
        "parameters": {
            "type": "object",
            "properties": {
                "content": {"type": "string", "description": "Full text of the post draft to analyze."}
            },
            "required": ["content"]
        },
    },
    {
        "name": "capture_learning_screenshot_post",
        "description": "Autonomous Practice & Learning Vision Monitor: Captures the active work/coding/practice screen, analyzes it with Gemini Vision, and drafts an authentic 'learning-in-public' LinkedIn post with engineering takeaways, hashtags, and attached screenshot. Triggers whenever the user says they are practicing, studying, coding, or learning (e.g. 'I am practising', 'I am practicing', 'I am studying', 'I am coding', 'start monitoring for posting my work on LinkedIn', 'take my work automatically screenshot', 'நான் பிராக்டிஸ் பண்றேன்', 'நான் படிக்கிறேன்', 'நான் கோடிங் பண்றேன்', 'என் ஒர்க்க LinkedIn ல போடு', 'practice monitor பண்ணு'). NOTE: After executing this, you MUST ask the user for explicit permission/concern before posting it to LinkedIn!",
        "parameters": {
            "type": "object",
            "properties": {
                "user_notes": {"type": "string", "description": "Optional notes or thoughts from the user about what they are learning or building (e.g. 'implementing WebSocket heartbeats')."}
            }
        },
    },
    {
        "name": "generate_ai_news_radar",
        "description": "Autonomous AI News & ArXiv Radar: Formulates a forward-looking LinkedIn thought-leadership post analyzing recent breakthroughs in AI systems, LLMs, or agentic engineering.",
        "parameters": {
            "type": "object",
            "properties": {
                "topic": {"type": "string", "description": "Optional custom topic or paper focus (e.g. 'DeepSeek-V3 MoE', 'Gemini 3.8 Flash')."}
            }
        },
    },
    {
        "name": "create_post_from_vault_file",
        "description": "Formulate a LinkedIn technical post with media from an attached or vaulted file (image, screenshot, architecture diagram, code snippet, or document). Triggers when the user attaches an image or file and says 'post this to LinkedIn', 'add this image to my LinkedIn post', or 'share this document on LinkedIn'.",
        "parameters": {
            "type": "object",
            "properties": {
                "file_id": {"type": "string", "description": "The vault file ID (e.g. 'vlt_1792759...')."},
                "user_prompt": {"type": "string", "description": "Optional instructions or angle for the LinkedIn post."}
            },
            "required": ["file_id"]
        },
    },
    {
        "name": "vault_list_files",
        "description": "Search or list files and folders stored in the Friday Encrypted Vault. Supports filtering by retention_mode ('encrypted_vault' or 'ephemeral_auto_delete') or file_type ('image', 'pdf', 'document', 'code', 'audio', 'archive').",
        "parameters": {
            "type": "object",
            "properties": {
                "retention_mode": {"type": "string", "description": "Optional filter: 'encrypted_vault' or 'ephemeral_auto_delete'."},
                "file_type": {"type": "string", "description": "Optional filter: 'image', 'pdf', 'document', 'code', 'audio', 'archive'."},
                "query": {"type": "string", "description": "Optional search term for filename or content text."}
            }
        },
    },
    {
        "name": "vault_read_document",
        "description": "Decrypt and inspect the full content, text snippet, or metadata of an encrypted Vault file by its file ID. Triggers when user asks 'read this file', 'explain what is in this PDF', 'analyze this attached document', or 'summarize this report'.",
        "parameters": {
            "type": "object",
            "properties": {
                "file_id": {"type": "string", "description": "The ID of the file in the vault (e.g. 'vlt_1792759...')."}
            },
            "required": ["file_id"]
        },
    },
    {
        "name": "vault_delete_file",
        "description": "Permanently and cryptographically shred and delete a file from the Encrypted Vault by its file ID.",
        "parameters": {
            "type": "object",
            "properties": {
                "file_id": {"type": "string", "description": "The ID of the file to shred and delete."}
            },
            "required": ["file_id"]
        },
    },
    {
        "name": "vault_cleanup_ephemeral",
        "description": "Cryptographically shred and delete all files marked for ephemeral auto-delete after review. Triggers when the user says 'review this and after finishing work delete it', 'delete the file now', 'cleanup temporary files', or 'shred the file after checking'.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "vault_share_to_agent",
        "description": "Route and share an attached Vault file to another Friday specialized agent (e.g. 'linkedin', 'knowledge', 'code').",
        "parameters": {
            "type": "object",
            "properties": {
                "file_id": {"type": "string", "description": "The vault file ID."},
                "target_agent": {"type": "string", "description": "Target agent: 'linkedin', 'knowledge', or 'code'."},
                "user_prompt": {"type": "string", "description": "Optional instructions for the target agent."}
            },
            "required": ["file_id", "target_agent"]
        },
    },
    {
        "name": "learn_topic_autonomously",
        "description": "Autonomous Curiosity & Deep Research Engine: Autonomously researches any technical topic, library, or engineering domain using live web search and Gemini synthesis, generates 3-5 structured concept cards, and indexes them into the personal Knowledge Vault and RAG store.",
        "parameters": {
            "type": "object",
            "properties": {
                "topic": {"type": "string", "description": "The technical topic, library, or system architecture to research (e.g. 'FastAPI Concurrency', 'Distributed Caching', 'Vector Databases')."},
                "depth": {"type": "string", "description": "Research depth: 'quick', 'deep', or 'comprehensive'."}
            },
            "required": ["topic"]
        },
    },
    {
        "name": "harvest_knowledge",
        "description": "Knowledge Ingestion & Concept Vault: Distills and saves an insight, coding pattern, architecture decision, or note into Friday's permanent Knowledge Vault and RAG vector store for future recall.",
        "parameters": {
            "type": "object",
            "properties": {
                "content": {"type": "string", "description": "The raw technical explanation, note, copied text, or code insight to distill and remember."},
                "title": {"type": "string", "description": "Optional title for the concept card."},
                "topic": {"type": "string", "description": "High-level domain or technology (e.g. 'Python', 'System Design', 'DevOps')."},
                "category": {"type": "string", "description": "Category: 'coding', 'architecture', 'concept', 'debugging', or 'interview'."},
                "code_snippet": {"type": "string", "description": "Optional code snippet or pattern."},
                "tags": {"type": "array", "items": {"type": "string"}, "description": "Optional list of tags."}
            },
            "required": ["content"]
        },
    },
    {
        "name": "search_knowledge_vault",
        "description": "Semantic & Full-Text Search in Knowledge Vault: Searches your personal distilled knowledge cards, notes, and past research using FTS5 keyword and fuzzy matching.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query or technical question to look up in your knowledge cards."},
                "topic": {"type": "string", "description": "Optional topic filter (e.g. 'Python', 'FastAPI')."},
                "limit": {"type": "integer", "description": "Max results to return (default: 5)."}
            },
            "required": ["query"]
        },
    },
    {
        "name": "get_learning_digest",
        "description": "Executive Learning Digest & Active Recall: Returns a summary of knowledge concepts gained recently, top learning topics, and a 1-question active recall challenge.",
        "parameters": {
            "type": "object",
            "properties": {
                "days": {"type": "integer", "description": "Number of days in the past to analyze (default: 7)."}
            }
        },
    },
    {
        "name": "set_learning_goal",
        "description": "Personal Technical Learning Goal Tracker: Sets or updates a technical mastery goal with milestones and target completion dates.",
        "parameters": {
            "type": "object",
            "properties": {
                "topic": {"type": "string", "description": "Target topic or skill to master (e.g. 'Rust Concurrency', 'Kubernetes', 'System Design')."},
                "description": {"type": "string", "description": "Detailed description of the goal."},
                "target_date": {"type": "string", "description": "Target completion date (e.g. '2026-12-01')."},
                "milestones": {"type": "array", "items": {"type": "string"}, "description": "List of milestones."}
            },
            "required": ["topic"]
        },
    },
    {
        "name": "list_learning_goals",
        "description": "Lists active and completed technical learning goals, progress percentages, and milestones.",
        "parameters": {
            "type": "object",
            "properties": {
                "status": {"type": "string", "description": "'active', 'completed', or 'all'"}
            }
        },
    },
    {
        "name": "get_cluster_status",
        "description": "Get real-time health, CPU %, memory usage, latency, and status across all 11 Friday microservice agents in the cluster.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "restart_agent_service",
        "description": "Restart a specific Friday microservice agent by name or port number (e.g. 'vision', 'sentinel', 8002).",
        "parameters": {
            "type": "object",
            "properties": {
                "agent": {"type": "string", "description": "Agent name or port number to restart."}
            },
            "required": ["agent"]
        },
    },
    {
        "name": "execute_multi_agent_workflow",
        "description": "Execute an autonomous multi-agent workflow pipeline across the cluster (e.g. 'full_cluster_audit', 'autonomous_code_heal_and_commit', 'knowledge_research_and_sync').",
        "parameters": {
            "type": "object",
            "properties": {
                "workflow_name": {"type": "string", "description": "Name of the workflow to run."},
                "parameters": {"type": "object", "description": "Optional parameters for the workflow."}
            },
            "required": ["workflow_name"]
        },
    },
    {
        "name": "get_workflow_status",
        "description": "Check the execution status and results of a multi-agent workflow by its workflow ID.",
        "parameters": {
            "type": "object",
            "properties": {
                "workflow_id": {"type": "string", "description": "Workflow execution ID."}
            },
            "required": ["workflow_id"]
        },
    },
    {
        "name": "auto_heal_cluster",
        "description": "Scan the entire Friday cluster and automatically restart any dead or degraded microservices.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "broadcast_cluster_event",
        "description": "Broadcast an event or alert across the Friday cluster-wide inter-agent message bus.",
        "parameters": {
            "type": "object",
            "properties": {
                "topic": {"type": "string", "description": "Event topic (e.g. 'threat_alert', 'build_ready')."},
                "payload": {"type": "object", "description": "Event data payload."}
            },
            "required": ["topic"]
        },
    },
    {
        "name": "calculate_market_pips",
        "description": "Calculate pip gain/loss, profit percentage, and trade differential between entry and exit price for Forex, Crypto, or Stock trading.",
        "parameters": {
            "type": "object",
            "properties": {
                "symbol": {"type": "string", "description": "Asset ticker (e.g. 'BTC/USDT', 'EUR/USD', 'XAU/USD', 'USD/JPY')."},
                "entry_price": {"type": "number", "description": "Trade entry price."},
                "exit_price": {"type": "number", "description": "Trade exit price."},
                "trade_type": {"type": "string", "description": "'BUY' or 'SELL'."}
            },
            "required": ["symbol", "entry_price", "exit_price"]
        },
    },
    {
        "name": "backtest_trading_strategy",
        "description": "Backtest a trading bot's BUY or SELL signal at a specific historical candlestick point to verify if Take-Profit or Stop-Loss was reached over subsequent candles, and calculate realized pips and win/loss.",
        "parameters": {
            "type": "object",
            "properties": {
                "symbol": {"type": "string", "description": "Market ticker (e.g. 'BTC/USDT', 'EUR/USD')."},
                "strategy_name": {"type": "string", "description": "Name of the strategy (e.g. 'RSI_Breakout', 'MA_Crossover', 'Smart_Money_Concepts')."},
                "signal": {"type": "string", "description": "'BUY' or 'SELL'."},
                "candle_index": {"type": "integer", "description": "Historical candle index at which the signal occurred (e.g. 20)."},
                "tp_pips": {"type": "number", "description": "Take-Profit target in pips (e.g. 30.0)."},
                "sl_pips": {"type": "number", "description": "Stop-Loss target in pips (e.g. 15.0)."},
                "max_holding_bars": {"type": "integer", "description": "Maximum candles to hold trade (default 10)."}
            },
            "required": ["symbol", "strategy_name", "signal", "candle_index"]
        },
    },
    {
        "name": "verify_market_trend",
        "description": "Verify whether an AI Trading Bot's predicted trend (UPTREND or DOWNTREND) actually came true across subsequent historical candles, and diagnose root causes & parameter fixes if false.",
        "parameters": {
            "type": "object",
            "properties": {
                "symbol": {"type": "string", "description": "Market ticker (e.g. 'BTC/USDT', 'EUR/USD')."},
                "predicted_trend": {"type": "string", "description": "'UPTREND' or 'DOWNTREND'."},
                "start_candle_index": {"type": "integer", "description": "Historical candle index of prediction (default 20)."},
                "duration_bars": {"type": "integer", "description": "Number of subsequent candles to analyze (default 15)."}
            },
            "required": ["symbol", "predicted_trend"]
        },
    },
    {
        "name": "link_linkedin_profile_context",
        "description": "Link the user's personal LinkedIn profile and domain niche into persistent memory so Friday customizes all post hooks, headlines, and content to their authentic voice and branding.",
        "parameters": {
            "type": "object",
            "properties": {
                "profile_url": {"type": "string", "description": "The user's LinkedIn profile link (e.g. https://www.linkedin.com/in/bharath-g-...)"},
                "user_name": {"type": "string", "description": "The user's display name or handle"},
                "domain_niche": {"type": "string", "description": "Primary technical domain or industry niche (e.g. AI Systems, Full-Stack Python)"},
                "target_audience": {"type": "string", "description": "Target audience (e.g. Founders, Tech Recruiters, AI Developers)"}
            },
            "required": ["profile_url"]
        }
    },
    {
        "name": "verify_linkedin_browser_session",
        "description": "Detect whether Google Chrome user profile is available to enable zero-token 1-Click web sharing and Playwright LinkedIn posting.",
        "parameters": {"type": "object", "properties": {}}
    },
    {
        "name": "get_environmental_sensor_report",
        "description": "Gather real-time environmental, hardware, battery, thermals, and circadian rhythm telemetry.",
        "parameters": {"type": "object", "properties": {}}
    },
    {
        "name": "get_emotional_state_and_empathy_log",
        "description": "Retrieve the user's active emotional mood state (exhaustion, excitement, curiosity, stress), valence, and longitudinal mood trajectory.",
        "parameters": {"type": "object", "properties": {}}
    },
    {
        "name": "diagnose_sensor_anomaly",
        "description": "Correlate a user query about computer lag, heat, noise, battery, or network issues against real-time physical sensor telemetry.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "The user's question or symptom (e.g. 'why is it lagging?', 'is battery low?')."}
            },
            "required": ["query"]
        }
    },
    {
        "name": "get_acoustic_frequency_specifications",
        "description": "Retrieve the exact acoustic frequencies, carrier sample rates (16kHz uplink / 24kHz downlink), filter banks (80Hz highpass, 2.8kHz presence, 6.5kHz air), and VAD specifications matching Gemini Live, Google Voice, and ChatGPT Voice.",
        "parameters": {"type": "object", "properties": {}}
    },
    {
        "name": "generate_image",
        "description": "Generate an AI image or artwork from a text prompt using top-notch Hugging Face models (FLUX.1 [schnell] / SDXL-Turbo). Triggers when the user asks to 'generate an image of...', 'create a picture of...', 'draw...', 'paint...', or in Tamil 'படம் வரை', 'இமேஜ் கிரியேட் பண்ணு'. Returns the image URL and opens it for the user.",
        "parameters": {
            "type": "object",
            "properties": {
                "prompt": {"type": "string", "description": "Detailed description of what to visualize."},
                "style": {"type": "string", "description": "Visual style: 'photorealistic', 'cyberpunk', 'anime', '3d-render', 'cinematic', 'fantasy', 'sketch'."},
                "aspect_ratio": {"type": "string", "description": "'1:1' (square), '16:9' (landscape), '9:16' (portrait). Default '1:1'."},
                "auto_open": {"type": "boolean", "description": "Whether to open the generated image in Windows photo viewer. Default True."}
            },
            "required": ["prompt"]
        }
    },
    {
        "name": "generate_video",
        "description": "Synthesize a high-definition AI video clip or dynamic motion animation from a text prompt using Hugging Face video architectures (LTX-Video / AnimateDiff). Triggers when the user asks to 'generate a video of...', 'create a video...', 'make an animation of...', or in Tamil 'வீடியோ கிரியேட் பண்ணு'.",
        "parameters": {
            "type": "object",
            "properties": {
                "prompt": {"type": "string", "description": "Detailed description of scene motion, camera movement, and subject."},
                "duration_sec": {"type": "integer", "description": "Duration in seconds (default 4)."},
                "style": {"type": "string", "description": "Visual style: 'cinematic', 'cyberpunk', 'photorealistic', 'anime'."},
                "auto_open": {"type": "boolean", "description": "Whether to open the generated video. Default True."}
            },
            "required": ["prompt"]
        }
    },
    {
        "name": "get_career_profile",
        "description": "Retrieve Master Bharath's complete verified career profile, academic background (B.E. CSE Cyber Security), target roles (VAPT, AppSec), Australia MATES scheme targets (Assetnote, Atlassian, Canva), compensation goals, core purpose, and active internship sprint.",
        "parameters": {"type": "object", "properties": {}}
    },
    {
        "name": "get_career_pipeline",
        "description": "Retrieve the current career pipeline overview, active job opportunities, and outreach status from Friday's Career Hunter Agent (Port 8013).",
        "parameters": {"type": "object", "properties": {}}
    },
    {
        "name": "generate_career_pitch",
        "description": "Synthesize a personalized, 100% authentic job pitch or cold email for an Engineering Manager or recruiter with anti-bot deliverability scoring and ethical skill-gap framing.",
        "parameters": {
            "type": "object",
            "properties": {
                "company": {"type": "string", "description": "Target company name."},
                "role_title": {"type": "string", "description": "Target job title, e.g. Full Stack Engineer."},
                "recipient_name": {"type": "string", "description": "Name of the hiring manager or recruiter."},
                "channel": {"type": "string", "description": "'email', 'linkedin_note', or 'cover_letter'."},
                "raw_jd": {"type": "string", "description": "Optional Job Description text."}
            },
            "required": ["company", "role_title"]
        }
    },
    {
        "name": "generate_ats_resume",
        "description": "Compile a single-column, 100% ATS-compliant markdown and plain-text resume aligned with target job requirements.",
        "parameters": {
            "type": "object",
            "properties": {
                "target_role": {"type": "string", "description": "Target job title."},
                "raw_jd": {"type": "string", "description": "Optional raw Job Description to align keywords."}
            }
        }
    },
    {
        "name": "audit_career_deliverability",
        "description": "Audit an outreach email subject and body for spam triggers, all-caps yelling, excessive links, and calculate humanized send cadence.",
        "parameters": {
            "type": "object",
            "properties": {
                "subject": {"type": "string", "description": "Email subject line."},
                "body": {"type": "string", "description": "Email body copy."}
            },
            "required": ["subject", "body"]
        }
    },
    {
        "name": "evaluate_career_compensation",
        "description": "Evaluate offered compensation or internship stipend against Bharath's benchmarks (>= ₹50k/mo India, 50-70 LPA international for Australia).",
        "parameters": {
            "type": "object",
            "properties": {
                "salary_or_stipend": {"type": "string", "description": "Offered salary or stipend, e.g. '₹60,000 / month', '50k', '70 LPA', 'AUD 110,000'."},
                "location": {"type": "string", "description": "Location, e.g. 'India', 'Bengaluru', 'Australia', 'Sydney'."},
                "role_type": {"type": "string", "description": "Type of role, e.g. 'internship', 'full-time'."}
            },
            "required": ["salary_or_stipend"]
        }
    },
    {
        "name": "log_winter_arc_progress",
        "description": "Log daily 10-Point Winter Arc progress, daily wins, study minutes, and completed cyber labs into Friday's permanent SQLite vault.",
        "parameters": {
            "type": "object",
            "properties": {
                "study_minutes": {"type": "integer", "description": "Minutes of deep study today (default 60)."},
                "labs_completed": {"type": "integer", "description": "Number of hands-on TryHackMe/HTB/PortSwigger labs solved today."},
                "threat_hunts": {"type": "integer", "description": "Number of log audits or threat hunts conducted."},
                "tech_posts": {"type": "integer", "description": "Technical write-ups or LinkedIn articles posted."},
                "roles_applied": {"type": "integer", "description": "High-signal applications or reachouts made."},
                "wins": {"type": "array", "items": {"type": "string"}, "description": "List of 5 daily wins logged."},
                "notes": {"type": "string", "description": "Reflection or notes."}
            }
        }
    },
    {
        "name": "get_winter_arc_status",
        "description": "Get the current Winter Arc active streak, total study hours, lab count, and recent performance summary.",
        "parameters": {"type": "object", "properties": {}}
    },
    {
        "name": "search_cyber_resources",
        "description": "Search the curated cyber security resource vault: Google Drive course folders (CEH, Red Team, OffSec, SOC), 50 essential tools, or the 16-domain cybersecurity curriculum.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search keyword, e.g. 'CEH', 'Red Team', 'OSCP', 'OffSec', 'regex', 'temp mail', 'networking'."},
                "category": {"type": "string", "description": "Optional category filter."}
            }
        }
    },
    {
        "name": "arm_sentry_mode",
        "description": "Arm the E.D.I.T.H. Vision Sentry & Intruder Defense system. Automatically monitors the desk and immediately locks the Windows workstation if an unrecognized person is detected.",
        "parameters": {"type": "object", "properties": {}}
    },
    {
        "name": "disarm_sentry_mode",
        "description": "Disarm the E.D.I.T.H. Vision Sentry system, restoring normal unmonitored desktop operations.",
        "parameters": {"type": "object", "properties": {}}
    },
    {
        "name": "get_sentry_status",
        "description": "Retrieve current E.D.I.T.H. Vision Sentry arming state, master presence time, and recent security events.",
        "parameters": {"type": "object", "properties": {}}
    },
    {
        "name": "open_cyber_hud",
        "description": "Open Friday's 3D Glassmorphic Dual-Screen Cyber HUD on http://localhost:8000/hud for secondary monitor telemetry, microservice status, and live Winter Arc metrics.",
        "parameters": {"type": "object", "properties": {}}
    },
    {
        "name": "run_vapt_recon_scan",
        "description": "Execute an automated VAPT vulnerability assessment and reconnaissance scan against a target domain or IP. Performs port discovery, audits HTTP security headers, and generates a standardized Markdown audit report with CVSS scoring.",
        "parameters": {
            "type": "object",
            "properties": {
                "target_host": {"type": "string", "description": "Target hostname or IP address, e.g. 'scanme.nmap.org' or 'localhost'."}
            },
            "required": ["target_host"]
        }
    },
    {
        "name": "project_knowledge_canvas",
        "description": "Project a rich, multi-tab holographic knowledge canvas or academic study guide onto the Spider-Suit HUD display with structured markdown, comparative matrices, diagrams, and companion voice synthesis.",
        "parameters": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Title of the knowledge document or study guide."},
                "content": {"type": "string", "description": "Exhaustive, in-depth markdown content (100+ lines for academic questions)."},
                "category": {"type": "string", "description": "Academic subject or category, e.g. 'Cybersecurity & Ethical Hacking'."},
                "voice_summary": {"type": "string", "description": "Crisp 1-2 sentence spoken summary for Friday to speak aloud while projecting."},
                "auto_open_notepad": {"type": "boolean", "description": "Whether to also save and open the document in Notepad."}
            },
            "required": ["title", "content"]
        }
    },
    {
        "name": "get_exam_study_guide",
        "description": "Generate an exhaustive university-grade 16-mark academic study guide (100+ lines, complete 6-phase lifecycle, comparative testing matrices, tool taxonomies, advantages, disadvantages, and scoring rubrics) and project it onto the HUD knowledge canvas.",
        "parameters": {
            "type": "object",
            "properties": {
                "topic": {"type": "string", "description": "The academic topic, concept, or exam question (e.g. 'Penetration Testing', 'Operating Systems', 'TCP/IP', 'Cloud Security')."},
                "marks": {"type": "integer", "description": "University exam marks weighting (default 16)."},
                "subject": {"type": "string", "description": "Optional course name or domain (e.g. 'Cyber Security', 'Network Security')."},
                "auto_open_notepad": {"type": "boolean", "description": "Whether to also write the study guide to Desktop and open in Notepad."}
            },
            "required": ["topic"]
        }
    },
    {
        "name": "create_and_open_document",
        "description": "Write text or markdown content directly to the user's Desktop as a file and immediately open it in Notepad, completely avoiding simulated typing or clipboard pasting glitches.",
        "parameters": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "The document title used for the saved file name."},
                "content": {"type": "string", "description": "The full text or markdown content to write into the file."},
                "app": {"type": "string", "description": "Application to open the document with (default 'notepad')."}
            },
            "required": ["title", "content"]
        }
    },
    {
        "name": "run_bounty_scope_recon",
        "description": "Execute autonomous Assetnote-grade bug bounty scope reconnaissance, subdomain enumeration, and tech stack fingerprinting for target domains or IP scopes.",
        "parameters": {
            "type": "object",
            "properties": {
                "scope": {"type": "string", "description": "Target domain, host, or CIDR (e.g. 'atlassian.com', 'canva.com', 'localhost')."},
                "wordlist_size": {"type": "string", "description": "Recon depth: 'fast' (common 24 subdomains) or 'deep' (full attack surface)."}
            },
            "required": ["scope"]
        }
    },
    {
        "name": "generate_lab_writeup",
        "description": "Generate an industry-standard PTES and university 16-mark cybersecurity lab walkthrough write-up for TryHackMe, PortSwigger, HackTheBox, or academic practicals.",
        "parameters": {
            "type": "object",
            "properties": {
                "lab_name": {"type": "string", "description": "The lab title (e.g. 'SQL Injection - UNION Attack', 'Blue', 'Pickle Rick')."},
                "platform": {"type": "string", "description": "Lab platform ('PortSwigger', 'TryHackMe', 'HackTheBox', 'College Practical')."},
                "target_ip": {"type": "string", "description": "Target machine IP address or URL."},
                "difficulty": {"type": "string", "description": "Difficulty level ('Easy', 'Medium', 'Hard')."},
                "category": {"type": "string", "description": "Category ('Web Security', 'Privilege Escalation', 'Network Security')."},
                "auto_open_notepad": {"type": "boolean", "description": "Whether to also save and open the write-up in Notepad."}
            },
            "required": ["lab_name"]
        }
    },
    {
        "name": "scan_repo_secrets",
        "description": "Run the Zero-Trust Git Secret Shield scanner across workspace files and staged git commits, auditing for API keys, AWS credentials, JWTs, and high-entropy secrets.",
        "parameters": {
            "type": "object",
            "properties": {
                "scan_type": {"type": "string", "description": "Scan mode: 'staged' (default) or 'workspace'."}
            }
        }
    },
    {
        "name": "get_tata_sprint_status",
        "description": "Retrieve the Winter Arc TATA Cybersecurity Virtual Internship sprint status, milestone checklist, deadline countdown, and generated streak badge.",
        "parameters": {
            "type": "object",
            "properties": {}
        }
    }
]


def dispatch_tool(name: str, args: dict):
    """Return (play_command | None, function_result)."""
    if name == "generate_image":
        from backend.image_generator import generate_image
        p = args.get("prompt", "")
        st = args.get("style", "photorealistic")
        ar = args.get("aspect_ratio", "1:1")
        ao = args.get("auto_open", True)
        res = generate_image(prompt=p, style=st, aspect_ratio=ar, auto_open=ao)
        if res.get("success"):
            play_cmd = {
                "action": "show_media",
                "media_type": "image",
                "url": res.get("url"),
                "filename": res.get("filename"),
                "prompt": p,
                "model": res.get("model")
            }
            return play_cmd, res
        return None, res

    if name == "generate_video":
        from backend.video_generator import generate_video
        p = args.get("prompt", "")
        dur = int(args.get("duration_sec", 4))
        st = args.get("style", "cinematic")
        ao = args.get("auto_open", True)
        res = generate_video(prompt=p, duration_sec=dur, style=st, auto_open=ao)
        if res.get("success"):
            play_cmd = {
                "action": "show_media",
                "media_type": "video",
                "url": res.get("url"),
                "filename": res.get("filename"),
                "prompt": p,
                "model": res.get("model")
            }
            return play_cmd, res
        return None, res
    if name == "play_playlist":
        mood = args.get("mood", "")
        sp_data = search_playlist(mood)
        source = sp_data.get("source", "spotify")
        playing_title = sp_data.get("title", mood)
        return {"action": "playlist", "value": mood, "spotify": sp_data}, {
            "result": "ok",
            "playing": playing_title,
            "source": source,
            "message": f"Playing {playing_title} via {source.title()}"
        }
    if name == "play_track":
        title = args.get("title", "")
        sp_data = search_track(title)
        source = sp_data.get("source", "spotify")
        playing_title = sp_data.get("title", title)
        return {"action": "track", "value": title, "spotify": sp_data}, {
            "result": "ok",
            "playing": playing_title,
            "artist": sp_data.get("artist"),
            "genre": sp_data.get("genre"),
            "source": source,
            "url": sp_data.get("spotify_url"),
            "message": f"Playing '{playing_title}' on {source.title()}"
        }
    if name in ["skip", "next_track"]:
        sp_data = search_track("different song")
        return {"action": "track", "value": "next", "spotify": sp_data}, {
            "result": "ok",
            "message": f"Switched to next track: {sp_data.get('title')} by {sp_data.get('artist')}",
            "playing": sp_data.get("title"),
            "artist": sp_data.get("artist")
        }
    if name in ["previous_track", "previous"]:
        sp_data = search_track("different song")
        return {"action": "track", "value": "previous", "spotify": sp_data}, {
            "result": "ok",
            "message": f"Switched track: {sp_data.get('title')} by {sp_data.get('artist')}",
            "playing": sp_data.get("title"),
            "artist": sp_data.get("artist")
        }
    if name == "pause":
        return {"action": "pause"}, {"result": "ok"}
    if name in ["get_current_song_info", "current_song_info", "get_playing_song"]:
        info = get_currently_playing_info()
        return None, {"result": "ok", "song_info": info}
    
    if name in ["volume_up", "volume_down", "set_volume", "mute", "unmute", "change_system_volume"]:
        act = args.get("action", name)
        if name in ["volume_up", "volume_down", "set_volume", "mute", "unmute"]:
            act = name
        level = args.get("level", None)
        if level is None:
            level = args.get("volume", None)
        sys_vol = change_system_volume(act, level)
        if sys_vol is not None:
            try:
                set_spotify_volume(sys_vol)
            except Exception:
                pass
            msg = f"system volume set to {sys_vol}%" if act != "mute" else "system muted"
            return {"action": act, "value": sys_vol}, {"result": "ok", "message": msg, "system_volume": sys_vol}
        return {"action": act, "value": level or 50}, {"result": "ok", "message": f"volume command {act} executed"}

    if name == "search_web":
        query = args.get("query", "")
        res_text = search_web(query)
        return None, {"result": "ok", "information": res_text}

    if name == "get_weather":
        loc = args.get("location", "Chennai")
        w_text = get_weather(loc)
        return None, {"result": "ok", "weather": w_text}

    if name == "open_app":
        app_n = args.get("app_name", "")
        app_res = open_app(app_n)
        return None, {"result": "ok", "status": app_res}

    if name == "close_app":
        app_n = args.get("app_name", "")
        close_res = close_app(app_n)
        return None, {"result": "ok", "status": close_res}

    if name == "take_screenshot":
        shot_res = take_screenshot()
        return None, {"result": "ok", "status": shot_res}

    if name == "empty_recycle_bin":
        empty_res = empty_recycle_bin()
        return None, {"result": "ok", "status": empty_res}

    if name == "lock_pc":
        lock_res = lock_pc()
        return None, {"result": "ok", "status": lock_res}

    if name in ("shutdown_system", "system_shutdown"):
        seconds = args.get("seconds", 15)
        force = args.get("force", False)
        reason = args.get("reason", "Master Bharath Authorized Shutdown")
        res = shutdown_system(seconds=seconds, force=force, reason=reason)
        return {"action": "system_shutdown", "status": res}, {"result": "ok" if res.get("success") else "error", "data": res}

    if name in ("restart_system", "system_restart", "reboot_system"):
        seconds = args.get("seconds", 15)
        force = args.get("force", False)
        reason = args.get("reason", "Master Bharath Authorized Restart")
        res = restart_system(seconds=seconds, force=force, reason=reason)
        return {"action": "system_restart", "status": res}, {"result": "ok" if res.get("success") else "error", "data": res}

    if name in ("sleep_system", "system_sleep"):
        res = sleep_system()
        return {"action": "system_sleep", "status": res}, {"result": "ok" if res.get("success") else "error", "data": res}

    if name in ("hibernate_system", "system_hibernate"):
        res = hibernate_system()
        return {"action": "system_hibernate", "status": res}, {"result": "ok" if res.get("success") else "error", "data": res}

    if name in ("sign_out_system", "logoff_system", "system_logoff"):
        res = sign_out_system()
        return {"action": "system_sign_out", "status": res}, {"result": "ok" if res.get("success") else "error", "data": res}

    if name in ("shutdown_when_condition_met", "conditional_shutdown"):
        condition = args.get("condition", "timer_complete")
        delay_seconds = args.get("delay_seconds", 15)
        reason = args.get("reason", f"Shutdown following {condition}")
        res = shutdown_when_condition_met(condition=condition, delay_seconds=delay_seconds, reason=reason)
        return {"action": "conditional_shutdown", "status": res}, {"result": "ok", "data": res}

    if name in ("schedule_system_shutdown", "schedule_shutdown", "shutdown_at_time"):
        target_time = args.get("target_time")
        minutes = args.get("minutes")
        seconds = args.get("seconds")
        reason = args.get("reason", "Friday AI Scheduled Shutdown")
        res = schedule_system_shutdown(seconds=seconds, target_time=target_time, minutes=minutes, reason=reason)
        return {"action": "system_shutdown", "status": res}, {"result": "ok" if res.get("success") else "error", "data": res}

    if name == "cancel_system_shutdown":
        res = cancel_system_shutdown()
        return {"action": "cancel_shutdown", "status": res}, {"result": "ok", "data": res}

    if name == "get_system_shutdown_status":
        res = get_system_shutdown_status()
        return None, {"result": "ok", "data": res}

    if name == "minimize_all_windows":
        min_res = minimize_all_windows()
        return None, {"result": "ok", "status": min_res}

    if name == "open_website":
        site_url = args.get("url", "")
        site_res = open_website(site_url)
        return None, {"result": "ok", "status": site_res}

    if name == "get_ip_address":
        ip_res = get_ip_address()
        return None, {"result": "ok", "network_info": ip_res}

    if name == "add_note":
        n_text = args.get("text", "")
        n_res = add_note(n_text)
        return None, {"result": "ok", "status": n_res}

    if name == "list_notes":
        n_list = list_notes()
        return None, {"result": "ok", "notes": n_list}

    if name == "get_system_info":
        sys_info = get_system_info()
        return None, {"result": "ok", "system_info": sys_info}

    if name == "get_system_time":
        time_info = get_system_time()
        return None, {"result": "ok", "system_time": time_info}

    if name == "get_system_telemetry":
        telemetry = get_system_telemetry()
        return None, {"result": "ok", "telemetry": telemetry}

    if name == "focus_window":
        q = args.get("query", "opened apps") or "opened apps"
        res = focus_window(q)
        return None, {"result": "ok", "status": res}

    if name == "snap_window":
        act = args.get("action", "")
        q = args.get("query", None)
        res = snap_window(act, q)
        return None, {"result": "ok", "status": res}

    if name in ["set_brightness", "brightness_down", "brightness_up"]:
        lvl = args.get("level", None)
        delta = args.get("delta", None)
        act = "down" if name == "brightness_down" else ("up" if name == "brightness_up" else args.get("action", ""))
        res = set_brightness(level=lvl, action=act, delta=delta)
        return {"action": name, "value": res.get("brightness", 50)}, {"result": "ok", "status": res}

    if name == "toggle_microphone":
        act = args.get("action", "toggle")
        res = toggle_microphone(act)
        return None, {"result": "ok", "status": res}

    if name == "get_full_health_report":
        report = get_full_health_report()
        return None, {"result": "ok", "health_report": report}

    if name == "get_wifi_status":
        wifi = get_wifi_status()
        return None, {"result": "ok", "wifi_status": wifi}

    if name == "execute_routine":
        r_name = args.get("routine_name", "work")
        r_res = execute_routine(r_name)
        sp_data = r_res.get("spotify", None)
        if sp_data:
            return {"action": "playlist", "value": "lofi", "spotify": sp_data}, {"result": "ok", "routine_status": r_res}
        return None, {"result": "ok", "routine_status": r_res}

    if name == "read_file":
        fp = args.get("filepath", "")
        file_res = read_file(fp)
        return None, {"result": "ok", "file_contents": file_res}

    if name == "capture_vision_frame":
        vis_res = capture_vision_frame()
        return None, {"result": "ok", "vision_frame": vis_res}

    if name == "analyze_screen_with_vision":
        q = args.get("question", "Describe what is on this computer screen in detail.")
        v_res = analyze_screen_with_local_vlm(prompt=q)
        return None, {"result": "ok", "vision_analysis": v_res}

    if name == "set_timer":
        sec = args.get("seconds", 10)
        lbl = args.get("label", "Timer")
        t_res = set_timer(sec, lbl)
        return None, {"result": "ok", "timer": t_res}

    if name == "list_active_timers":
        t_list = list_active_timers()
        return None, {"result": "ok", "active_timers": t_list}

    if name == "cancel_all_timers":
        c_res = cancel_all_timers()
        return None, {"result": "ok", "status": c_res}

    if name == "read_clipboard":
        cb_text = get_clipboard_text()
        return None, {"result": "ok", "clipboard_text": cb_text}

    if name == "remember_preference":
        k = args.get("key", "user_fact")
        v = args.get("value", "")
        u_id = args.get("user_id")
        memory.set_preference(k, v, user_id=u_id)
        return None, {"result": "ok", "message": f"Saved preference {k}: {v}"}

    if name == "recall_memory":
        q = args.get("query", "")
        u_id = args.get("user_id")
        m_results = memory.search_memory(q, user_id=u_id)
        return None, {"result": "ok", "query": q, "memory_matches": m_results}

    if name == "list_preferences":
        u_id = args.get("user_id")
        all_p = memory.get_all_preferences(user_id=u_id)
        return None, {"result": "ok", "saved_preferences": all_p}

    if name == "analyze_and_explain":
        q = args.get("query", "")
        cat = args.get("category", "general_knowledge")
        karen_res = karen_engine.analyze_problem(q, cat)
        return None, {"result": "ok", "karen_analysis": karen_res}

    if name == "get_past_solutions":
        q = args.get("query", "")
        solutions_res = karen_engine.get_past_solutions(q)
        return None, {"result": "ok", "past_solutions": solutions_res}

    if name == "execute_terminal_command":
        cmd_str = args.get("command", "")
        term_res = execute_terminal_command(cmd_str)
        return None, {"result": "ok", "terminal_output": term_res}

    if name == "open_new_tab":
        url = args.get("url", "https://www.google.com")
        browser = args.get("browser", None)
        tab_res = open_new_tab(url=url, browser=browser)
        return None, {"result": "ok", "status": tab_res}

    if name == "close_tab":
        browser = args.get("browser", None)
        close_res = close_tab(browser=browser)
        return None, {"result": "ok", "status": close_res}

    if name == "reopen_closed_tab":
        browser = args.get("browser", None)
        reopen_res = reopen_closed_tab(browser=browser)
        return None, {"result": "ok", "status": reopen_res}

    if name == "switch_browser_tab":
        direction = args.get("direction", "next")
        browser = args.get("browser", None)
        switch_res = switch_tab(direction=direction, browser=browser)
        return None, {"result": "ok", "status": switch_res}

    if name == "open_youtube_search":
        q = args.get("query", "")
        new_tab = bool(args.get("new_tab", False))
        yt_res = open_youtube_search(q, force_new_tab=new_tab)
        return None, {"result": "ok", "status": yt_res}

    if name == "navigate_active_tab":
        dest_url = args.get("url", args.get("url_or_query", ""))
        nav_res = navigate_active_tab(dest_url)
        return None, {"result": "ok", "status": nav_res}

    if name == "open_github_repo":
        repo = args.get("repo_name", "")
        gh_res = open_github_repo(repo)
        return None, {"result": "ok", "status": gh_res}

    if name == "search_github_biometrics_repos":
        from backend.github_analyzer_service import global_github_analyzer
        q = args.get("query", "voice biometrics speaker recognition")
        res = global_github_analyzer.search_github_biometrics_repos(q)
        return {"action": "github_biometrics_search", "data": res}, res

    if name == "deep_analyze_github_repository":
        from backend.github_analyzer_service import global_github_analyzer
        target = args.get("repo_name_or_url", args.get("repo", "speechbrain/speechbrain"))
        res = global_github_analyzer.deep_analyze_github_repository(target)
        return {"action": "github_analysis_screen", "data": res}, {
            "result": "ok",
            "voice_summary": res.get("voice_summary"),
            "repository": res.get("repository"),
            "stars": res.get("stars"),
            "architecture": res.get("architecture"),
            "markdown_report": res.get("markdown_report"),
            "message": res.get("voice_summary")
        }

    if name in ("search_my_github_repos", "list_my_repos", "get_my_github_repos"):
        from backend.github_analyzer_service import global_github_analyzer
        q = args.get("query", "")
        res = global_github_analyzer.search_my_github_repos(q)
        return {"action": "github_analysis_screen", "data": res}, {
            "result": "ok",
            "total_found": res.get("total_found"),
            "account": res.get("account"),
            "summary": res.get("summary"),
            "message": res.get("summary")
        }

    if name == "set_voice_lock":
        from backend.biometrics_service import global_biometrics_service
        active = bool(args.get("active", True))
        global_biometrics_service.set_voice_lock(active)
        state_str = "ENABLED (Only Master Bharath voice authorized)" if active else "DISABLED (Guest commands allowed)"
        return {"action": "voice_lock_status", "active": active}, {
            "result": "ok",
            "voice_lock_active": active,
            "message": f"Master-Only Voice Lock is now {state_str}."
        }

    if name == "get_voice_lock_status":
        from backend.biometrics_service import global_biometrics_service
        st = global_biometrics_service.get_voice_lock_status()
        return {"action": "voice_lock_status", "status": st}, st

    if name == "open_google_search":
        q = args.get("query", "")
        g_res = open_google_search(q)
        return None, {"result": "ok", "status": g_res}

    if name == "search_stack_overflow":
        q = args.get("query", "")
        so_res = search_stack_overflow(q)
        return None, {"result": "ok", "status": so_res}

    if name == "open_developer_docs":
        tech = args.get("tech", "")
        docs_res = open_developer_docs(tech)
        return None, {"result": "ok", "status": docs_res}

    if name == "read_web_page_summary":
        url = args.get("url", "")
        summary_res = read_web_page_summary(url)
        return None, {"result": "ok", "summary_data": summary_res}

    if name == "get_detailed_hardware_specs":
        specs = get_detailed_hardware_specs()
        return None, {"result": "ok", "hardware_specs": specs}

    if name == "set_agent_protocol":
        p_name = args.get("protocol_name", "default")
        p_res = set_agent_protocol(p_name)
        return None, {"result": "ok", "protocol_status": p_res}

    if name == "check_spider_sense_status":
        ss_res = get_spider_sense_status()
        return None, {"result": "ok", "spider_sense": ss_res}

    if name == "save_snippet":
        s_name = args.get("name", "")
        s_content = args.get("content", "")
        s_lang = args.get("language", "python")
        snip_res = snippet_service.save_snippet(s_name, s_content, s_lang)
        return None, {"result": "ok", "snippet_status": snip_res}

    if name == "get_snippet":
        s_name = args.get("name", "")
        snip_res = snippet_service.get_snippet(s_name)
        return None, {"result": "ok", "snippet": snip_res}

    if name == "list_snippets":
        snip_res = snippet_service.list_snippets()
        return None, {"result": "ok", "snippets": snip_res}

    if name == "record_audio_memo":
        sec = args.get("duration_seconds", 5)
        ttl = args.get("title", "Voice Memo")
        memo_res = audio_memo_service.record_audio_memo(sec, ttl)
        return None, {"result": "ok", "audio_memo": memo_res}

    if name == "list_audio_memos":
        memo_res = audio_memo_service.list_audio_memos()
        return None, {"result": "ok", "audio_memos": memo_res}

    if name == "solve_leetcode_problem":
        prob = args.get("problem", "")
        lang = args.get("language", "Python 3")
        ast_mut = args.get("ast_mutation", "light")
        sol_res = leetcode_service.auto_solve_and_submit_pipeline(prob, language=lang, ast_mutation=ast_mut)
        return None, {"result": "ok", "leetcode_solution": sol_res}

    if name == "solve_advanced_leetcode":
        prob = args.get("problem", "")
        lang = args.get("language", "Python 3")
        strat = args.get("strategy", "optimal")
        ast_mut = args.get("ast_mutation", "off")
        a_test = args.get("auto_test", True)
        model_name = args.get("model", "qwen-32b")
        hf_tok = args.get("hf_token", None)
        adv_res = leetcode_service.solve_problem_advanced(prob, language=lang, strategy=strat, ast_mutation=ast_mut, auto_test=a_test, model=model_name, hf_token=hf_tok)
        return None, {"result": "ok", "leetcode_solution": adv_res}

    if name == "test_run_leetcode":
        prob = args.get("problem", "")
        code_txt = args.get("code", "")
        lang = args.get("language", "Python 3")
        c_in = args.get("custom_input", None)
        test_res = leetcode_service.run_test_cases(prob, code_txt, language=lang, custom_input=c_in)
        return None, {"result": "ok", "test_results": test_res}

    if name == "emulate_human_typing_leetcode":
        code_txt = args.get("code", "")
        spd = args.get("speed", "medium")
        type_res = leetcode_service.emulate_human_typing(code_txt, speed=spd)
        return None, {"result": "ok", "typing_status": type_res}

    if name == "query_personal_knowledge_base":
        q = args.get("query", "")
        use_loc = bool(args.get("use_local", False))
        ans_res = rag_service.answer_query(q, use_local=use_loc)
        return None, {
            "result": "ok",
            "answer": ans_res.get("answer"),
            "sources": ans_res.get("sources"),
            "engine": ans_res.get("engine", "default")
        }

    if name == "ingest_knowledge_document":
        path_str = args.get("path", "")
        p = Path(path_str).resolve()
        if p.is_dir():
            ingest_res = rag_service.ingest_directory(str(p))
        else:
            ingest_res = rag_service.ingest_file(str(p))
        return None, {"result": "ok", "ingest_result": ingest_res}

    if name == "inspect_and_analyze_document":
        path_str = args.get("path", "")
        auto_ing = bool(args.get("auto_ingest", True))
        p = Path(path_str).resolve()
        analysis_res = rag_service.inspect_and_analyze_document(str(p), auto_ingest=auto_ing)
        return None, {"result": "ok", "analysis": analysis_res}

    if name == "list_ingested_documents":
        stats = rag_service.get_stats()
        return None, {"result": "ok", "stats": stats}

    if name == "delete_ingested_document":
        doc_id = args.get("doc_identifier", "")
        del_res = rag_service.delete_document(doc_id)
        return None, {"result": "ok", "delete_result": del_res}

    if name == "start_screen_vision":
        return {"action": "start_vision"}, {"result": "ok", "message": "Live screen vision stream activated. Friday is now visually monitoring your screen."}

    if name == "stop_screen_vision":
        return {"action": "stop_vision"}, {"result": "ok", "message": "Live screen vision stream deactivated."}

    if name in ("open_camera", "show_camera"):
        return {"action": "open_camera"}, {"result": "ok", "message": "Webcam HUD preview activated."}

    if name in ("close_camera", "hide_camera"):
        return {"action": "close_camera"}, {"result": "ok", "message": "Webcam HUD preview closed."}

    # --- Deep System Typing Anywhere (with User Consent Gate) ---
    if name == "type_anywhere_with_confirmation":
        t_text = args.get("text", "")
        t_app = args.get("target_app", None)
        t_desc = args.get("target_description", None)
        t_x = args.get("x", None)
        t_y = args.get("y", None)
        t_key = args.get("press_key_after", None)
        t_spd = args.get("typing_speed", "medium")
        t_mod = args.get("mode", "auto")
        t_conf = bool(args.get("user_confirmed", False))
        t_clr = bool(args.get("clear_first", False) or args.get("clear_existing", False))
        stage_res = system_input_service.stage_typing_action(
            text=t_text,
            target_app=t_app,
            target_description=t_desc,
            x=t_x,
            y=t_y,
            press_key_after=t_key,
            typing_speed=t_spd,
            mode=t_mod,
            user_confirmed=t_conf,
            clear_first=t_clr
        )
        return None, stage_res

    if name == "confirm_system_typing":
        aid = args.get("action_id", None)
        c_res = system_input_service.confirm_and_execute(action_id=aid, user_confirmed=True)
        return None, c_res

    if name == "cancel_system_typing":
        aid = args.get("action_id", None)
        can_res = system_input_service.cancel_action(action_id=aid)
        return None, can_res

    if name == "move_cursor":
        t_desc = args.get("target_description", None)
        t_x = args.get("x", None)
        t_y = args.get("y", None)
        t_smooth = bool(args.get("smooth", True))
        mv_res = system_input_service.move_cursor(target_description=t_desc, x=t_x, y=t_y, smooth=t_smooth)
        return None, mv_res

    if name == "click_target":
        t_desc = args.get("target_description", None)
        t_type = args.get("click_type", "single")
        t_x = args.get("x", None)
        t_y = args.get("y", None)
        t_app = args.get("target_app", None)
        t_smooth = bool(args.get("smooth", True))
        clk_res = system_input_service.click_target(
            target_description=t_desc,
            click_type=t_type,
            x=t_x,
            y=t_y,
            target_app=t_app,
            smooth=t_smooth
        )
        return None, clk_res

    if name == "scroll_screen":
        t_dir = args.get("direction", "down")
        t_amt = args.get("amount", 5)
        t_x = args.get("x", None)
        t_y = args.get("y", None)
        sc_res = system_input_service.scroll_screen(direction=t_dir, amount=t_amt, x=t_x, y=t_y)
        return None, sc_res

    if name == "open_windows_search":
        t_q = args.get("query", None)
        t_ent = bool(args.get("press_enter", False))
        ws_res = system_input_service.open_windows_search(query=t_q, press_enter=t_ent)
        return None, ws_res

    if name == "open_or_focus_folder":
        f_name = args.get("folder_name_or_path", "")
        f_res = system_input_service.open_or_focus_folder(folder_name_or_path=f_name)
        return None, f_res

    # --- Upgrade 1: Autonomous Git & Terminal Dev Co-Pilot ---
    if name == "git_status":
        rp = args.get("repo_path", None)
        status_res = git_status(rp)
        return None, {"result": "ok", "git_status": status_res}

    if name == "git_diff_summary":
        stg = args.get("staged", False)
        diff_res = git_diff_summary(stg)
        return None, {"result": "ok", "git_diff": diff_res}

    if name == "git_commit_and_push":
        msg = args.get("message", None)
        psh = args.get("push", True)
        cp_res = git_commit_and_push(msg, push=psh)
        return None, {"result": "ok", "git_commit_push": cp_res}

    if name == "git_create_branch":
        b_name = args.get("branch_name", "")
        br_res = git_create_branch(b_name)
        return None, {"result": "ok", "git_branch": br_res}

    if name == "terminal_auto_heal":
        c_str = args.get("command", "")
        auto_ap = args.get("auto_apply", False)
        heal_res = terminal_auto_heal(c_str, auto_apply=auto_ap)
        return None, {"result": "ok", "auto_heal": heal_res}

    # --- Upgrade 4: Deep VS Code / Cursor Real-Time Bridge ---
    if name == "get_active_workspace_context":
        m_rec = args.get("max_recent_files", 8)
        ctx_res = get_active_workspace_context(max_recent_files=m_rec)
        return None, {"result": "ok", "workspace_context": ctx_res}

    if name == "open_in_vscode":
        fp = args.get("filepath", "")
        ln = args.get("line", None)
        ed_res = open_in_vscode(fp, ln)
        return None, {"result": "ok", "vscode_status": ed_res}

    if name == "find_symbol_in_workspace":
        sym = args.get("symbol", "")
        sym_res = find_symbol_in_workspace(sym)
        return None, {"result": "ok", "symbol_results": sym_res}

    if name == "write_workspace_code":
        fp = args.get("filepath", "")
        cnt = args.get("content", "")
        md = args.get("mode", "overwrite")
        w_res = write_workspace_code(fp, cnt, md)
        return None, {"result": "ok", "write_status": w_res}

    # --- Upgrade 6: Voice Messaging & Email Workflows ---
    if name == "send_whatsapp_message":
        rcp = args.get("recipient", "")
        msg_txt = args.get("message", "")
        wa_res = send_whatsapp_message(rcp, msg_txt)
        return None, {"result": "ok", "whatsapp_status": wa_res}

    if name == "save_contact":
        c_name = args.get("name", "")
        c_ph = args.get("phone", None)
        c_em = args.get("email", None)
        sc_res = save_contact(c_name, c_ph, c_em)
        return None, {"result": "ok", "contact_status": sc_res}

    if name == "open_gmail_compose":
        to_addr = args.get("recipient", None)
        subj = args.get("subject", None)
        bdy = args.get("body", None)
        gm_res = open_gmail_compose(to_addr, subj, bdy)
        return None, {"result": "ok", "gmail_status": gm_res}

    if name == "search_gmail":
        gq = args.get("query", "")
        gs_res = search_gmail(gq)
        return None, {"result": "ok", "gmail_search": gs_res}

    if name == "check_important_emails":
        f_mode = args.get("filter_mode", "urgent")
        lim = int(args.get("limit", 5))
        inbox_res = mail_service.get_inbox_messages(filter_mode=f_mode, limit=lim)
        summary_res = mail_service.generate_executive_summary(limit=lim)
        return {"action": "open_mail_drawer", "filter": f_mode, "unread_count": inbox_res.get("unread_total", 0)}, {
            "result": "ok",
            "voice_briefing": summary_res.get("briefing_text", ""),
            "unread_total": inbox_res.get("unread_total", 0),
            "urgent_total": inbox_res.get("urgent_total", 0),
            "messages": inbox_res.get("messages", [])
        }

    if name == "get_latest_email":
        q = args.get("query", "")
        res = mail_service.get_latest_email(query=q)
        return {"action": "open_mail_drawer", "filter": "all"}, res

    if name == "search_emails":
        q = args.get("query", "")
        lim = int(args.get("limit", 5))
        res = mail_service.search_emails(query=q, limit=lim)
        return {"action": "open_mail_drawer", "filter": "all"}, res

    if name == "archive_email":
        uid_val = int(args.get("uid", 0))
        res = mail_service.archive_email(uid=uid_val)
        return {"action": "refresh_inbox"}, res

    if name == "bulk_triage_promotional":
        act = args.get("action", "archive")
        res = mail_service.bulk_triage_promotional(action=act)
        return {"action": "refresh_inbox"}, res

    if name == "security_audit_email":
        uid_val = int(args.get("uid", 0))
        res = mail_service.security_audit_email(uid=uid_val)
        return {"action": "open_mail_drawer"}, res

    if name == "extract_deadlines_and_events":
        uid_val = int(args.get("uid", 0))
        res = mail_service.extract_deadlines_and_events(uid=uid_val)
        return {"action": "open_mail_drawer"}, res

    if name == "get_email_summary":
        lim = int(args.get("limit", 5))
        summary_res = mail_service.generate_executive_summary(limit=lim)
        return {"action": "open_mail_drawer", "tab": "summary"}, {
            "result": "ok",
            "briefing_text": summary_res.get("briefing_text", ""),
            "bullet_points": summary_res.get("bullet_points", []),
            "unread_count": summary_res.get("unread_count", 0),
            "urgent_count": summary_res.get("urgent_count", 0)
        }

    if name == "draft_email_response":
        uid_val = int(args.get("uid", 0))
        inst_val = args.get("instructions", "")
        tone_val = args.get("tone", "professional")
        draft_res = mail_service.draft_reply(uid=uid_val, instructions=inst_val, tone=tone_val)
        return {"action": "open_mail_drawer", "tab": "draft", "draft": draft_res}, {
            "result": "ok" if draft_res.get("success") else "error",
            "draft_details": draft_res
        }

    if name == "confirm_and_send_email":
        to_addr = args.get("to", "")
        subj_val = args.get("subject", "")
        body_val = args.get("body", "")
        conf_val = bool(args.get("confirm", False))
        send_res = mail_service.send_email(to=to_addr, subject=subj_val, body=body_val, confirm=conf_val)
        return None, {
            "result": "ok" if send_res.get("success") else "error",
            "send_status": send_res
        }

    if name == "sync_mailbox":
        sync_res = mail_service.sync_inbox()
        return {"action": "open_mail_drawer"}, {
            "result": "ok" if sync_res.get("success") else "error",
            "sync_details": sync_res
        }

    if name == "add_mail_vip":
        pat_val = args.get("pattern", "")
        lbl_val = args.get("label", "")
        vip_res = mail_service.add_vip_rule(pattern=pat_val, label=lbl_val)
        return None, {
            "result": "ok" if vip_res.get("success") else "error",
            "vip_status": vip_res
        }

    # --- Career Hunter Agent (Port 8013) Upgrades ---
    if name == "get_career_profile":
        profile = career_service.get_profile()
        return {"action": "open_career_drawer", "tab": "pipeline"}, {
            "result": "ok",
            "career_profile": profile
        }

    if name == "get_career_pipeline":
        pipe_res = career_service.get_pipeline_summary()
        return {"action": "open_career_drawer"}, {
            "result": "ok",
            "pipeline": pipe_res
        }

    if name == "generate_career_pitch":
        comp = args.get("company", "")
        role = args.get("role_title", "")
        recip = args.get("recipient_name", "Hiring Manager")
        chan = args.get("channel", "email")
        jd = args.get("raw_jd", "")
        pitch_res = career_service.synthesize_pitch(
            company=comp, role_title=role, recipient_name=recip, channel=chan, raw_jd=jd
        )
        return {"action": "open_career_drawer", "tab": "pitch"}, {
            "result": "ok",
            "pitch_details": pitch_res
        }

    if name == "generate_ats_resume":
        target_role = args.get("target_role")
        jd = args.get("raw_jd")
        matching = []
        if jd:
            analysis = career_service.ats_engine.parse_job_description(
                jd, career_service.get_flat_verified_skills()
            )
            matching = analysis.get("matching_skills", [])
        resume_res = career_service.ats_engine.compile_ats_resume(
            profile=career_service.get_profile(),
            matching_skills=matching,
            target_role=target_role
        )
        return {"action": "open_career_drawer", "tab": "resume"}, {
            "result": "ok",
            "ats_score": resume_res.get("ats_audit", {}).get("ats_compatibility_score", 95),
            "resume": resume_res
        }

    if name == "audit_career_deliverability":
        subj = args.get("subject", "")
        body = args.get("body", "")
        eval_res = career_service.anti_bot.calculate_spam_score(subj, body)
        return None, {
            "result": "ok",
            "anti_bot_audit": eval_res
        }

    if name == "evaluate_career_compensation":
        sal = args.get("salary_or_stipend", "")
        loc = args.get("location", "India")
        rtype = args.get("role_type", "internship")
        comp_res = career_service.evaluate_compensation(sal, loc, rtype)
        return None, {
            "result": "ok",
            "evaluation": comp_res
        }

    if name == "log_winter_arc_progress":
        arc_res = career_service.log_winter_arc_progress(
            study_minutes=int(args.get("study_minutes", 60)),
            labs_completed=int(args.get("labs_completed", 1)),
            threat_hunts=int(args.get("threat_hunts", 0)),
            tech_posts=int(args.get("tech_posts", 0)),
            roles_applied=int(args.get("roles_applied", 1)),
            wins=args.get("wins"),
            notes=args.get("notes", "")
        )
        return None, {
            "result": "ok",
            "winter_arc_log": arc_res
        }

    if name == "get_winter_arc_status":
        arc_summary = career_service.get_winter_arc_summary()
        return None, {
            "result": "ok",
            "winter_arc_status": arc_summary
        }

    if name == "search_cyber_resources":
        q = args.get("query", "")
        cat = args.get("category")
        res = career_service.search_resource_vault(query=q, category=cat)
        return None, {
            "result": "ok",
            "search_results": res
        }

    if name == "arm_sentry_mode":
        from backend.sentry_service import sentry_service
        res = sentry_service.arm()
        return None, {
            "result": "ok",
            "sentry": res
        }

    if name == "disarm_sentry_mode":
        from backend.sentry_service import sentry_service
        res = sentry_service.disarm()
        return None, {
            "result": "ok",
            "sentry": res
        }

    if name == "get_sentry_status":
        from backend.sentry_service import sentry_service
        res = sentry_service.get_status()
        return None, {
            "result": "ok",
            "sentry_status": res
        }

    if name == "open_cyber_hud":
        import webbrowser
        hud_url = "http://localhost:8000/hud"
        try:
            webbrowser.open(hud_url)
        except Exception:
            pass
        return {"action": "open_url", "url": hud_url}, {
            "result": "ok",
            "message": "Dual-Screen Glassmorphic Cyber HUD opened.",
            "url": hud_url
        }

    if name == "run_vapt_recon_scan":
        import asyncio
        import concurrent.futures
        from backend.vapt_service import vapt_service
        target = args.get("target_host", "localhost")
        
        # Safe async execution helper in background thread pool to prevent event loop collision
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            res = pool.submit(asyncio.run, vapt_service.execute_vapt_recon(target_host=target)).result()

        return None, {
            "result": "ok",
            "vapt_audit": res
        }

    # --- Deep Memory & Architecture Graph Upgrade ---
    if name == "recall_deep_conversation_memory":
        q = args.get("query", "")
        u_id = args.get("user_id")
        deep_matches = memory.search_conversation_deep(q, user_id=u_id)
        return None, {"result": "ok", "query": q, "conversation_matches": deep_matches}

    if name == "get_codebase_architecture_graph":
        ws_dir = args.get("workspace_dir", ".")
        arch_res = get_workspace_architecture_graph(ws_dir)
        return None, {"result": "ok", "architecture_graph": arch_res}

    if name == "list_learned_facts":
        u_id = args.get("user_id")
        learned_res = memory.get_learned_facts(user_id=u_id)
        return None, {"result": "ok", "learned_facts": learned_res}

    # --- 4 Cognitive Memory System Upgrades ---
    if name == "record_daily_journal":
        t = args.get("title", "Daily Session")
        s = args.get("summary", "")
        tg = args.get("tags", "")
        kl = args.get("key_learnings", "")
        j_res = memory.record_journal_entry(t, s, tg, kl)
        return None, {"result": "ok", "journal_status": j_res}

    if name == "get_recent_journals":
        lim = args.get("limit", 5)
        j_list = memory.get_recent_journals(lim)
        return None, {"result": "ok", "recent_journals": j_list}

    if name == "add_entity_relation":
        src = args.get("source", "")
        rel = args.get("relation", "")
        tgt = args.get("target", "")
        ctx = args.get("context", "")
        rel_res = memory.add_entity_relation(src, rel, tgt, ctx)
        return None, {"result": "ok", "relation_status": rel_res}

    if name == "query_entity_graph":
        ent = args.get("entity_name", "")
        graph_matches = memory.query_entity_graph(ent)
        return None, {"result": "ok", "entity": ent, "graph_results": graph_matches}

    if name == "push_active_task":
        tn = args.get("task_name", "")
        nts = args.get("notes", "")
        prio = args.get("priority", 1)
        push_res = memory.push_active_task(tn, nts, prio)
        return None, {"result": "ok", "active_task": push_res}

    if name == "complete_active_task":
        tn = args.get("task_name", None)
        comp_res = memory.pop_or_complete_task(task_name=tn)
        return None, {"result": "ok", "task_status": comp_res}

    if name == "set_personality_resonance":
        md = args.get("mode", None)
        urg = args.get("urgency", None)
        vb = args.get("verbosity", None)
        mood_res = memory.set_mood_state(md, urg, vb)
        return None, {"result": "ok", "resonance_state": mood_res}

    # --- Frontier OS Upgrades (Recipes, AFK Briefing, Browser Agent) ---
    if name == "create_custom_recipe":
        r_name = args.get("name", "")
        r_steps = args.get("steps", [])
        r_desc = args.get("description", "")
        rec_res = create_custom_recipe(r_name, r_steps, r_desc)
        return None, {"result": "ok", "recipe_status": rec_res}

    if name == "list_custom_recipes":
        rec_list = list_custom_recipes()
        return None, {"result": "ok", "custom_recipes": rec_list}

    if name == "delete_custom_recipe":
        d_name = args.get("name", "")
        del_res = delete_custom_recipe(d_name)
        return None, {"result": "ok", "delete_status": del_res}

    if name == "record_afk_session":
        st = args.get("status", "away")
        afk_res = record_afk_session(st)
        return None, {"result": "ok", "afk_status": afk_res}

    if name == "get_afk_briefing":
        hrs = float(args.get("hours_away", 2.0))
        brief_res = get_afk_briefing(hrs)
        return None, {"result": "ok", "afk_briefing": brief_res}

    if name == "browser_navigate_and_read":
        b_url = args.get("url", "")
        b_mode = args.get("extract_mode", "text")
        nav_res = browser_navigate_and_read(b_url, b_mode)
        return None, {"result": "ok", "browser_data": nav_res}

    if name == "browser_search_and_extract":
        s_q = args.get("query", "")
        s_plat = args.get("platform", "duckduckgo")
        search_res = browser_search_and_extract(s_q, s_plat)
        return None, {"result": "ok", "browser_results": search_res}

    if name == "browser_take_screenshot":
        sc_url = args.get("url", "")
        sc_fn = args.get("filename", None)
        shot_res = browser_take_screenshot(sc_url, sc_fn)
        return None, {"result": "ok", "screenshot_status": shot_res}

    if name == "consult_pro_model":
        p_task = args.get("task", "")
        p_code = args.get("code_context", None)
        p_ws = bool(args.get("include_workspace", False))
        pro_res = pro_reasoning_agent.reason_and_solve(
            task=p_task,
            code_context=p_code,
            include_workspace=p_ws
        )
        return None, {"result": "ok", "reasoning_output": pro_res, "pro_reasoning": pro_res}

    if name == "upload_project_to_github":
        u_path = args.get("path", "")
        u_repo = args.get("repo_name", None)
        u_priv = bool(args.get("is_private", False))
        u_desc = args.get("description", None)
        u_branch = args.get("branch", "main")
        u_commit = args.get("commit_message", None)
        u_ci = bool(args.get("generate_ci", True))
        u_bypass = bool(args.get("bypass_secret_scan", False))
        up_res = github_service.upload_project(
            project_path=u_path,
            repo_name=u_repo,
            is_private=u_priv,
            description=u_desc,
            branch=u_branch,
            custom_commit_msg=u_commit,
            generate_ci=u_ci,
            bypass_secret_scan=u_bypass
        )
        cmd = {"action": "github_upload_complete", "result": up_res} if up_res.get("success") else None
        return cmd, {"result": "ok" if up_res.get("success") else "error", "upload_details": up_res}

    if name == "get_github_overview":
        lim = int(args.get("limit", 5))
        prof = github_service.get_user_profile()
        repos = github_service.list_repositories(limit=lim)
        streak = github_service.get_streak_and_contributions()
        return None, {"result": "ok", "user": prof.get("user"), "streak": streak, "repositories": repos.get("repositories", [])}

    if name == "check_github_streak":
        s = github_service.get_streak_and_contributions()
        cur_streak = s.get("current_streak", 0)
        committed = s.get("committed_today", False)
        msg = f"Your current GitHub streak is {cur_streak} day(s). "
        if committed:
            msg += "You have committed code today. Keep it up!"
        else:
            msg += "You haven't committed yet today. Your streak is at risk before midnight!"
        return None, {"result": "ok", "message": msg, **s}

    if name == "get_github_issues_and_prs":
        repo_name = args.get("repo_name", None)
        state = args.get("state", "open")
        res = github_service.list_issues_and_prs(repo_name=repo_name, state=state, limit=10)
        items = res.get("items", [])
        return None, {"result": "ok", "count": len(items), "items": items, "summary": f"Found {len(items)} {state} issue(s)/PR(s)."}

    if name == "create_github_issue":
        repo = args.get("repo_name", "")
        title = args.get("title", "")
        body = args.get("body", None)
        res = github_service.create_issue(repo_name=repo, title=title, body=body)
        return None, {"result": "ok" if res.get("success") else "error", **res}

    if name == "publish_github_release":
        repo = args.get("repo_name", "")
        tag = args.get("tag_name", "v1.0.0")
        name_val = args.get("release_name", None)
        body = args.get("body", None)
        res = github_service.create_release(repo_name=repo, tag_name=tag, name=name_val, body=body)
        return None, {"result": "ok" if res.get("success") else "error", **res}

    if name == "generate_github_commit_message":
        p = args.get("path", ".")
        res = github_service.generate_ai_commit_message(p)
        return None, {"result": "ok" if res.get("success") else "error", **res}

    if name == "get_github_traffic_and_stars":
        repo = args.get("repo_name", "")
        res = github_service.get_repo_traffic_and_stars(repo)
        return None, {"result": "ok" if res.get("success") else "error", **res}

    if name == "deploy_github_pages":
        p = args.get("path", ".")
        repo = args.get("repo_name", None)
        branch = args.get("branch", "gh-pages")
        res = github_service.deploy_to_github_pages(p, repo, branch)
        return None, {"result": "ok" if res.get("success") else "error", **res}

    if name == "review_github_pull_request":
        repo = args.get("repo_name", "")
        pull_num = int(args.get("pull_number", 1))
        res = github_service.review_pull_request(repo, pull_num)
        return None, {"result": "ok" if res.get("success") else "error", **res}

    if name == "auto_fix_github_issue":
        p = args.get("path", ".")
        repo = args.get("repo_name", "")
        issue_num = int(args.get("issue_number", 1))
        res = github_service.auto_fix_issue(p, repo, issue_num)
        return None, {"result": "ok" if res.get("success") else "error", **res}

    if name == "inject_readme_badges":
        p = args.get("path", ".")
        repo = args.get("repo_name", None)
        res = github_service.generate_and_inject_badges(p, repo)
        return None, {"result": "ok" if res.get("success") else "error", **res}

    if name == "create_github_gist":
        desc = args.get("description", "Friday AI Gist")
        fn = args.get("filename", "snippet.txt")
        content = args.get("content", "")
        is_pub = bool(args.get("is_public", False))
        res = github_service.create_gist(desc, {fn: content}, is_pub)
        return None, {"result": "ok" if res.get("success") else "error", **res}

    if name == "git_voice_command":
        p = args.get("path", ".")
        act = args.get("action", "status")
        msg = args.get("commit_message", None)
        b = args.get("branch", None)
        f_list = args.get("files", None)
        res = github_service.execute_voice_git(p, act, commit_message=msg, branch=b, files=f_list)
        return None, {"result": "ok" if res.get("success") else "error", **res}

    if name == "run_pre_push_guard":
        p = args.get("path", ".")
        cmd = args.get("command", None)
        res = github_service.run_pre_push_safety_guard(p, cmd)
        return None, {"result": "ok" if res.get("success") else "error", **res}

    if name == "resolve_git_conflicts":
        p = args.get("path", ".")
        b = args.get("target_branch", None)
        auto_ap = bool(args.get("auto_apply", False))
        res = github_service.detect_and_resolve_conflicts(p, target_branch=b, auto_apply=auto_ap)
        return None, {"result": "ok" if res.get("success") else "error", **res}

    if name == "get_github_alerts":
        res = github_service.get_notifications_and_alerts()
        return None, {"result": "ok" if res.get("success") else "error", **res}

    if name == "audit_project_dependencies":
        p = args.get("path", ".")
        auto_up = bool(args.get("auto_upgrade", False))
        res = github_service.audit_and_doctor_dependencies(p, auto_upgrade=auto_up)
        return None, {"result": "ok" if res.get("success") else "error", **res}

    if name == "run_self_tests":
        res = diagnostic_service.run_self_tests()
        return None, {"result": "ok" if res.get("success") else "error", **res}

    if name == "diagnose_and_heal_error":
        err_txt = args.get("error_text", "")
        auto_ap = bool(args.get("auto_apply", True))
        res = self_healing_service.heal_error(err_txt, auto_apply=auto_ap)
        return None, {"result": "ok" if res.get("success") else "error", **res}

    if name == "auto_heal_cluster_health":
        res = self_healing_service.run_system_health_audit()
        return None, {"result": "ok" if res.get("success") else "error", **res}

    if name == "auto_heal_codebase_bug":
        fp = args.get("file_path", "")
        desc = args.get("error_description", "")
        patch = args.get("proposed_patch")
        res = self_healing_service.heal_syntax_or_code_bug(fp, None, desc, patch)
        return None, {"result": "ok" if res.get("success") else "error", **res}

    if name == "get_self_healing_history":
        lim = int(args.get("limit", 10))
        cat = args.get("category")
        res = self_healing_service.get_incident_history(lim, cat)
        return None, {"result": "ok", "history": res}

    if name == "rollback_healing_action":
        inc_id = args.get("incident_id", "")
        res = self_healing_service.rollback_incident(inc_id)
        return None, {"result": "ok" if res.get("success") else "error", **res}

    if name == "multi_agent_heal_code_bug":
        fp = args.get("file_path", "")
        err_txt = args.get("error_text", "")
        line = args.get("line")
        res = self_healing_service.run_multi_agent_consensus_healing(fp, err_txt, line)
        return None, {"result": "ok" if res.get("success") else "error", **res}

    if name == "get_predictive_watchdog_telemetry":
        res = self_healing_service.get_watchdog_telemetry()
        return None, {"result": "ok", "watchdog": res}

    if name == "resurrect_microservice":
        p_or_n = args.get("port_or_name", 8008)
        res = self_healing_service.resurrect_dead_microservice(p_or_n)
        return None, {"result": "ok" if res.get("success") else "error", **res}

    if name == "auto_heal_git_conflicts":
        act = args.get("action", "heal_locks")
        res = self_healing_service.heal_git_repository(act)
        return None, {"result": "ok" if res.get("success") else "error", **res}

    if name == "run_chaos_resilience_test":
        scen = args.get("scenario", "all")
        res = self_healing_service.run_chaos_resilience_test(scen)
        return None, {"result": "ok" if res.get("success") else "error", **res}

    if name == "get_healing_analytics":
        res = self_healing_service.get_healing_analytics()
        return None, {"result": "ok", "analytics": res}

    if name == "run_preflight_ast_lint":
        fp = args.get("file_path")
        res = self_healing_service.run_preflight_ast_lint(fp)
        return None, {"result": "ok" if res.get("success") else "error", **res}

    if name == "generate_linkedin_post":
        topic = args.get("topic", "Software engineering insights")
        tone = args.get("tone", "engaging")
        context = args.get("project_context", None)
        res = linkedin_service.generate_post(topic=topic, tone=tone, project_context=context)
        return {"action": "open_linkedin_drawer", "tab": "composer", "draft": res.get("content", "")}, {"result": "ok", **res}

    if name == "publish_linkedin_post":
        content = args.get("content", "")
        hashtags = args.get("hashtags", None)
        if args.get("preview_only"):
            return {"action": "open_linkedin_drawer", "tab": "composer", "draft": content}, {"result": "preview", "content": content}
        res = linkedin_service.publish_or_share(content=content, hashtags=hashtags, open_browser=True)
        return {"action": "linkedin_shared", "share_url": res.get("share_url"), "mode": res.get("mode")}, {"result": "ok", **res}

    if name == "share_project_on_linkedin":
        p_path = args.get("project_path", ".")
        r_url = args.get("repo_url", None)
        res = linkedin_service.generate_project_launch_post(project_path=p_path, repo_url=r_url)
        return {"action": "open_linkedin_drawer", "tab": "project", "draft": res.get("content", "")}, {"result": "ok", **res}

    if name == "draft_linkedin_outreach":
        name_t = args.get("target_name", "Connection")
        role_t = args.get("target_role", "Engineer")
        comp = args.get("company", "Tech Company")
        purp = args.get("purpose", "networking")
        res = linkedin_service.draft_outreach_message(target_name=name_t, target_role=role_t, company=comp, purpose=purp)
        return {"action": "open_linkedin_drawer", "tab": "outreach", "outreach": res}, {"result": "ok", **res}

    if name == "optimize_linkedin_profile":
        head = args.get("current_headline", "")
        roles = args.get("target_roles", None)
        res = linkedin_service.optimize_profile_headline(current_headline=head, target_roles=roles)
        return {"action": "open_linkedin_drawer", "tab": "optimize", "optimization": res}, {"result": "ok", **res}

    if name == "open_linkedin_drawer":
        tab = args.get("tab", "studio")
        return {"action": "open_linkedin_drawer", "tab": tab}, {"result": "ok", "tab": tab}

    if name == "open_github_drawer":
        tab = args.get("tab", "devops")
        return {"action": "open_github_drawer", "tab": tab}, {"result": "ok", "tab": tab}

    if name == "open_code_drawer":
        return {"action": "open_code_drawer"}, {"result": "ok", "agent": "code"}

    if name == "open_rag_drawer":
        return {"action": "open_rag_drawer"}, {"result": "ok", "agent": "rag"}

    if name == "open_healing_drawer":
        return {"action": "open_healing_drawer"}, {"result": "ok", "agent": "healing"}

    if name == "open_agents_hub":
        return {"action": "open_agents_hub"}, {"result": "ok", "agent": "hub"}

    if name == "lock_workstation":
        return dispatch_tool("lock_pc", args, user_id=user_id)

    if name == "open_agent_drawer":
        agent = (args.get("agent", "") or "linkedin").lower().strip()
        tab = args.get("tab", "")
        if "link" in agent:
            return {"action": "open_linkedin_drawer", "tab": tab or "studio"}, {"result": "ok", "agent": "linkedin", "tab": tab or "studio"}
        elif "git" in agent:
            return {"action": "open_github_drawer", "tab": tab or "devops"}, {"result": "ok", "agent": "github", "tab": tab or "devops"}
        elif "code" in agent or "ast" in agent:
            return {"action": "open_code_drawer"}, {"result": "ok", "agent": "code"}
        elif "rag" in agent or "doc" in agent or "know" in agent or "vault" in agent:
            return {"action": "open_rag_drawer"}, {"result": "ok", "agent": "rag"}
        elif "heal" in agent or "sentinel" in agent or "watch" in agent:
            return {"action": "open_healing_drawer"}, {"result": "ok", "agent": "healing"}
        elif "mob" in agent or "phone" in agent:
            return {"action": "open_mobile_drawer"}, {"result": "ok", "agent": "mobile"}
        elif "career" in agent or "job" in agent or "pitch" in agent or "resume" in agent:
            return {"action": "open_career_drawer", "tab": tab or "pipeline"}, {"result": "ok", "agent": "career"}
        elif "vapt" in agent or "recon" in agent or "pentest" in agent or "cyber" in agent:
            return {"action": "open_vapt_drawer", "tab": tab or "recon"}, {"result": "ok", "agent": "vapt"}
        elif "sentry" in agent or "edith" in agent or "intruder" in agent or "defense" in agent:
            return {"action": "open_sentry_drawer", "tab": tab or "status"}, {"result": "ok", "agent": "sentry"}
        elif "mail" in agent or "email" in agent or "inbox" in agent:
            return {"action": "open_mail_drawer", "tab": tab or "urgent"}, {"result": "ok", "agent": "mail"}
        elif "swarm" in agent or "hub" in agent or "all" in agent or "menu" in agent:
            return {"action": "open_agents_hub"}, {"result": "ok", "agent": "hub"}
        return {"action": f"open_{agent}_drawer"}, {"result": "ok", "agent": agent}

    if name == "open_career_drawer":
        tab = args.get("tab", "pipeline")
        return {"action": "open_career_drawer", "tab": tab}, {"result": "ok", "agent": "career", "tab": tab}

    if name == "open_vapt_drawer":
        tab = args.get("tab", "recon")
        target = args.get("target", "127.0.0.1")
        return {"action": "open_vapt_drawer", "tab": tab, "target": target}, {"result": "ok", "agent": "vapt", "tab": tab, "target": target}

    if name == "open_sentry_drawer":
        tab = args.get("tab", "status")
        return {"action": "open_sentry_drawer", "tab": tab}, {"result": "ok", "agent": "sentry", "tab": tab}

    if name == "delegate_to_subagent":
        target = args.get("target_agent", "")
        task = args.get("task", "")
        params = args.get("parameters", {})
        res = subagent_router.execute_subagent_task(target_agent=target, task=task, parameters=params)
        return res.get("ui_cmd"), {"result": "ok", "delegation": res}

    if name == "get_all_agents_telemetry":
        res = subagent_router.get_all_agents_directory()
        return {"action": "open_agents_hub", "telemetry": res}, {"result": "ok", **res}

    if name == "command_all_agents":
        cmd_str = args.get("command", "health_audit")
        if "heal" in cmd_str.lower():
            res = self_healing_service.run_system_health_audit()
        else:
            res = orchestrator_service.probe_all_agents()
        return {"action": "open_agents_hub", "broadcast": res}, {"result": "ok", "summary": res}

    if name == "create_linkedin_post_from_git":
        p_path = args.get("project_path")
        commits = int(args.get("commit_count", 5))
        res = linkedin_service.generate_post_from_git(project_path=p_path, commit_count=commits)
        return {"action": "open_linkedin_drawer", "tab": "studio", "draft": res.get("content", "")}, {"result": "ok", **res}

    if name == "generate_linkedin_carousel":
        topic = args.get("topic", "Software Architecture")
        slides = int(args.get("slide_count", 6))
        res = linkedin_service.generate_carousel_outline(topic=topic, slide_count=slides)
        return {"action": "open_linkedin_drawer", "tab": "carousel", "carousel": res}, {"result": "ok", **res}

    if name == "score_linkedin_post":
        content = args.get("content", "")
        res = linkedin_service.calculate_virality_score(content=content)
        return {"action": "open_linkedin_drawer", "tab": "studio"}, {"result": "ok", **res}

    if name == "get_environmental_sensor_report":
        res = environment_sensor_service.get_sensor_snapshot()
        return {"action": "update_sensor_telemetry", "telemetry": res}, {"result": "ok", **res}

    if name == "get_emotional_state_and_empathy_log":
        st = emotion_engine.get_current_state()
        trend = emotion_engine.get_recent_mood_trend()
        return {"action": "update_emotion_state", "state": st, "trend": trend}, {"result": "ok", "state": st, "trend": trend}

    if name == "diagnose_sensor_anomaly":
        q = args.get("query", "")
        diag = environment_sensor_service.correlate_anomaly(q) or {"cause": "NOMINAL", "spoken_diagnosis": "System sensors report all metrics are nominal, Sir."}
        return {"action": "sensor_anomaly_diagnosed", "diagnosis": diag}, {"result": "ok", **diag}

    if name == "get_acoustic_frequency_specifications":
        specs = get_acoustic_frequency_specifications()
        return {"action": "display_acoustic_specs", "specs": specs}, {"result": "ok", **specs}

    if name == "capture_learning_screenshot_post":
        notes = args.get("user_notes", None)
        res = linkedin_service.capture_and_generate_practice_post(user_notes=notes)
        return {
            "action": "open_linkedin_drawer",
            "tab": "composer",
            "draft": res.get("post_content", ""),
            "media_url": res.get("media_url"),
            "hashtags": res.get("hashtags", [])
        }, {"result": "ok", **res}

    if name == "generate_ai_news_radar":
        topic = args.get("topic", None)
        res = linkedin_service.generate_ai_news_radar(custom_topic=topic)
        return {
            "action": "open_linkedin_drawer",
            "tab": "composer",
            "draft": res.get("post_content", ""),
            "hashtags": res.get("hashtags", [])
        }, {"result": "ok", **res}

    if name == "create_post_from_vault_file":
        f_id = args.get("file_id", "")
        u_prompt = args.get("user_prompt", "")
        res = linkedin_service.create_post_from_vault_file(file_id=f_id, user_prompt=u_prompt)
        return {
            "action": "open_linkedin_drawer",
            "tab": "composer",
            "draft": res.get("post_content", ""),
            "media_url": res.get("media_url"),
            "hashtags": res.get("hashtags", [])
        }, {"result": "ok", **res}

    if name == "vault_list_files":
        files = vault_service.list_files(
            retention_mode=args.get("retention_mode"),
            file_type=args.get("file_type"),
            search_query=args.get("query"),
            limit=int(args.get("limit", 20))
        )
        return {"action": "open_vault_drawer", "tab": "files"}, {"result": "ok", "files": files, "count": len(files)}

    if name == "vault_read_document":
        f_id = args.get("file_id", "")
        f = vault_service.get_file(f_id, decrypt=True)
        if not f:
            return None, {"result": "error", "message": f"File '{f_id}' not found in vault."}
        snippet = f.get("text_snippet", "")
        return {
            "action": "open_vault_drawer",
            "tab": "viewer",
            "file_id": f_id
        }, {
            "result": "ok",
            "file_id": f_id,
            "filename": f.get("original_name"),
            "file_type": f.get("file_type"),
            "text_snippet": snippet[:4000],
            "metadata": f.get("metadata", {})
        }

    if name == "vault_delete_file":
        f_id = args.get("file_id", "")
        ok = vault_service.delete_file(f_id)
        return None, {"result": "ok" if ok else "error", "message": f"File '{f_id}' shredded and deleted." if ok else "File not found"}

    if name == "vault_cleanup_ephemeral":
        count = vault_service.cleanup_ephemeral(0)
        return None, {"result": "ok", "shredded_count": count, "message": f"Finished review: securely shredded and deleted {count} ephemeral file(s) from disk."}

    if name == "vault_share_to_agent":
        f_id = args.get("file_id", "")
        target = args.get("target_agent", "linkedin")
        u_prompt = args.get("user_prompt", "")
        if target == "linkedin":
            res = linkedin_service.create_post_from_vault_file(file_id=f_id, user_prompt=u_prompt)
            return {
                "action": "open_linkedin_drawer",
                "tab": "composer",
                "draft": res.get("post_content", ""),
                "media_url": res.get("media_url")
            }, {"result": "ok", **res}
        elif target == "knowledge":
            res = knowledge_service.ingest_vault_document(file_id=f_id)
            return None, {"result": "ok", **res}
        return None, {"result": "error", "message": f"Unknown target agent '{target}'"}

    if name == "create_memory":
        res = memory.create_memory(
            user_id=args.get("user_id", "usr_master"),
            category=args.get("category", "general"),
            key=args.get("key", ""),
            value=args.get("value", ""),
            project_id=args.get("project_id"),
            confidence_label=args.get("confidence_label", "CONFIRMED"),
            confidence_score=args.get("confidence_score"),
            source_type=args.get("source_type", "explicit"),
            structured_data=args.get("structured_data")
        )
        return None, {"result": "ok", "memory": res}

    if name == "search_memories":
        res = memory.search_memories(
            query=args.get("query", ""),
            user_id=args.get("user_id", "usr_master"),
            project_id=args.get("project_id"),
            limit=int(args.get("limit", 10))
        )
        return None, {"result": "ok", "memories": res}

    if name == "list_memories":
        res = memory.list_memories(
            user_id=args.get("user_id", "usr_master"),
            project_id=args.get("project_id"),
            category=args.get("category"),
            include_outdated=bool(args.get("include_outdated", False)),
            limit=int(args.get("limit", 50))
        )
        return None, {"result": "ok", "memories": res}

    if name == "update_memory":
        try:
            res = memory.update_memory(
                memory_id=args.get("memory_id", ""),
                user_id=args.get("user_id", "usr_master"),
                value=args.get("value"),
                confidence_label=args.get("confidence_label"),
                confidence_score=args.get("confidence_score"),
                category=args.get("category"),
                structured_data=args.get("structured_data"),
                project_id=args.get("project_id")
            )
            return None, {"result": "ok", "memory": res}
        except Exception as e:
            return None, {"result": "error", "error": str(e)}

    if name == "mark_memory_outdated":
        ok = memory.mark_memory_outdated(
            memory_id=args.get("memory_id", ""),
            user_id=args.get("user_id", "usr_master")
        )
        return None, {"result": "ok" if ok else "error", "outdated": ok}

    if name == "create_project":
        res = memory.create_project(
            project_id=args.get("project_id", ""),
            owner_user_id=args.get("owner_user_id", "usr_master"),
            name=args.get("name", ""),
            description=args.get("description", "")
        )
        return None, {"result": "ok", "project": res}

    if name == "get_projects":
        res = memory.get_projects(user_id=args.get("user_id", "usr_master"))
        return None, {"result": "ok", "projects": res}

    if name == "remember_user_fact":
        k = args.get("key", "")
        v = args.get("value", "")
        u_id = args.get("user_id", "usr_master")
        res = memory.set_preference(k, v, user_id=u_id)
        return None, {"result": "ok", "message": f"Remembered {k} = {v}"}

    if name == "recall_user_facts":
        k = args.get("key")
        u_id = args.get("user_id", "usr_master")
        res = memory.get_preference(k, user_id=u_id) if k else memory.get_all_preferences(user_id=u_id)
        return None, {"result": "ok", "facts": res}

    if name == "delete_memory":
        ok = memory.delete_memory(
            memory_id=args.get("memory_id", ""),
            user_id=args.get("user_id", "usr_master"),
            soft=bool(args.get("soft", True))
        )
        return None, {"result": "ok" if ok else "error", "deleted": ok}

    # Knowledge Gaining Agent Tools
    if name == "learn_topic_autonomously":
        t = args.get("topic", "")
        depth = args.get("depth", "deep")
        res = knowledge_service.autonomous_research(topic=t, depth=depth)
        return None, {"result": "ok", "research": res}

    if name == "harvest_knowledge":
        res = knowledge_service.harvest_knowledge(
            content=args.get("content", ""),
            title=args.get("title"),
            topic=args.get("topic"),
            category=args.get("category", "general"),
            code_snippet=args.get("code_snippet"),
            source_type="voice_command",
            tags=args.get("tags")
        )
        return None, {"result": "ok", "harvested": res}

    if name == "search_knowledge_vault":
        q = args.get("query", "")
        t = args.get("topic")
        lim = int(args.get("limit", 5))
        res = knowledge_service.search_knowledge(query=q, topic=t, limit=lim)
        return None, {"result": "ok", "count": len(res), "concepts": res}

    if name == "get_learning_digest":
        days = int(args.get("days", 7))
        res = knowledge_service.get_learning_digest(days=days)
        return None, {"result": "ok", "digest": res}

    if name == "set_learning_goal":
        t = args.get("topic", "")
        desc = args.get("description", "")
        t_date = args.get("target_date", "")
        ms = args.get("milestones")
        res = knowledge_service.set_learning_goal(topic=t, description=desc, target_date=t_date, milestones=ms)
        return None, {"result": "ok", "goal": res}

    if name == "list_learning_goals":
        st = args.get("status", "active")
        res = knowledge_service.list_learning_goals(status=st)
        return None, {"result": "ok", "goals": res}

    # Master Cluster Orchestrator Tools
    if name == "get_cluster_status":
        telemetry = orchestrator_service.probe_all_agents()
        return None, {"result": "ok", "cluster": telemetry}

    if name == "restart_agent_service":
        target = args.get("agent", "")
        if str(target).isdigit():
            target = int(target)
        res = orchestrator_service.restart_agent(target)
        return None, {"result": "ok" if res.get("success") else "error", "restart": res}

    if name == "execute_multi_agent_workflow":
        wf_name = args.get("workflow_name", "full_cluster_audit")
        params = args.get("parameters")
        res = orchestrator_service.execute_workflow(wf_name, params)
        return None, {"result": "ok" if res.get("success") else "error", "workflow": res}

    if name == "get_workflow_status":
        wf_id = args.get("workflow_id", "")
        res = orchestrator_service.get_workflow_status(wf_id)
        return None, {"result": "ok" if res.get("success") else "error", "workflow": res}

    if name == "auto_heal_cluster":
        res = orchestrator_service.auto_heal_cluster()
        return None, {"result": "ok", "auto_heal": res}

    if name == "broadcast_cluster_event":
        t = args.get("topic", "broadcast")
        p = args.get("payload", {})
        s = args.get("sender", "Voice Gateway")
        eid = orchestrator_service.publish_event(topic=t, sender=s, payload=p)
        return None, {"result": "ok", "event_id": eid}

    # AI Trading Bot & Market Backtester Tools
    if name == "calculate_market_pips":
        sym = args.get("symbol", "BTC/USDT")
        ep = float(args.get("entry_price", 0))
        xp = float(args.get("exit_price", 0))
        ttype = args.get("trade_type", "BUY")
        res = trading_service.calculate_pips(sym, ep, xp, ttype)
        return None, {"result": "ok", "pips_calculation": res}

    if name == "backtest_trading_strategy":
        sym = args.get("symbol", "BTC/USDT")
        strat = args.get("strategy_name", "AI_Signal_Strategy")
        sig = args.get("signal", "BUY")
        c_idx = int(args.get("candle_index", 20))
        tp = float(args.get("tp_pips", 30.0))
        sl = float(args.get("sl_pips", 15.0))
        max_h = int(args.get("max_holding_bars", 10))
        res = trading_service.backtest_strategy_at_point(
            symbol=sym, strategy_name=strat, signal=sig,
            candle_index=c_idx, tp_pips=tp, sl_pips=sl, max_holding_bars=max_h
        )
        return None, {"result": "ok", "backtest_result": res}

    if name == "verify_market_trend":
        sym = args.get("symbol", "BTC/USDT")
        p_trend = args.get("predicted_trend", "UPTREND")
        s_idx = int(args.get("start_candle_index", 20))
        d_bars = int(args.get("duration_bars", 15))
        res = trading_service.verify_trend_prediction(
            symbol=sym, predicted_trend=p_trend,
            start_candle_index=s_idx, duration_bars=d_bars
        )
        return None, {"result": "ok", "trend_verification": res}

    if name == "link_linkedin_profile_context":
        p_url = args.get("profile_url", "")
        u_name = args.get("user_name", None)
        d_niche = args.get("domain_niche", None)
        t_audience = args.get("target_audience", None)
        res = linkedin_service.save_profile_context(p_url, u_name, d_niche, t_audience)
        return {"action": "open_linkedin_drawer", "tab": "link"}, {"result": "ok", "profile_context": res}

    if name == "verify_linkedin_browser_session":
        res = linkedin_service.verify_browser_session()
        return {"action": "open_linkedin_drawer", "tab": "link"}, {"result": "ok", "browser_session": res}

    if name == "get_exam_study_guide":
        from backend.study_guide_service import generate_generic_study_guide, create_and_open_document
        topic = args.get("topic", "Penetration Testing")
        marks = int(args.get("marks", 16))
        subject = args.get("subject")
        auto_open = bool(args.get("auto_open_notepad", False))

        guide_data = generate_generic_study_guide(topic=topic, marks=marks, subject=subject)

        doc_res = None
        if auto_open:
            doc_res = create_and_open_document(guide_data["title"], guide_data["content"])

        play_cmd = {
            "action": "project_knowledge_canvas",
            "data": guide_data
        }
        return play_cmd, {
            "result": "ok",
            "study_guide": guide_data,
            "document_status": doc_res,
            "voice_summary": guide_data.get("voice_summary")
        }

    if name == "project_knowledge_canvas":
        from backend.study_guide_service import create_and_open_document
        title = args.get("title", "Academic Study Guide")
        content = args.get("content", "")
        category = args.get("category", "Computer Science")
        voice_summary = args.get("voice_summary", f"Sir, I have projected the {title} study guide onto your HUD canvas.")
        auto_open = bool(args.get("auto_open_notepad", False))

        words = content.split()
        lines = content.splitlines()
        canvas_data = {
            "title": title,
            "category": category,
            "marks": args.get("marks", 16),
            "word_count": len(words),
            "line_count": len(lines),
            "read_time_mins": max(1, len(words) // 180),
            "voice_summary": voice_summary,
            "content": content,
            "sections": {
                "Full Guide": content
            }
        }

        doc_res = None
        if auto_open:
            doc_res = create_and_open_document(title, content)

        play_cmd = {
            "action": "project_knowledge_canvas",
            "data": canvas_data
        }
        return play_cmd, {
            "result": "ok",
            "canvas_data": canvas_data,
            "document_status": doc_res,
            "voice_summary": voice_summary
        }

    if name == "create_and_open_document":
        from backend.study_guide_service import create_and_open_document
        title = args.get("title", "Document")
        content = args.get("content", "")
        app_name = args.get("app", "notepad")
        res = create_and_open_document(title=title, content=content, app=app_name)
        return None, {
            "result": "ok" if res.get("success") else "error",
            **res
        }

    if name == "run_bounty_scope_recon":
        import asyncio
        import concurrent.futures
        from backend.vapt_service import vapt_service
        scope = args.get("scope", "localhost")
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            res = pool.submit(asyncio.run, vapt_service.execute_bounty_scope_recon(scope_target=scope)).result()
        play_cmd = {
            "action": "open_vapt_drawer",
            "tab": "bounty",
            "data": res
        }
        return play_cmd, {"result": "ok", "bounty_recon": res}

    if name == "generate_lab_writeup":
        from backend.pentest_scribe_service import pentest_scribe_service
        lab_name = args.get("lab_name", "Cybersecurity Lab Walkthrough")
        platform = args.get("platform", "TryHackMe")
        target_ip = args.get("target_ip", "10.10.x.x")
        difficulty = args.get("difficulty", "Medium")
        category = args.get("category", "A01:2021-Broken Access Control")
        auto_open = bool(args.get("auto_open_notepad", False))

        writeup = pentest_scribe_service.generate_ptes_walkthrough(
            lab_name=lab_name, platform=platform, target_ip=target_ip,
            difficulty=difficulty, owasp_category=category
        )
        if auto_open:
            from backend.study_guide_service import create_and_open_document
            create_and_open_document(f"LAB_{lab_name}", writeup["markdown_content"])
        play_cmd = {
            "action": "open_vapt_drawer",
            "tab": "writeup",
            "data": writeup
        }
        return play_cmd, {"result": "ok", "writeup": writeup}

    if name == "scan_repo_secrets":
        from backend.security.secret_shield import secret_shield_scanner
        is_clean, leaks = secret_shield_scanner.scan_git_staged_files()
        scan_data = {
            "is_clean": is_clean,
            "leaks_count": len(leaks),
            "leaks": leaks,
            "entropy_threshold": 4.75,
            "status": "SECURE" if is_clean else "LEAKS_DETECTED"
        }
        play_cmd = {
            "action": "open_vapt_drawer",
            "tab": "secrets",
            "data": scan_data
        }
        return play_cmd, {"result": "ok", "secret_shield": scan_data}

    if name == "get_tata_sprint_status":
        sprint = career_service.get_tata_sprint_status()
        play_cmd = {
            "action": "open_career_drawer",
            "tab": "winterarc",
            "data": sprint
        }
        return play_cmd, {"result": "ok", "tata_sprint": sprint}

    return None, {"result": f"unknown tool: {name}"}



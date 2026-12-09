# Friday project architecture

```mermaid
flowchart LR
  L[run_friday.py] --> G[FastAPI gateway on port 8000]
  L --> A[Loopback agents on ports 8001 to 8013]
  H[Spider-Suit browser HUD] <-->|HTTP and WebSocket| G
  D[Android client] <-->|HTTP and WebSocket| G
  G --> M[Gemini Live or Ollama]
  G --> T[Tool dispatch and subagent routing]
  T --> A
  G --> S[SQLite memory]
  A --> S
  A --> W[Windows and integration services]
  R[Optional Cloudflare tunnel] --> G
```

| Area | Entry point | Inputs and outputs | Current evidence |
| --- | --- | --- | --- |
| Launcher | run_friday.py | Spawns and supervises Uvicorn workers | 14 entries in the launcher |
| Browser | frontend/index.html, main.js, pcm-processor.js | HUD events and PCM audio to gateway | Root route serves this HTML |
| Gateway | backend/raw_server.py | REST and /ws, static assets, voice events | FastAPI routes and lifespan found |
| Voice and models | raw_server.py, local_stt_service.py, local_tts_service.py, ollama_service.py | PCM and transcripts to Gemini Live or local services | Provider runtime unverified |
| Tools and agents | tools.py, subagent_router.py, orchestrator_service.py | Model tool calls and agent requests | Full permission and concurrency review pending |
| Memory | memory_service.py, memory_agent.py | Conversation and memory records to SQLite | Live data excluded from baseline |
| Desktop | automation_agent.py, system_input_service.py, vision_agent.py | Host actions and telemetry | Runtime verification pending |
| Mobile | android_app and tunnel_service.py | Kotlin client and optional remote ingress | Live handset and remote topology unverified |

Core folders include backend, frontend, android_app, adk, adk_tools, genai_sdk, spidy_master_key, scripts, assets, tests, qa, and docs. The stack uses Python, FastAPI, Uvicorn, JavaScript, HTML/CSS, SQLite, Kotlin, and Gradle. Source discovery identified 47 Python test modules under tests plus separate root and Android test files.

# Friday feature inventory

This is an initial source inventory. IMPLEMENTED means a code path was identified. UNVERIFIED means runtime behavior still needs checking.

| Feature family | Status | Source |
| --- | --- | --- |
| HUD, tool drawers and navigation | IMPLEMENTED | frontend/index.html and main.js |
| Chrono, countdown and cancel control | IMPLEMENTED | frontend/main.js and index.html |
| Voice streaming and interruption | IMPLEMENTED | raw_server.py and acoustic_filter.py |
| Wake word, language selection and local speech engines | UNVERIFIED | main.js, persona.py, local_stt_service.py and local_tts_service.py |
| Gemini Live and Ollama routes | UNVERIFIED | raw_server.py and ollama_service.py |
| Agent dispatch and orchestration | IMPLEMENTED | tools.py, subagent_router.py and orchestrator_service.py |
| Conversation history and persistent memory | IMPLEMENTED | memory_service.py and memory_agent.py |
| Desktop input, media, vision and telemetry | UNVERIFIED | automation_agent.py, system_input_service.py and vision_agent.py |
| Vault, biometrics and Sentinel | UNVERIFIED | vault_agent.py, biometrics_service.py and sentinel_agent.py |
| Knowledge, code and recovery | UNVERIFIED | knowledge_agent.py, code_agent.py and self_healing_agent.py |
| GitHub, LinkedIn, mail and career tools | UNVERIFIED | github_agent.py, linkedin_agent.py, mail_agent.py and career_agent.py |
| Android and optional remote tunnel | UNVERIFIED | android_app and tunnel_service.py |

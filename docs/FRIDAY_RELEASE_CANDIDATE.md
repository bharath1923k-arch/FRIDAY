# Friday release candidate

**Recommendation: BLOCKED ? MUST FIX FIRST**

Git HEAD and recovery branch: `eeb76c2f3a70e6b826f9886c6c53a1aaa9b52c0e`. The audited source is a working-tree snapshot on top of that commit. It has no immutable release commit or tag. The accompanying manifest fingerprints the verified code and tests and lists the wider worktree by filename. Pre-existing tracked and untracked edits overlap feature areas. A clean, reviewed candidate must be assembled before deployment. No production configuration, dependencies, or application source were edited in Phase 11.

| Verified audit changes | Service and compatibility |
| --- | --- |
| run_friday.py | Launcher supervisor only. It skips occupied ports and stops tracked process handles. Already-running workers do not adopt new launcher code. |
| backend/raw_server.py, backend/acoustic_filter.py, backend/emotion_engine.py, backend/ollama_service.py | Gateway on 8000. Per-user voice ownership, PCM validation, typed cancellation and deadlines, logout and voice response compatibility. Reload gateway to apply Python edits. Validate client reconnect and auth after restart. |
| backend/orchestrator_agent.py, backend/orchestrator_service.py, backend/security_config.py | Orchestrator on 8010. Telemetry handshake security and internal workflow cancellation. Reload orchestrator to apply. Shared security helper annotation change did not alter the existing HTTP authorization policy. |
| frontend/index.html, frontend/cyber_hud.html | Gateway-served browser assets. Refresh the browser after verified asset publication. Existing IDs and routes preserved; Chrono, Trading, and dock behavior fixed. |
| Memory, Android, Ollama daemon | No scoped audit change requires restarting the Ollama daemon, installing a new Android app, or migrating SQLite. Memory and other agent files do contain pre-existing worktree edits and must be reviewed before including them. |

Audit test files include tests/test_acoustic_filter.py, tests/test_voice_interruption_and_latency.py, tests/test_shutdown_control.py, tests/test_launcher_process_safety.py, tests/test_cyber_hud_telemetry.cjs, tests/test_orchestrator_telemetry_socket.py, tests/test_mocked_voice_gateway.py and tests/test_orchestrator_agent.py. Original reports are preserved. The sole modified tracked configuration shown by the checkpoint is .env.example, which predates the audit. No configuration values were recorded or exported.

## Phase 11B proposed scope

HEAD and baseline remain eeb76c2. No commit or staging was performed. The Phase 11B manifest specifies whole-file paths and SHA-256 fingerprints for the audit scope, plus excluded dirty paths. It is a review proposal, not a standalone deployable file set. Some scoped files include pre-existing hunks or reference other pre-existing modules. Resolve and stage dependency closure explicitly before proposing an immutable revision.

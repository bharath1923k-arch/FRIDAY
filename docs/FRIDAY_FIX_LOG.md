# Friday fix log

| ID | Change | Validation |
| --- | --- | --- |
| FRI-001 | Removed port-based process termination from startup and shutdown. Occupied ports are skipped. Shutdown acts on recorded worker handles. Remote mode is skipped when the launcher could not start its gateway. Startup output reports an attempt instead of asserting service health. | Three mocked launcher scenarios passed. Real process termination and tunnel startup were not exercised. |

Recovery uses Git branch backup/friday-audit-baseline for the committed base and .git/friday-audit-baseline/run_friday.py for the exact pre-edit working copy.

## Checkpoint follow-up

- FRI-005. Moved the right wing and System Vitals into the scrollable page at widths up to 768 px. Desktop CSS and frontend IDs and handlers were preserved.
- FRI-006. Isolated the shutdown regression with a temporary state file and a mocked subprocess. Added two launcher safety regressions.

## Phase 3 changes

- FRI-007. Updated `frontend/cyber_hud.html` to call the existing `/api/telemetry/realtime` GET endpoint and consume `success`, `cpu` and `ram`. Zero is a valid reading. Added `tests/test_cyber_hud_telemetry.cjs` and verified it with Node. No server contract was changed.

## Phase 4 fixes

- FRI-009. Added the existing IPC/local access check before accepting orchestrator telemetry connections and moved connection cleanup to a finally block. Touched backend/orchestrator_agent.py and backend/security_config.py. Added tests/test_orchestrator_telemetry_socket.py.
- FRI-010. Serialized Cyber HUD refreshes and bounded the polling batch in frontend/cyber_hud.html. Extended tests/test_cyber_hud_telemetry.cjs. No runtime service was restarted.

## Phase 5 fixes

- Cyber HUD now skips telemetry refresh while the document is hidden. The single-flight guard and timeout stay in effect. Extended the Node regression to prove a hidden document issues no requests and a visible document can poll normally. Modified frontend/cyber_hud.html and tests/test_cyber_hud_telemetry.cjs. Staging checks did not alter the launcher, firewall or ingress.

## Phase 6 changes

- Gateway skips odd-length binary PCM frames before model dispatch. The integration regression reproduced a forwarded one-byte packet before the guard. Added tests/test_mocked_voice_gateway.py.
- Trading overlay now stacks above the header while open. Narrow-screen dock aligns overflow from the start so its first items remain reachable. Changes are scoped to frontend/index.html.

## Phase 7 changes

- The voice gateway now tracks ownership by authenticated user. Opening a second user's socket no longer replaces the first. Reconnect replacement remains scoped to the same identity. Each connection cleans up its own provider context. Modified backend/raw_server.py and extended tests/test_mocked_voice_gateway.py.

## Phase 8 changes

Typed Ollama generation now runs as a connection-owned task while the WebSocket reader continues handling control events. Each generation has a separate cancellation event and queue. Interruption, replacement by a new typed request and reader exit cancel that generation. The provider iterator cooperatively closes on its worker thread. Added a cancellation and optional session recheck immediately before streaming tool dispatch. Modified backend/raw_server.py, backend/ollama_service.py and tests/test_mocked_voice_gateway.py.

## Phase 8 completion checkpoint

Added an optional in-process cancellation event to backend/orchestrator_service.py. The sequential runner stops dispatching subsequent steps and persists CANCELLED while retaining actual results for started steps. Existing HTTP contracts were unchanged. Extended tests/test_orchestrator_agent.py and tests/test_mocked_voice_gateway.py. No gateway production code changes were required for the added concurrency scenarios.

## Phase 9 fixes

Typed Ollama-over-WebSocket generation now uses a 30-second socket I/O timeout, a 45-second gateway output deadline, and four process-wide typed-stream worker slots. A timed-out worker retains its slot until it exits. Saturation and provider failures return a bounded public error and turn completion. Logout now cancels the target socket's pending typed generation before closing it. Session-authenticated sockets revalidate before processing incoming actions. Modified backend/raw_server.py, backend/ollama_service.py and tests/test_mocked_voice_gateway.py.

## Phase 11B changes

Added existing IPC dependency to both orchestrator mutation routes. The launcher now catches worker process creation errors, leaving that slot available for the existing retry loop. Extended tests/test_orchestrator_agent.py and tests/test_launcher_process_safety.py. No production service or configuration changes. Existing Spider-Suit assets and proposal are unchanged.

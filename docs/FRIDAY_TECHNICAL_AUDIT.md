# Friday technical audit

| ID | Priority | Finding | Evidence |
| --- | --- | --- | --- |
| FRI-001 | P1 | Launcher could force-terminate an unrelated Windows process based solely on its listening port. It did so during startup, restart, and shutdown. | run_friday.py pre-edit backup. Fixed in this pass and verified with mocks. |
| FRI-002 | P2 | README architecture describes 12 services while the actual launcher declares 14 including Mail and Career. | run_friday.py AGENTS and README. Current map records the discrepancy. |
| FRI-003 | P2 | Existing Chrono and Mission Sentinel layout mitigation requires viewport evidence. | frontend/index.html contains bounded, scrollable cards. Clipping remains unverified. |
| FRI-004 | Review | Gateway readiness and ownership need stronger verification before opening remote ingress. | Launcher checks a child process handle and liveness. End-to-end readiness and port ownership are unverified. |

Defensive authorization, WebSocket origin, and shared-state review remain open. No vulnerability reproduction or external testing was performed.

## Checkpoint follow-up

- FRI-005 (P2). On the 390 px HUD, fixed right-wing positioning overlapped System Vitals and the command area. Narrow screens now place the panels in document flow. Twelve browser state checks passed.
- FRI-006 (P1 test safety). The shutdown cycle test called the OS and used the standard state path. The test now simulates the command and uses temporary state.
- Frontend integration inventory started. Static counts across main.js and index.html found 125 fetch calls, one WebSocket constructor, 281 event listener registrations, and 101 unique literal API paths. Backend scanning found 273 distinct literal decorated app routes. Dynamic URLs, message contracts, and route-method matches remain unverified.

## Phase 3 contract and security review

- FRI-007 (P2, fixed). Cyber HUD requested an absent telemetry route and expected field names from a different response. The existing gateway response now drives both meters.
- FRI-008 (P2, open). Cyber HUD Sentry and Career still address loopback agent ports in the browser. These refer to the viewer's device on remote clients. Gateway compatibility and auth must be reviewed before changing them.
- FRI-009 (security, exposure pending). The loopback orchestrator telemetry WebSocket accepts without an endpoint-level origin or session check. Production binding and proxy exposure remain unverified. The gateway voice WebSocket implements origin and authentication policy. Full authorization and isolation tests remain pending for both.
- HTTP extraction identified 102 literal `/api/` fetch call sites. After the telemetry repair, 100 have exact decorated path candidates. Exact path matches alone do not verify schema, handling or access control. Dynamic and absolute endpoints need a separate pass.

| WebSocket | Contract observed | Runtime evidence |
| --- | --- | --- |
| Gateway `/ws` | Duplex binary audio and JSON voice events. Browser handlers cover connection, close and incoming messages. | Targeted source and mocked voice regressions only. Refresh, retry, cancellation and isolation not fully verified. |
| Orchestrator `/api/cluster/ws/telemetry` | Server sends `telemetry_pulse` with `data` every three seconds. | Source inspection only. No browser or Android caller found in the searched source. |

## Phase 4 telemetry exposure and HTTP checks

FRI-009 (Low on the observed host, fixed in source). Windows showed port 8010 listening only on 127.0.0.1. The launcher binds that Uvicorn agent to loopback. The checked-in tunnel points to gateway port 8000, and no gateway relay or browser/Android caller for the telemetry socket was found in the searched sources. External proxy and firewall policy were not verified. The old telemetry handler accepted before applying an authorization check. The socket now uses the same IPC/local policy as agent HTTP and rejects denied handshakes before collecting cluster telemetry. Existing permitted local clients and callers with a valid IPC header keep the same message schema. Mock tests verify the policy and cleanup. This source change has not been deployed to the running listener.

FRI-010 (P2, fixed). The Cyber HUD scheduled poll and manual refresh could overlap while HTTP calls were pending. Refreshes now share a single in-flight guard and a five-second abort budget for the batch. The existing GET /api/telemetry/realtime contract remains unchanged. The browser still calls the local Sentry and Career ports for their data. Gateway voice WebSocket and complete HTTP contract coverage remain open.

## Phase 5 staging verification

FRI-009 retained Low severity for the observed host. Uvicorn served the updated app on an ephemeral loopback staging port with synthetic data and a temporary source/state copy. Local, trusted-origin, and valid IPC clients received telemetry. Untrusted origin, invalid IPC paired with untrusted origin, and cross-site handshakes received HTTP 403. The stream ignored non-JSON inbound frames and continued sending; client tracking cleared after disconnect. Under the existing policy an invalid IPC header does not override an independently permitted local connection. Live port 8010 remained loopback. Windows firewall profiles were enabled; effective inbound rules and external proxy exposure remain unverified. The checked-in tunnel selects port 8000. No live restart or ingress change occurred.

Voice gateway ASGI checks verified remote rejection for missing and untrusted origins, missing auth, and a mocked expired session. Accepted sessions, provider streaming, reconnect, cancellation, and cross-user isolation remain unverified. One unique HTTP route was exercised this phase, GET /api/telemetry/realtime returned HTTP 200 with zeros through the gateway using mocked readers. Full HTTP matching remains open.

## Phase 6 voice and routing audit

A binary frame with an incomplete PCM16 sample was reaching the provider. The gateway now discards odd-length frames before dispatch. A real ASGI WebSocket with a dummy session and mocked provider verified audio input, speaking event, returned PCM, interruption suppression, and normal cleanup. The test injects a stale response after interruption and then verifies the following valid response. No microphone or live provider was used.

Gemini WebSocket initialization tries the configured model before hard-coded alternate Gemini models. Exhaustion selects Ollama, verified as an engine status only. Audio and tool execution through Ollama fallback remain unverified. Source review found the process-global gateway owner replaces a previous connection and the orchestrator workflow API has no explicit cancellation operation in the inspected modules. Concurrent isolation, workflow cancellation and worker shutdown have no new runtime evidence. No new HTTP route was verified in this pass.

## Phase 7 isolation and fallback

The two-user regression initially failed because a process-wide owner closed B when A connected. After switching to per-user ownership, distinct PCM reached the correct mock sessions during overlapping connections. B still streamed after A disconnected, reconnected, and interrupted. All three mocked provider contexts closed once. This tests socket ownership and audio routing. Shared emotion, biometrics, speech-filter state, and cross-user memory access were not verified. An orderly ASGI reconnect was exercised; simulated transport loss and active-session revocation remain open.

The fallback regression now exhausts Gemini, sends a typed prompt through the mocked Ollama stream, receives one transcript and mocked TTS audio, and completes. The provider call and memory writes carried the authenticated synthetic user ID. No live Ollama call, tool execution, or fallback cancellation was exercised. Source review confirmed the typed fallback reads the provider stream inline in the same coroutine that receives cancellation messages. Workflow cancellation is not exposed by the inspected orchestrator routes. Both need separate fixes and regression coverage.

## Phase 8 interruption and tool safety

The previous typed fallback consumed the stream in the WebSocket receive coroutine. A controlled provider with a 750 ms maximum gate demonstrated that stale output arrived before control dispatch. The new task separation lets repeated interrupts and a following control message be processed while the mock is still gated. The client received no canceled audio or late transcript before the next valid turn. Queued tool dispatch was tested with a synthetic NDJSON response, both after cancellation and after a mocked session recheck failed. The tool was never called. Existing dispatch permission logic was retained; workflow-wide deduplication and confirmation were not reverified.

Typed Ollama changes do not cancel workflows. The inspected orchestrator still has no task cancellation API. A synchronous provider read, an already-running TTS call, or a tool that has already started may continue until it returns. The gateway suppresses canceled output; it does not roll back a side effect. Offline microphone streaming and provider connection-time cancellation are separate paths.

## Phase 8 final concurrency and workflow details

Separate authenticated Ollama streams retained distinct audio/transcripts and cancellation events. A disconnect signaled cancellation before its mocked reader was released. A reconnected and B continued; the old stream closed once after release and delivered no stale response to the new socket. Temporary SQLite history queries returned only the seeded user's row. Expired and revoked credentials were rejected on new connections using the actual SessionManager.

The workflow engine is sequential. An optional in-process event prevents later side-effecting dispatches and records CANCELLED; tests cover cancellation before the parent, during the parent, during A, and on a mocked agent failure. Completed actions retain completed outcomes, and a failure retains its existing offline_simulated status. No caller-facing workflow cancellation or retry scheduler was added. In-flight synchronous work remains non-preemptible. Native blocked reads can retain a worker until the I/O returns or times out.

## Phase 9 provider and authentication readiness

Verified typed local streaming deadline, blocked-worker containment, slot release, late-output suppression and error sanitization against mocks. urllib timeout covers socket I/O and is not a wall-clock worker abort. An indefinitely blocked native or synchronous call cannot be forcibly canceled; four blocked workers saturate this typed path instead of accumulating. Offline microphone and direct HTTP Ollama paths retain their existing policy.

Two unique HTTP contracts exercised with ASGI: GET /api/auth/verify returns authenticated session state before logout and false after; POST /api/auth/logout returns success, invalidates the session, cancels pending typed generation and closes the target socket with 4001. Another user remains connected. Idle expiry without incoming actions, Gemini active output revocation, Android client QA and wider route inventory remain open.

Ollama at loopback port 11434 reports the installed defaults llama3.2:latest and qwen2.5-coder:7b. The approved direct streaming test used llama3.2 with synthetic prompts. With the model loaded, Ollama reported 2.6 GB and 100% GPU on the RTX 5060 host. This does not establish gateway-to-live-provider fallback or real voice performance.

Gemini source retains configured Live model then alternates, and Ollama on exhausted connection attempts. For live staging, budget at most six short Gemini sessions using a restricted test credential: success, streaming and identity, cancellation, rate-limit handling if observed, and alternate/fallback coverage. Keep deliberately simulated timeout, invalid auth and provider failures in mocks where possible. Obtain separate approval and confirm the configured model's current input/output audio pricing and account quota before sending any billable request. No Gemini requests were sent. A new workflow cancellation endpoint is deferred because active work has no public asynchronous ownership/status lifecycle. Keep the current internal optional event and unchanged HTTP contract.

## Phase 10 live integration evidence

Isolated authenticated ASGI gateway used actual loopback Ollama with all configured Gemini connection attempts mocked unavailable. The gateway reported Ollama, streamed real local tokens and stubbed PCM, and completed a turn. The next turn was interrupted after a token; iterator closure and a successful follow-up turn were observed. Tool declarations were removed and dispatch was guarded, with zero tool calls observed. This does not independently validate tool deduplication when tools are enabled, physical TTS, server-side generation abort, or concurrent live gateway user isolation. No Gemini API traffic, production service restart, or persistent model configuration change.

Additional HTTP contract: authenticated GET /api/ollama/status returned HTTP 200 with live installed model names. A mocked tags timeout returned HTTP 200 with online=false, empty models and error. Status uses a hard-coded endpoint and synchronous call in an async handler. Routing and operational hardening remain open.

## Phase 11B IPC and exposure

POST /api/cluster/events/publish and POST /api/cluster/workflow/execute had no route-level IPC dependency. Apply the same require_agent_ipc_auth dependency used by restart and auto-heal. No web or Android caller was found. Gateway tool dispatch is a separate internal path. The cluster API still uses a shared internal trust boundary rather than user ownership; avoid forwarding these endpoints through an untrusted proxy.

Observed Voice Gateway listening on 0.0.0.0:8000, Orchestrator and Ollama on 127.0.0.1:8010 and :11434. Active firewall profiles were enabled with default inbound Block. Effective matching-port rule access was denied. Windows portproxy listed no entries and no named cloudflared, nginx or caddy process was observed. The checked-in tunnel targets 8000. These observations do not establish upstream route or public reachability. Treat the original absent mutation policy as a release-blocking risk if intermediaries expose it; deployment exposure and severity remain conditional.

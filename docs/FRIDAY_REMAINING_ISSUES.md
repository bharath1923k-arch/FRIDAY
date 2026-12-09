# Friday remaining issues

- NOT TESTED ? Live launch, worker recovery, tunnel ownership and readiness, Android connectivity, and Debian deployment.
- NOT TESTED ? Live voice, Gemini and Ollama routing, hardware and language cases, and end-to-end latency.
- NOT TESTED ? Chrono countdown and Sentinel at the six requested viewport sizes.
- OPEN ? Complete feature-level source inventory and defensive review of tool permissions, WebSocket access, and shared memory.
- OPEN ? Expand regression coverage and capture staging performance and rollback evidence.

## Checkpoint follow-up

- The six-size simulated Chrono geometry and Cancel Shutdown hit-target checks are complete. Full control interaction, expanded drawers, and live data remain NOT TESTED.
- The complete suite requires isolation of OS, credentialed platform, and external side effects before execution. Only the reported targeted selection was executed.
- Frontend route and WebSocket contract matching, mocked voice and AI coverage beyond the targeted checks, and the defensive security review remain open.

## Phase 3 remaining work

Isolate and review the 1,185 remaining pytest cases before running them. Python audit hooks do not sandbox native calls. Finish request and message contracts, remote HUD routes, keyboard and actual drawer interactions, orchestrator WebSocket access controls, and the remaining defensive review.

## Phase 4 remaining verification

Validate firewall and reverse proxy configuration in staging, connection and message limits, gateway voice reconnect and isolation, the remaining HTTP request contracts, remaining drawer interactions, and the 1,182 original pytest cases blocked from execution. The Phase 4 source fixes are not deployed.

## Phase 5 remaining work

The orchestrator source fix passed loopback staging. Deployment approval, effective firewall rules, external proxy exposure, successful voice sessions and model streaming, full HTTP matching and complete HUD interaction coverage remain open. Prioritize mocked provider routing, voice recovery, and agent cancellation after the remaining gateway checks.

## Phase 6 outstanding verification

Complete network-loss reconnect, active-session expiry, cross-user ownership, local Ollama audio and tools, duplicate prevention, cancellation across dependent workflows, controlled timing baselines, and HTTP route contracts. The global voice ownership policy and lack of an explicit orchestrator workflow cancellation operation need an isolated design and runtime review.

## Phase 7 remaining verification

Test transport-loss recovery, active-session revocation, isolation of conversation state, fallback cancellation, malformed and unavailable Ollama responses, tool idempotency, dependent workflow cancellation and Emergency Stop. Collect controlled timing distributions and expand the verified HTTP inventory. The legacy genai_sdk gateway was outside the launcher scope and is unchanged.

## Phase 8 cancellation gaps

Verify concurrent two-user Ollama streaming and interruption, disconnect during blocked reads and reconnect, active-session revocation for non-tool output, Gemini connection-time cancellation and output already sent to the device. Workflow cancellation needs stable task ownership, dependency and retry semantics, and a compatible control interface. Existing synchronous I/O and started tool operations remain non-preemptible. Benchmark repeated routing, cancellation, and cleanup before drawing latency conclusions.

## Phase 8 explicit blockers

A permanently blocked provider read cannot be forcibly unwound by the synchronous client; gateway task cancellation and stale-output suppression do not join or abort that worker. Started HTTP and tool work can finish. Public workflow cancellation and retry integration remain open because the deployed API is synchronous and the engine exposes no retry scheduler or authenticated cancellation handle. Also unverified: active-stream expiry/revocation for ordinary output, full conversation context isolation beyond scoped history, duplicate request ID handling, Gemini connect-time cancellation, and independent last-event/cleanup latency measurements.

## Phase 9 open items

Verify live gateway-to-Ollama fallback, long/concurrent local sampling, server-side model abort, native blocked reads, Gemini staging after explicit billing approval, physical voice metrics, idle session expiry, Android pairing, and remaining HTTP routes. Deploy and restart only after approval. No live provider benchmark beyond the approved direct local Ollama smoke run.

## Phase 10 remaining validation

Compare long requests with a consistent runner profile and observe queue/CPU/VRAM peaks before changing worker limits. Confirm server-side abort, live concurrent gateway isolation, real TTS and model tool authorization/idempotency. Verify remaining HTTP contracts and the already planned live Gemini and physical voice measurement only with separate approval.

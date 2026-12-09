# Friday release test results

- **53 passed, 0 failed, 0 skipped** in guarded pytest. The selection covered process-safe launcher and shutdown, gateway voice and fallback, deadline/saturation, two-user interruption/reconnect, session logout, guarded typing, workflow cancellation and telemetry authorization. Original-suite checkpoint stays 42 of 1,217 verified, 1,175 pending isolation.
- Staging Uvicorn gateway, orchestrator and memory served on separate ephemeral loopback ports under dummy credentials and temporary state. Gateway root and auth verify, orchestrator health and memory status passed. All three exited. Native startup hooks and the complete 14-worker startup were disabled. The initial harness expected a status field on the memory response; the corrected assertion checked the actual success and count fields.
- Cyber HUD Node regression passed. Browser-only Chrono Cancel Shutdown trial clicks passed at 1366 by 768 and 390 by 844 with intercepted traffic and a simulated countdown. The separate UI proposal preserves current source. Focus/voice-control and full drawer coverage remained bounded by earlier checkpoints.
- Phase 10 real local fallback evidence was reused without additional inference. No host shutdown, paid request, production service startup/restart or deployment occurred.

## Phase 11B final evidence

57 guarded pytest passed, 0 failed or skipped. Four cases were added, two parameterized route-policy cases and two launcher cases. Scope includes the existing gateway, voice, IPC telemetry, memory and workflow regressions. Original coverage remains 42 of 1,217 with 1,175 awaiting isolation. Cyber HUD Node passed.

Both mutation paths reject unauthenticated or wrong-token remote callers and an untrusted browser origin with HTTP 403 before mocked dispatch. Local and valid-IPC cases succeed. The launcher tests verify occupied-port skip, launch exception recovery, dependency-first order for a two-worker model, and cleanup using only tracked workers. Native hooks and the full worker tree were not executed.

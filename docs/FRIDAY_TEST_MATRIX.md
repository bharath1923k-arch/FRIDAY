# Friday test matrix

| ID | Feature and category | Preconditions and input | Expected | Actual | Status | Source or evidence |
| --- | --- | --- | --- | --- | --- | --- |
| FRI-T01 | Launcher conflict, mocked unit | Port marked occupied | Skip spawn | Spawn not called | PASS | run_friday.py |
| FRI-T02 | Launcher startup, mocked unit | Port marked free | Invoke worker spawn | One mocked spawn | PASS | run_friday.py |
| FRI-T03 | Launcher shutdown, mocked unit | One owned handle and one skipped slot | Stop only owned handle | Owned terminate called once, shell process lookup unused | PASS | run_friday.py |
| FRI-T04 | Voice and HUD targeted regression | Existing project venv and selected pytest modules | Complete with zero failures | See current regression result in fix log | PASS | tests |
| FRI-T05 | Chrono and Sentinel, responsive | Six requested viewport sizes, synthetic countdown | Cancel visible and panels reachable | Pending browser measurements | NOT TESTED | frontend/index.html |
| FRI-T06 | Provider, hardware, device and deployment E2E | Authorized staging, microphone, providers and handset | Connect, recover and preserve state | Pending | NOT TESTED | gateway, Android and deployment path |

Full feature-level matrix remains incomplete.

## Checkpoint follow-up

| Area | Evidence | Result |
| --- | --- | --- |
| Launcher and targeted regression | 54 tests, including two new mocked launcher checks | PASS |
| Shutdown cycle | Two shutdown module tests with the command mocked for the scheduled cycle | PASS |
| HUD layout | Edge with local intercepted assets, 6 sizes and 2 states. Narrow-screen panel bounds and actionability of Cancel Shutdown verified. | PASS |
| Complete configured suite | 1,217 tests collected. Execution pending isolation of side-effecting integrations. | NOT TESTED |

## Phase 3 isolation

Collected all 1,217 configured pytest node IDs in a temporary source copy without the project environment or databases. With a dummy Gemini key and Python audit hooks blocking process creation, registry writes and socket connections, 32 passed, 0 failed and 0 skipped. The other 1,185 were blocked from execution pending review and isolation. Static category flags in the task TSV are provisional. The standalone mocked Cyber HUD telemetry regression also passed.

## Phase 4 isolated results

40 pytest passed, 0 failed and 0 skipped on the final guarded rerun. This includes the 32 previously selected tests, three newly isolated orchestrator database and event tests, and five new mocked telemetry cases. Thus 1,182 of the original 1,217 remain blocked pending isolation and review. The initial attempt hit five harness failures because the Windows async loop needed a socket pair. The final mock tests exercise immediately completed coroutines under the original socket block. The Node Cyber HUD test passed separately.

## Phase 5 testing

Five additional original pytest cases passed using an isolated staging copy: LRU basic operations, eviction, TTL, thread safety, and token bucket. Across the original inventory, 40 of 1,217 have passed in guarded runs and 1,177 remain blocked pending review. No original test failed or skipped in this Phase 5 batch. Seven orchestrator staging checks, four gateway rejection checks, one HTTP contract check and the extended Node regression passed separately. No new test file was added.

## Phase 6 mocked gateway results

21 pytest cases passed in a temporary guarded checkout: 18 previously isolated original cases and three new parameterized gateway cases. The new cases cover accepted authenticated Gemini streaming, primary connect timeout with alternate Gemini streaming, and Ollama engine selection after all Gemini connection attempts fail. Synthetic PCM, interruption suppression, and cleanup were verified on both Gemini paths. The original cumulative isolated count remains 40 of 1,217, with 1,177 blocked pending review. The existing Cyber HUD Node regression also passed.

## Phase 7 guarded results

22 passed and zero failed or skipped in the final run: 18 previously isolated original tests and four gateway regression cases. One two-user regression was added and the existing fallback case was extended. Original suite counts remain 1,217 collected, 40 verified and 1,177 blocked. No additional HTTP contract was verified.

## Phase 8 verification

Before the fix, the slow provider regression received a stale transcript instead of the following control acknowledgement, and the run reported 1 failed and 22 passed. The final guarded run reported 29 passed, 0 failed, 0 skipped. This includes 20 original cases and nine gateway/provider regression cases. Five cases were added this phase: interruption before first token, during streaming, during synthesis, canceled pending dispatch, and revoked pending dispatch. Two original typing cancellation and confirmation tests were newly isolated, bringing cumulative original coverage to 42 of 1,217, with 1,175 blocked pending review. Existing two-user Gemini, fallback and cleanup cases passed. Concurrent two-user Ollama cancellation and transport-loss reconnect were not exercised.

## Phase 8 final guarded run

39 passed, 0 failed, 0 skipped. The run includes 20 previously isolated original tests, nine existing regression cases, and ten added cases: five repeated two-user transcripts, four workflow cancellation boundaries and one temporary SQLite history check. Original cumulative coverage is unchanged at 42 of 1,217 verified, with 1,175 pending isolation review. The concurrent scenario covers both directions of interruption, simultaneous interrupt requests, disconnect while blocked, valid reconnect, stale suppression, per-provider close-once, and expired/revoked handshake rejection.

## Phase 9 verification

Final guarded run: 41 passed, 0 failed, 0 skipped. Added two regression cases for blocked-worker deadline and active logout, extending coverage to two HTTP contracts. Original cumulative coverage remains 42 of 1,217, with 1,175 pending isolation. Approved direct Ollama: 12 requests, of which 10 completed, one stream was intentionally closed after the first token and one timed out before response headers. No production service restart or live Gemini/microphone action.

## Phase 10 verification

41 guarded pytest passed, 0 failures or skips. Existing blocked-read, worker saturation, late output and logout regressions ran. Original coverage unchanged, 42 of 1217 verified and 1175 pending. No new automated cases committed. Live local request budget: 30 total, 17 controlled baseline, 10 option probes and 3 isolated gateway turns including one intentionally interrupted. One HTTP status contract verified separately. Four-way and live two-user gateway were not exercised.

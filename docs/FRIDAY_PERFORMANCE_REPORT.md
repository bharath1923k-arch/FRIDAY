# Friday performance report

No performance optimization was applied in this pass. Production latency and resource usage remain NOT TESTED. The removed forced startup pause is incidental to the launcher safety fix. No before-and-after startup speed claim is made.

Measure startup to readiness, first playback, first model token, WebSocket round-trip, representative SQLite lookups, and CPU/RAM/GPU use on staging. Record the service host, model, request mix, number of repetitions, and median and p95 for both runs.

## Phase 6 timing scope

The mocked tests handle controlled provider outcomes, including a raised timeout. They do not establish routing latency distributions or wall-clock timeout enforcement. First-token, fallback and cancellation medians and p95 remain unmeasured. No live inference performance is claimed.

## Phase 7 measurements

No controlled routing latency distribution was collected. Guarded suite duration is test harness time and does not measure model selection, first token, fallback, cancellation or reconnect overhead. No inference performance claim is made.

## Phase 8 mocked timings

Before the fix, the 750 ms gated mock emitted a stale transcript before the next control event, so the run did not record a valid control acknowledgement time. Afterward the ASGI test measured interruption to the next control acknowledgement at 0.37 ms before first token, 0.44 ms during token streaming and 0.53 ms during mock synthesis. Each is a single observation; there is no median or p95 claim. These are in-process control timings, not inference time, physical audio stop time, or blocking provider cleanup latency.

## Phase 8 concurrency timing samples

Across five guarded two-user runs, interruption to next control acknowledgement took median 0.38 ms, nearest-rank p95 0.60 ms, max 0.60 ms (n=10). Mock read release to observed iterator closure took median 0.08 ms, p95 0.09 ms, max 0.09 ms (n=10). Both use rounded measurements. These values measure in-process mock gates. Separate last-transcript, last-audio, task-cleanup and real provider abort timings were not sampled. Physical speaker stop was not measured.

## Phase 9 live local Ollama and voice measurement plan

Direct loopback HTTP, synthetic prompts, llama3.2:latest, temperature zero. Initial request timed out at the 25-second socket budget before response headers. Short retry measured 10,320.4 ms to first token and 11,383.7 ms total. Six subsequent short serial requests measured first token median 47.4 ms and nearest-rank p95 155.9 ms, total median 53.8 ms and p95 162.9 ms. Two parallel requests measured first token median 6,304.2 ms and max 6,345.3 ms, total median 6,349.0 ms and max 6,355.5 ms. Two samples are insufficient for a useful tail estimate. Client closed a stream after 51.0 ms at the first token; next request completed in 45.4 ms. The close check does not measure server-side generation cancellation.

For voice staging, assign a synthetic correlation ID per turn and timestamp PCM ingress, STT final, model request, first token, first synthesized PCM, first/last WebSocket PCM, interruption and reconnect ready. Use monotonic clocks per process and correlate browser/server clocks with a synchronization exchange. Record at least 20 samples per mode and separate cold, warm and concurrent runs. Report median, nearest-rank p95, failures and sample count separately for mocks, local, cloud and physical audio. Measure physical playback with a timestamped loopback recording or external recorder. No microphone or physical stop measurement took place.

## Phase 10 controlled benchmark

Ollama 0.40.19, llama3.2:latest Q4_K_M 3.2B, i7-13700 and RTX 5060 (driver 621.24, 8,151 MiB VRAM). Before testing, total/free RAM was 24,834,160/7,709,024 KiB, GPU memory 4,607 MiB and utilization 1%. The resident runner was 2.6 GB, 100% GPU and 4,096 context. These are point observations, not peak sample utilization. Service queue configuration and per-request CPU/RAM utilization were not exposed by this run.

Direct baseline used one identical 38-token prompt, 4,096 context, temperature 0, seed 71, maximum 16 generated tokens and 5-minute keepalive. Four barrier-started pairs used the same configuration. All 17 requests completed, eight output tokens each. Four-way testing was deferred because peak resources were not instrumented and pairwise behavior already answered the reproduction question.

| Scenario | n | First token median | First token p95 | Total median | Total p95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Nonresident initial request | 1 | 2708.03 ms | unavailable | 2763.44 ms | unavailable |
| Warm serial | 8 | 15.98 ms | 43.98 ms | 61.62 ms | 92.79 ms |
| Warm paired | 8 | 46.67 ms | 78.57 ms | 91.96 ms | 128.65 ms |

TCP medians were 0.52/0.60 ms and headers 15.95/46.64 ms for serial/paired. Server prompt evaluation medians were 6.66/6.68 ms and generation 45.65/45.70 ms, with 175.26/175.04 tokens/s. The later response in each pair had first token at 69?79 ms, consistent with waiting behind the first request. Queue time was inferred, not observed directly. The prior 6.30-second paired median did not recur under controlled warm settings. Initial model load alone took 2537.95 ms.

Option switching probes using a common 37-token prompt found 3.15?3.26 seconds of reported load after several runner-option changes. Repeating gateway options reported 4.43 ms load and 33.96 ms first token. A separate test adding num_gpu=99 or num_thread=8 produced a reload at that step. Repeating either override stayed warm. Removing num_thread caused a reload; removing the tested num_gpu override did not in that one probe. Avoid mixing runner options on the same shared instance and validate a consistent profile against longer prompts before changing code or deployment defaults. Keep existing gateway deadline and worker cap at this checkpoint. No production optimization was applied.

Staging real local gateway, Gemini mocked unavailable and TTS synthetic: fallback status 9.64 ms, first turn token/audio/completion 7568.52/7774.11/7779.89 ms, recovery 4206.74/4439.33/4450.33 ms. Interrupt to control marker was 0.62 ms and observed iterator closure within 8.19 ms. Those are single observations. No physical audio or server-side abort latency was measured.

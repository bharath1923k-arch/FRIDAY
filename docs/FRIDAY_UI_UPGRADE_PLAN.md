# Friday UI upgrade plan

Existing right-wing CSS bounds Chrono and Mission Sentinel independently. Verify the normal state and a synthetic active countdown at 1920?1080, 1366?768, 1280?720, 1024?768, 768?1024, and 390?844 before changing layout. Check keyboard focus, Cancel Shutdown reachability, internal scroll, dock overlap, and reduced motion.

No HUD changes were made in this pass. Before-and-after screenshots remain NOT TESTED.

## Checkpoint follow-up

Captured normal and simulated countdown screenshots at all six sizes in the Codex task output folders hud-before and hud-after. At 390 px, the before capture showed System Vitals covering part of Chrono and the stacked cards over the command area. Narrow layouts now scroll in document order. Playwright verified separation of the right wing, Vitals and stage at both narrow sizes and trial-clicked Cancel Shutdown at all sizes. Network requests were intercepted and no shutdown command was sent. Expanded drawers and every command control still require individual checks.

## Phase 3 drawer checks

Playwright intercepted HTTP and WebSocket traffic. Code, RAG, GitHub, Mobile, LinkedIn, Healing, Sensor Emotion, Media Studio, Mail, Career and Sentry passed repeated open and close controller state checks at all six requested sizes (66 combinations). Trigger buttons, actual rapid clicks, keyboard focus, Escape, listener cleanup and remaining drawers were not verified. The prior desktop layout was preserved by the unchanged 768 px media condition.

## Phase 4 actual drawer interactions

VAPT, Career, Mail and Sentry passed real pointer open and close clicks and Enter activation at all six sizes, for 24 drawer/viewport combinations. Browser traffic was intercepted. Other drawer buttons, Escape, rapid clicks, focus restoration, scroll locking and voice integration remain unverified.

## Phase 5 drawer interaction checks

Tested Code, RAG, LinkedIn, Media Studio, Trading and Swarm with physical pointer events, Space activation, and close-button clicks at all six viewports. 34 of 36 combinations passed. Trading at 1024 by 768 and Media Studio at 390 by 844 timed out under the 1.4-second action budget. The failing interactions were not localized within those sequences, so no source defect or repair is claimed. HTTP and WebSocket traffic were intercepted. Focus restoration, Escape and remaining controls still need verification.

## Phase 6 drawer fixes and verification

At 1024 × 768 the Trading drawer opened, but the header intercepted clicks on its close button. The open overlay now stacks above that header. At 390 × 844 the centered overflowing dock clipped its starting controls and the Image Studio button could not be reached. Narrow screens now align dock contents at the start. The full six-drawer by six-viewport rerun passed 36 of 36 combinations with intercepted requests, actual click, Space activation, and close clicks. The rerun recorded action traces and timings. No screenshots were captured for this pass.

## Phase 7 screenshot evidence

Actual pointer open and close passed for Trading at 1024 by 768, Image Studio at 390 by 844, and both at 1920 by 1080. Four final screenshots are in Codex Outputs. Browser traffic was intercepted. Phase 7 made no HUD source edits.

## Phase 11 separate visual proposal

Prior layout defects are tracked above. Remaining polish targets are dense status text, limited distinction between secondary metadata and active controls, prominent decorative shadows, and small mobile dock targets. The preview uses system typography on status cards, clearer countdown hierarchy, quieter shadows, 44 px mobile dock targets, visible keyboard outlines and reduced motion. Preserve red/cyan identity and existing layout and IDs. Prefer CSS and no new fonts, animation loops or GPU-heavy effects. Verify contrast, focus and hit areas on six target viewports. Screenshots are available in Codex Outputs for desktop and phone. Preview CSS was injected only into the test page and is awaiting approval.

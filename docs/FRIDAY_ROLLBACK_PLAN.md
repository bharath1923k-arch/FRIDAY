# Friday rollback plan

- Before deployment, identify the last deployed revision and exact service entry points. The Git audit baseline is a recovery reference, not a substitute for verifying the deployed version. Keep the existing launcher and frontend file backups.
- Roll back for failed health/auth/voice smoke, unexpected exposure, tenant isolation failure, or persistent timeout and reconnect failures. Stop the maintenance rollout and preserve sanitized evidence.
- Restore the previous approved code and configuration, then restart only affected workers using the approved process owner. Start required dependencies before the gateway. Do not kill unknown listeners.
- Restore data only if a verified data change requires it and the data owner approves. Test restoration with a disposable copy and verify schema integrity and expected counts before any live recovery.
- Recheck bind addresses, health, auth, WebSocket reconnect, scoped memory, and reported source version. Confirm rollback completion before reopening access.

## Phase 11B component rehearsal

In the temporary staging copy, candidate orchestrator health passed. A mocked topology error returned HTTP 500. Baseline eeb76c2 orchestrator source loaded with staged dependencies and health passed. A synthetic in-memory SQLite backup restored the known row and passed integrity check. This is a component exercise. It does not certify restoration of the full candidate, deployed configuration, or persisted production schema/data.

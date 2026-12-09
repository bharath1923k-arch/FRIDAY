# Friday audit handoff

Work in the existing checkout at D:\Voice Assisstant. Preserve local edits. The committed starting point was eeb76c2, with 40 modified and 64 untracked paths before the audit edits. The exact launcher backup is under .git/friday-audit-baseline.

Continue with local defensive review and mocked launcher recovery tests, followed by browser checks with synthetic countdown state. Use a staging copy of the database and isolated service endpoints before exercising live providers, mobile access, or deployment. Verify gateway readiness, worker process ownership, and tunnel shutdown through test doubles before enabling ingress in staging. Establish performance measurements before optimization.

## Checkpoint follow-up

The original baseline remains at eeb76c2. The pre-CSS frontend snapshot is in .git/friday-audit-baseline/frontend-index-before-layout.html. Continue with an isolated regression harness, route and message contract matching, and individual browser checks for expanded controls.

## Phase 9 staging deployment and rollback checklist

- Capture the exact reviewed source revision or patch set. Preserve baseline eeb76c2 and back up the live SQLite databases with a consistent SQLite backup, plus configuration and deployment manifests without exporting secrets.
- Compare staging and production runtime versions, locked dependencies, model availability, bind addresses, service ports, credential scopes and firewall/tunnel configuration. Validate backups by restoring to a separate staging path.
- Prepare approved startup order with dependent agent workers before the gateway. Phase 9 Python changes require reloading or restarting the gateway worker to take effect. Active sockets would disconnect and clients must reconnect; the outage has not been measured. Earlier undeployed orchestrator changes require its worker to reload too.
- On staging, verify health checks, session verify/logout, WebSocket permission and reconnect checks, mocked then separately approved voice smoke tests, both provider paths, and timeout/saturation behavior.
- After authorized deployment, monitor error and saturation rates, connection count, latency and logs with redaction. If smoke checks fail, restore the prior code and configuration and use the approved service restart procedure. Restore data only if a verified data change requires it.

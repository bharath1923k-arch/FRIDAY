# Spidy AI — Phase 2.2: Authentication, Runtime, and Recovery Security Audit Report

**Document Version:** 1.0.0  
**Audit Date:** 16 October 2026  
**Auditor:** Antigravity AI Security Pair Programmer  
**Project Path:** `D:\Voice Assisstant`  
**Runtime:** Python 3.13.14 (`.venv\Scripts\python.exe`)  
**Overall Decision Status:** **PASS WITH LIMITATIONS**

---

## 1. Executive Summary

Phase 2.1 reported 32 passing automated tests and successful SQLite integrity checks. In accordance with the Phase 2.2 mandate, this audit conducted a comprehensive, independent, read-only inspection of the authentication architecture, WebSocket protections, user/project memory isolation, database recovery evidence, and Android client security.

### Key Audit Findings:
1. **Automated Test Battery Validated:** All 32 reported tests across `test_security_phase1.py` (12), `test_memory_phase2.py` (8), and `test_phase2_1_runtime_integration.py` (12) were executed and confirmed to pass with **exit code 0**.
2. **Database Integrity Verified:** Both `friday_memory.db` and the baseline backup `friday_memory_backup_1792094112.db` pass `PRAGMA integrity_check` (`ok`) and `PRAGMA foreign_key_check` (`[]`). All 2,839 historical turns are preserved.
3. **Recovery Discrepancy Identified:** A genuine physical binary hash delta on `friday_memory.db` was identified and traced to a Phase 2.1 test mutation where 3 test rows were temporarily inserted and subsequently deleted.
4. **WebSocket CSWSH Vulnerability Discovered:** The `/ws` endpoint in `backend/raw_server.py` does not validate the `Origin` header, exposing the WebSocket to Cross-Site WebSocket Hijacking.
5. **Session Architecture Limitations:** Session tokens are not bound to tenant identities (`user_id`), no logout/revocation endpoint is exposed, and tokens are duplicated in `localStorage` and URL query parameters.

---

## 2. Validation of Reported Tests

The test battery was executed using:
```powershell
.venv\Scripts\python.exe -m pytest test_security_phase1.py test_memory_phase2.py test_phase2_1_runtime_integration.py -v
```

### Execution Metrics:
- **Total Tests Collected:** 32
- **Passed:** 32 (100%)
- **Failed:** 0
- **Skipped:** 0
- **Exit Code:** **0**
- **Wall Time:** 40.01 seconds

### Categorization & Assessment:

| Test Suite | Test Name | Classification | Validated Security Property |
| :--- | :--- | :--- | :--- |
| **Phase 1** | `test_no_hardcoded_jwt_secrets_in_repo` | Static Scan | Verifies zero hardcoded JWT tokens in source tree. |
| **Phase 1** | `test_microservices_bind_to_localhost_only` | Static Scan | Verifies microservice runner binds strictly to `127.0.0.1`. |
| **Phase 1** | `test_public_routes_accessible_without_auth` | Real App / TestClient | Verifies static assets and tunnel status don't require PIN. |
| **Phase 1** | `test_remote_api_access_blocked_without_pin` | Real App / TestClient | Verifies remote header simulation blocks `/api/*` with 401. |
| **Phase 1** | `test_remote_api_access_allowed_with_valid_pin` | Real App / TestClient | Verifies PIN via header and query parameter. |
| **Phase 1** | `test_tunnel_info_does_not_leak_pin_to_remote_caller` | Real App / TestClient | Verifies non-disclosure of `configured_pin` to remote IPs. |
| **Phase 1** | `test_android_trusted_origin_logic` | Unit Test | Verifies Android origin-matching logic. |
| **Phase 1** | `test_cors_rejects_untrusted_origins` | Real App / TestClient | Verifies CORS middleware rejects untrusted HTTP origins. |
| **Phase 1** | `test_auth_rate_limiting_lockout` | Real App / TestClient | Verifies 5 failed attempts lock out client IP with 429. |
| **Phase 1** | `test_ephemeral_pairing_token_lifecycle` | Real App / TestClient | Verifies single-use pairing token exchange and expiration. |
| **Phase 1** | `test_local_in_memory_qr_endpoint` | Real App / TestClient | Verifies QR code generation without network leaks. |
| **Phase 1** | `test_localhost_unauthenticated_api_blocked` | Real App / TestClient | Verifies sensitive endpoints block unauthenticated localhost. |
| **Phase 2** | `test_01_disposable_migration_and_integrity` | Disposable DB | Verifies schema migration, version 1, and pragmas. |
| **Phase 2** | `test_02_historical_data_preservation_and_null_ownership` | Disposable DB | Verifies 2,839 historical turns with `user_id IS NULL`. |
| **Phase 2** | `test_03_migration_idempotency` | Disposable DB | Verifies migration re-run creates no duplicates. |
| **Phase 2** | `test_04_cross_user_isolation` | Disposable DB | Verifies User B cannot read, search, update, or delete User A memories. |
| **Phase 2** | `test_05_project_scoping_and_cross_tenant_validation`| Disposable DB | Verifies cross-tenant project hijacking is blocked. |
| **Phase 2** | `test_06_confidence_hierarchy_and_outdated_exclusion`| Disposable DB | Verifies `OUTDATED` exclusion from active summaries. |
| **Phase 2** | `test_07_sensitive_credential_rejection` | Unit / Disposable DB | Verifies rejection of JWTs, API keys, PINs, and passwords. |
| **Phase 2** | `test_08_backward_compatibility` | Disposable DB | Verifies legacy methods work without regression. |
| **Phase 2.1**| `test_01_disposable_db_creation_and_integrity` | Disposable DB | Verifies fresh disposable clone and migration. |
| **Phase 2.1**| `test_02_memory_creation_and_persistence_across_restarts` | Disposable DB | Verifies disk persistence across service instantiations. |
| **Phase 2.1**| `test_03_cross_user_isolation_end_to_end` | Disposable DB | Verifies end-to-end multi-tenant isolation. |
| **Phase 2.1**| `test_04_project_scoping_and_cross_tenant_validation`| Disposable DB | Verifies project scoping and tenant validation. |
| **Phase 2.1**| `test_05_legacy_conversation_compatibility_and_null_isolation` | Disposable DB | Verifies non-master users receive 0 legacy turns. |
| **Phase 2.1**| `test_06_outdated_memory_correction_and_search_consistency` | Disposable DB | Verifies outdated memories excluded from FTS and LIKE searches. |
| **Phase 2.1**| `test_07_fts5_trigger_consistency_after_mutations`| Disposable DB | Verifies SQLite virtual table sync on inserts, updates, deletes. |
| **Phase 2.1**| `test_08_sensitive_credential_storage_rejection` | Unit / Disposable DB | Verifies secret patterns rejected. |
| **Phase 2.1**| `test_09_websocket_authentication_enforcement` | Mocked App | Verifies unauthenticated `/ws` rejected with 4003, valid session accepted. |
| **Phase 2.1**| `test_10_auth_rate_limiting_on_all_failures` | Real App / TestClient | Verifies rate limiter triggers on bad PIN and missing credentials. |
| **Phase 2.1**| `test_11_memory_agent_ipc_tool_dispatch` | Mocked Microservice | Verifies Port 8003 handles normalized memory tools via IPC. |
| **Phase 2.1**| `test_12_safe_handling_of_database_failures` | Disposable DB | Verifies foreign keys, bad labels, and missing users raise clean errors. |

---

## 3. Browser & WebSocket Authentication Audit

### A. Session & Pairing Token Lifecycle
- **Session Creation:** `SessionManager.create_session(ttl_seconds=86400)` generates cryptographically random 24-byte hex tokens (`secrets.token_hex(24)`). Validated against in-memory dictionary.
- **Pairing Tokens:** Ephemeral pairing tokens (`secrets.token_urlsafe(16)`) have a 10-minute TTL (`ttl_seconds=600`). Single-use is strictly enforced by burning the token (`info["used"] = True; self._pairing_tokens.pop(token, None)`) during exchange in `exchange_pairing_token()`. Replay attempts fail with HTTP 401.
- **Session Revocation & Logout (GAP):** `SessionManager.revoke_session()` is defined on line 289, but **no HTTP endpoint (`/api/auth/logout`) exists** and no UI control triggers it. Once created, a session cannot be revoked prior to TTL expiry.

### B. Cookie & Transport Security
- **Cookie Attributes:** `create_auth_session` and `exchange_pair_token` issue the `spidy_session` cookie with `HttpOnly=True`, `SameSite="Lax"`, `Max-Age=86400`, and `Secure=is_remote`.
- **Token Exposure in URL Query String (GAP):** In `frontend/main.js` (line 612), WebSocket connections append `&session=${encodeURIComponent(sessionToken)}` in the URL. This leaks session tokens in reverse-proxy access logs (e.g. Cloudflare tunnel logs), browser history, and diagnostic logs.
- **Token Duplication in LocalStorage (GAP):** `main.js` stores the session token in `localStorage.setItem("spidy_session", ...)` even though an `HttpOnly` cookie is set. This undermines the XSS mitigation of `HttpOnly`.

### C. WebSocket Origin Validation & CSWSH (VULNERABILITY)
- **Vulnerability:** In `backend/raw_server.py`, the `@app.websocket("/ws")` handler evaluates `client_ip`, `auth_limiter`, and credentials, but **does not inspect or validate the `Origin` header**.
- **Root Cause:** Starlette's `CORSMiddleware` applies only to HTTP requests (`scope["type"] == "http"`). WebSocket connections (`scope["type"] == "websocket"`) bypass CORS middleware entirely.
- **Risk:** An attacker-controlled website visited by an authenticated user could initiate a WebSocket handshake (`new WebSocket("wss://<spidy-host>/ws")`). Because browsers send `SameSite=Lax` cookies on top-level or same-site requests, this creates a Cross-Site WebSocket Hijacking (CSWSH) attack surface.

### D. Rate Limiting & Proxy Security
- **Rate Limiting:** `AuthRateLimiter` enforces a sliding window (5 failed attempts within 60s triggers a 600s lockout). Lockouts return HTTP 429 (`RATE_LIMITED`).
- **Unconditional Recording:** Verified that missing PINs, bad session tokens, and invalid pairing tokens all trigger `auth_limiter.record_failure()`.
- **Proxy Header Spoofing:** `get_trusted_client_ip()` only trusts `cf-connecting-ip` if the immediate TCP peer is loopback and the `Host` header belongs to Cloudflare. Furthermore, `is_remote_request()` marks any request with `cf-connecting-ip` or `cf-ray` as remote, preventing header-based authentication bypass.

---

## 4. User and Project Memory Isolation Audit

### A. Authorization & Scope Verification
Every normalized memory function was traced through `backend/memory_service.py`:

```
create_memory(user_id, ...)       -> Validates user exists in `users`, project belongs to user.
get_memory(memory_id, user_id)   -> SQL: WHERE memory_id = ? AND user_id = ? AND is_deleted = 0
update_memory(memory_id, user_id)-> SQL: WHERE memory_id = ? AND user_id = ?
delete_memory(memory_id, user_id)-> SQL: WHERE memory_id = ? AND user_id = ?
mark_memory_outdated(id, user_id)-> SQL: WHERE memory_id = ? AND user_id = ?
list_memories(user_id, ...)      -> SQL: WHERE user_id = ? AND is_deleted = 0
search_memories(q, user_id, ...) -> SQL: WHERE memories_fts MATCH ? AND m.user_id = ?
```

- **Query-Level Enforcement:** Authorization is enforced directly in SQL clauses (`WHERE user_id = ?`). No sensitive records are fetched and then filtered in Python memory.
- **SQL Injection Prevention:** All queries use parameterized queries (`?`). FTS query inputs are tokenized via `re.findall(r"\w+", q)`.
- **Cross-Tenant Project Validation:** Verified that User B attempting to bind a memory to User A's project raises `ValueError("does not belong to user")`.

### B. Legacy Record Null-Ownership Boundary
- Historical conversation rows have `user_id IS NULL` and `project_id IS NULL`.
- `get_recent_turns()` and `search_conversation_deep()` enforce that unassigned turns are accessible only to `usr_master` or when `include_legacy=True` is explicitly passed. Arbitrary users querying conversation history receive strictly 0 unassigned turns.

### C. Multi-Tenancy Limitation in Live WebSocket (GAP)
- In `backend/raw_server.py`, incoming transcript turns from Gemini Live and user voice input call:
  ```python
  memory.add_turn("user", it.text)
  memory.add_turn("friday", ot.text)
  ```
  `user_id` is omitted! All voice turns during live WebSocket sessions are recorded with `user_id = NULL`.
- Furthermore, `SessionManager` does not associate session tokens with a `user_id`. The application does not currently track which user account is active during a live voice connection.

---

## 5. Database Recovery & Hash Discrepancy Evidence

Inspection performed using read-only connections (`file:<path>?mode=ro`):

### Database Metrics Comparison:

| Parameter | Baseline Backup (`friday_memory_backup_1792094112.db`) | Live Database (`friday_memory.db`) |
| :--- | :--- | :--- |
| **Current SHA-256** | `8b5d29a40586715e01c33f56976a7206f4b57b5aa2aa78b6fc37e3d81da2fab8` | `9a58b80f2ee31af46b9b091b291eede3d732a5675b2159621f7594a76818d9f6` |
| **Recorded Pre-2.1 Hash** | `8b5d29a40586715e01c33f56976a7206f4b57b5aa2aa78b6fc37e3d81da2fab8` | `e1f1b8d7e875b9a4dced84886679e247d434c04c002083da431fcd4724b5515e` |
| **Hash Match** | **MATCHES EXACTLY (100% Unchanged)** | **DIFFERS (See Detailed Analysis Below)** |
| **`PRAGMA user_version`** | `0` (Unmigrated legacy snapshot) | `1` (Phase 2 Normalized) |
| **`PRAGMA integrity_check`** | `ok` | `ok` |
| **`PRAGMA foreign_key_check`**| `[]` (0 errors) | `[]` (0 errors) |
| **`conversation_history`** | 2,839 rows | 2,839 rows (`user_id IS NULL`) |
| **`user_preferences`** | 9 rows | 9 rows |
| **`conversation_history_fts`**| 2,839 rows | 2,839 rows |
| **`memories`** | Table not present | 9 rows (`usr_master` mirrored preferences) |
| **`memories_fts`** | Table not present | 9 rows |

### Root Cause Analysis of Live DB Hash Delta:
1. **The Pre-Phase-2.1 Baseline:** Recorded in session logs as `e1f1b8d7e875b9a4dced84886679e247d434c04c002083da431fcd4724b5515e`.
2. **The Cause of Change:** During the initial Phase 2.1 test run, `test_11_memory_agent_ipc_tool_dispatch` executed `client = TestClient(memory_agent_app)`. Because `memory_agent.py` held a global reference to `memory = SQLiteMemoryService()` defaulting to `friday_memory.db`, the test inserted 3 rows (`test_agent_key`).
3. **The Remediation:** The 3 test rows were immediately removed via `DELETE FROM memories WHERE key = 'test_agent_key'`, restoring all logical table counts to their exact baseline (9 memories, 2,839 turns, 9 preferences).
4. **Physical Effect:** In SQLite, an insert followed by a delete modifies internal B-tree page pointers, transaction change counters, and freelists. Consequently, the physical file checksum shifted to `9a58b80f2ee31af46b9b091b291eede3d732a5675b2159621f7594a76818d9f6`.
5. **Backup Integrity:** The baseline backup (`friday_memory_backup_1792094112.db`) was completely untouched and retains its original hash.

---

## 6. Android Compatibility Audit

Inspected `android_app/app/src/main/AndroidManifest.xml`, `network_security_config.xml`, and `MainActivity.kt`:

1. **Cleartext Restrictions:** `network_security_config.xml` enforces `<base-config cleartextTrafficPermitted="false">`. Cleartext HTTP is permitted exclusively on loopback and private LAN addresses (`localhost`, `127.0.0.1`, `192.168.1.8`, `10.0.2.2`). External traffic (including `trycloudflare.com`) requires HTTPS/WSS.
2. **WebRTC Device Permissions:** `MainActivity.kt` implements `WebChromeClient.onPermissionRequest` with strict origin verification (`isTrustedOrigin()`). Untrusted origins are denied microphone and camera access. Origins ending with `trycloudflare.com` require HTTPS.
3. **Credential Handling in Android:** `MainActivity.kt` stores only the server URL (`KEY_SERVER_URL`) in `SharedPreferences`. Authentication is handed off to the WebView via QR-code ephemeral pairing tokens.
4. **Security Setting Limitation (LOW):** `MainActivity.kt` line 102 sets `s.allowFileAccess = true`. In modern Android (API 29+), `allowFileAccess` should be `false` to prevent local file schema attacks from WebViews.

---

## 7. Vulnerabilities & Limitations Matrix

| ID | Finding | Severity | Component | Risk Description |
| :--- | :--- | :---: | :--- | :--- |
| **SEC-01** | Missing WebSocket Origin Validation | **HIGH** | `backend/raw_server.py` | `/ws` does not validate `Origin` header, creating CSWSH vulnerability. |
| **SEC-02** | Missing Session Revocation Endpoint | **MEDIUM** | `backend/raw_server.py` | No logout route exists to revoke active session tokens before expiry. |
| **SEC-03** | Token Transmission in WebSocket URL | **MEDIUM** | `frontend/main.js` | `&session=<token>` in WS query string exposes tokens in proxy/server logs. |
| **SEC-04** | Live Voice Sessions Unbound to Users | **MEDIUM** | `backend/raw_server.py` | WS voice turns logged with `user_id = NULL`; sessions lack user identity. |
| **SEC-05** | Local Unauthenticated Microservice IPC | **LOW** | `backend/memory_agent.py` | Port 8003 relies solely on 127.0.0.1 bind without internal shared secret. |
| **SEC-06** | Android `allowFileAccess = true` | **LOW** | `android_app/MainActivity.kt` | Permits local file access in WebView; should be disabled. |

---

## 8. Recommended Minimal Remediations (For Approval)

*In accordance with audit rules, no code changes have been implemented during this audit. The following minimal fixes are recommended for user approval:*

### Remediation for SEC-01 (CSWSH Protection):
In `backend/raw_server.py` at line 1010 (`@app.websocket("/ws")`):
```python
origin = websocket.headers.get("origin")
if origin and not re.match(ALLOWED_ORIGIN_REGEX, origin):
    log.warning("Rejecting WebSocket from untrusted origin: %s", origin)
    await websocket.close(code=4003, reason="Untrusted Origin")
    return
```

### Remediation for SEC-02 (Session Revocation):
Add a `POST /api/auth/logout` endpoint in `backend/raw_server.py`:
```python
@app.post("/api/auth/logout")
async def logout(request: Request):
    session_token, _ = extract_credentials(request)
    if session_token:
        session_mgr.revoke_session(session_token)
    resp = Response(content=json.dumps({"success": True}), media_type="application/json")
    resp.delete_cookie("spidy_session")
    return resp
```

### Remediation for SEC-03 (Token URL Exposure):
In `frontend/main.js`, remove `&session=` from the WebSocket URL when the `spidy_session` cookie is already present and handled by the browser.

### Remediation for SEC-04 (Tenant Voice Session Binding):
Bind `user_id` into `session_mgr.create_session(user_id=...)` and pass `user_id` to `memory.add_turn()` during WebSocket audio/text turns.

---

## 9. Final Decision Status

### **PASS WITH LIMITATIONS**

**Rationale:**  
The memory engine, user isolation, project scoping, rate limiting, and database schema integrity are solidly implemented and verified by 32 passing tests. However, production deployment should not proceed until the high-severity WebSocket Origin validation (CSWSH) and session lifecycle gaps (revocation, query parameter token leakage) are addressed.

# Implementation Plan - Deep System Typing Anywhere with Mandatory User Concern (Consent Gate)

Friday currently possesses live screen vision streaming, audio conversation, window controls, and terminal execution, but lacks a generalized vision-grounded OS typing automation that can target any application, text box, or screen coordinate. Per the user's explicit mandate:
> *"give the deep system access to type anywhere but with my concern only so accordingly to that implement it"*

This feature introduces **deep system-level OS typing access** while enforcing a **strict, non-bypassable User Concern & Confirmation Gate** so Friday *never* types into the user's system without explicit authorization.

---

## User Review Required

> [!IMPORTANT]
> **Strict User Concern & Consent Guarantee**: 
> Typing anywhere in the OS is treated as a high-privilege action. Every typing request must first be staged, validated against destructive commands, and presented to the user (via voice preview and interactive UI authorization banner) with a 60-second time-to-live (TTL). Keystrokes are physically dispatched **only** after explicit confirmation.

---

## Proposed Architecture & Workflow

```mermaid
sequenceDiagram
    autonumber
    actor User as Bharath (User)
    participant Friday as Friday / Gemini Live
    participant Service as SystemInputService (backend)
    participant Vision as Vision Grounding (Gemini/PyAutoGUI)
    participant OS as Windows OS (PyAutoGUI / Win32)

    User->>Friday: "Type my email in the login box" or "Type this in Notepad"
    Friday->>Service: type_anywhere_with_confirmation(text, target, user_confirmed=False)
    opt Target via Vision Mode
        Service->>Vision: Locate target coordinates on screen
        Vision-->>Service: Return (x, y) coordinates
    end
    Service->>Service: Validate safety + Generate action_id (TTL: 60s)
    Service-->>Friday: PENDING_USER_CONFIRMATION (action_id, target, preview)
    Friday->>User: "I'm ready to type '[preview]' into [target]. Should I proceed?"
    alt User Confirms ("Yes, proceed" or clicks HUD Authorize)
        User->>Friday: "Yes, go ahead"
        Friday->>Service: confirm_system_typing(action_id)
        Service->>OS: Focus window -> Click target coords -> Type text -> Press key
        OS-->>Service: Success
        Service-->>Friday: TYPING_COMPLETED (audit logged)
        Friday->>User: "Done bro! Successfully typed into [target]."
    else User Rejects ("Cancel" or "No")
        User->>Friday: "No, cancel"
        Friday->>Service: cancel_system_typing(action_id)
        Service-->>Friday: ACTION_CANCELLED
        Friday->>User: "Cancelled. I won't type anything."
    end
```

---

## Proposed Changes

### 1. New Module: `backend/system_input_service.py`
- Implements `SystemInputService` singleton with thread-safe staging:
  - `stage_typing_action`: Validates text safety using `security_config.py`, detects or resolves screen coordinates via vision grounding or window focus, generates a cryptographically secure `action_id`, and stores it with a 60s TTL.
  - `execute_typing_action`: Validates user consent, focuses the target window (if specified), moves/clicks cursor at coordinates (if targeted), and executes typing:
    - Human-like typing (`pyautogui.typewrite`) for short text.
    - Clipboard injection (`pyperclip.copy` + `ctrl+v`) for multiline code, special symbols, or non-ASCII characters to preserve fidelity.
    - Optional post-typing key dispatch (e.g. `'enter'`, `'tab'`).
  - `locate_target_via_vision`: Uses full desktop screenshots (`backend/vision_service.py`) and Gemini multimodal grounding to locate UI elements (e.g. "search bar", "address bar", "editor") into normalized coordinates scaled to screen resolution.
  - Audit Logging: Writes each confirmed action to `backend/data/typing_audit.log`.

### 2. Tools Integration: `backend/tools.py`
- Add 3 new tool definitions:
  - `type_anywhere_with_confirmation`: Main tool called by Friday when asked to type anywhere. Supports `text`, `target_app`, `target_description`, `x`, `y`, `press_key_after`, `typing_speed`, and `user_confirmed`.
  - `confirm_system_typing`: Confirmation tool called when the user says "confirm", "proceed", "yes", or gives an action ID.
  - `cancel_system_typing`: Discards pending staged action when user declines.
- Wire handlers into `dispatch_tool()`.

### 3. Server Endpoints & WebSocket Integration: `backend/raw_server.py`
- Add REST endpoints:
  - `POST /api/automation/typing/confirm`: 1-click confirmation endpoint for frontend HUD.
  - `POST /api/automation/typing/cancel`: 1-click decline endpoint.
  - `GET /api/automation/typing/pending`: Inspect active staged typing actions.
- Broadcast `typing_confirmation_request` WebSocket events to notify the frontend HUD whenever an action is staged.

### 4. Persona Directive: `backend/persona.py`
- Add explicit capability instructions explaining:
  - Friday can type anywhere in the OS (via Vision Mode, active window focus, or cursor location).
  - Friday **MUST ALWAYS** ask the user for confirmation first before executing typing, honoring the user's explicit concern and safety mandate.

---

## Verification Plan

### Automated Unit & Integration Tests
Create `tests/test_system_input_service.py`:
1. **Safety Gating & Staging**: Verify that calling `stage_typing_action` returns `PENDING_USER_CONFIRMATION` without triggering any OS keystrokes.
2. **TTL Expiration**: Verify that staged actions expire after the timeout and cannot be executed without re-authorization.
3. **Destructive Command Blocking**: Verify that attempts to type destructive shell commands (e.g. `rmdir /s /q`, `format`) are blocked by security checks unless specifically authorized.
4. **Execution on Confirmation**: Verify that confirming a valid `action_id` triggers the execution pipeline and records an audit log.
5. **Rejection / Cancellation**: Verify that cancelling an `action_id` immediately clears the staged state.
6. **Tool Dispatch**: Verify that `backend/tools.py` dispatches `type_anywhere_with_confirmation`, `confirm_system_typing`, and `cancel_system_typing` properly.

Run verification:
```powershell
.venv\Scripts\pytest tests/test_system_input_service.py -v
```

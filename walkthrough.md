# Friday Automation & Anti-Hallucination Fix Walkthrough

## Summary of Analysis & Root Cause Identification

During live voice interaction with Friday, requests such as **"new tab open"**, **"YouTube open karke YouTube search"**, and **"First YouTube open"** failed to execute visibly on the display. Friday repeatedly claimed that the actions were completed or open in the background, while the screen remained unchanged.

Our forensic investigation uncovered five interconnected root causes:

### 1. Missing Tool Declaration (`open_new_tab`)
- `open_new_tab` was imported in `backend/tools.py` from `backend.web_controller`, but was **never registered** in `TOOL_DECLARATIONS` or in `dispatch_tool`.
- When the user requested "new tab open", Gemini Live had no matching function to call and fell back to conversational acknowledgement without execution.

### 2. Over-Constrained Parameter Schema (`open_youtube_search`)
- In `TOOL_DECLARATIONS`, `open_youtube_search` had `required: ["query"]`.
- When the user issued two-stage commands ("First open YouTube, then I'll tell you what to search"), no query was provided yet.
- Because `query` was marked required, Gemini Live refused to call the tool and kept asking the user what to search, while prematurely claiming it had already opened YouTube.

### 3. Application Discovery & Broken URI Protocol (`app_finder.py`)
- Web apps like "youtube", "gmail", "github", "chatgpt", and "browser" were not mapped as web apps.
- When `launch_application("youtube")` was invoked, it fell through to `os.startfile("youtube:")`.
- In Windows 11, invoking an unregistered protocol scheme triggered `openwith.exe` ("Pick an app") and launched the Microsoft Store, while falsely returning success `(True, "Successfully opened youtube.")`.

### 4. Window Focus Inversion & Win32 Foreground Lock (`system_service.py`)
- `focus_window_by_keywords` in `system_service.py` searched for "chrome" or "browser". Because Friday's HUD itself was running in Chrome/Edge, it matched Friday's own window (`http://127.0.0.1:8000 is sharing your screen`) and focused Friday instead of the newly opened tab/browser!
- Furthermore, `system_service.py` was using standard `SetForegroundWindow` without the Win32 `AllowSetForegroundWindow` and `AttachThreadInput` workarounds, causing Windows 10/11 to reject foreground activation from background Python threads.
- `open_website` in `system_service.py` did not invoke window focusing at all.

### 5. Persona Prompting & Vision-Grounding Gap (`persona.py`)
- Friday lacked explicit anti-hallucination guardrails forbidding verbal claims of completion without a corresponding function call.
- Friday lacked instructions on how to handle two-stage commands (open immediately with `query=""`, bring to front, then ask for search).
- Friday lacked Live Screen Vision grounding to acknowledge screen reality rather than rationalizing that an app was running in the background.

---

## Changes Implemented

### 1. `backend/tools.py` & `genai_sdk/tools.py`
- **Added `open_new_tab`**:
  - Registered in `TOOL_DECLARATIONS` with optional `url` parameter (defaults to `https://www.google.com`).
  - Added trigger phrases in English and Tamil: `'open a new tab', 'open tab', 'new tab', 'new tab open', 'புது டேப் ஓபன் பண்ணு'`.
  - Added execution handler in `dispatch_tool`.
- **Made `open_youtube_search` Query Optional**:
  - Removed `required: ["query"]` so the model can invoke it immediately with `query=""` when user asks to open YouTube.
  - Updated documentation with Tamil and English triggers (`'open YouTube', 'go to YouTube', 'YouTube open', 'யூடியூப் ஓபன் பண்ணு'`).

### 2. `backend/app_finder.py`
- **Added `WEB_APPS` dictionary**:
  - Mapped `"youtube"`, `"yt"`, `"gmail"`, `"google"`, `"github"`, `"chatgpt"`, `"netflix"`, `"linkedin"`, `"twitter"`, `"x"`, `"reddit"`, `"instagram"`, `"facebook"`, and `"browser"` to their official URLs.
  - Handled in Step 0 before searching executable files.
- **Added Registry URI Scheme Validation (`is_registered_uri_scheme`)**:
  - Verifies that a URI protocol exists in Windows Registry (`HKCR\{scheme}\URL Protocol` or `shell\open\command`) before attempting `os.startfile(f"{clean_name}:")`.
  - Eliminates "Pick an app" (`openwith.exe`) and Microsoft Store popups.
- **Hardened Shell Fallback**:
  - Only attempts `os.startfile` if the file exists on disk.

### 3. `backend/web_controller.py`
- **Updated `open_youtube_search`**:
  - If `query` is empty, opens `https://www.youtube.com`, returns `"Opened YouTube in browser."`, and passes `["youtube", "chrome", "msedge", "firefox", "brave", "browser"]` to foreground focus.
- **Updated `open_new_tab`**:
  - Targets default or requested URL and passes `["new tab", "google", "chrome", "msedge", "firefox", "brave", "browser"]` to focus.
- **Updated `open_google_search`**:
  - Handles empty queries and passes appropriate focus keywords.

### 4. `backend/system_service.py`
- **Overhauled `focus_window_by_keywords`**:
  - **HUD Exclusion**: Excludes Friday's own windows (`127.0.0.1:8000`, `localhost:8000`, `sharing your screen`, `spider-suit`, `spidy master key`) unless Friday is explicitly requested.
  - **Match Scoring**: Title match (`score += 20`) prioritized over generic process match (`score += 5`).
  - **Win32 Foreground Unlock**: Uses `AllowSetForegroundWindow(-1)`, `AttachThreadInput` across foreground thread and target thread, `ShowWindow(SW_RESTORE)`, and `BringWindowToTop` + `SetForegroundWindow` with `ALT` key tap fallback.
- **Updated `open_website`**:
  - Uses `_open_url_and_focus` so opened websites are immediately brought to the front.

### 5. `backend/raw_server.py` & `genai_sdk/raw_server.py`
- Explicitly mapped `"open_new_tab"`, `"open_youtube_search"`, `"open_google_search"`, `"open_website"`, and `"open_app"` to `DEFAULT_AUTOMATION_AGENT_URL` (Port 8001).
- Added real-time tool invocation logging: `log.info("🛠️ [Gemini Live Tool Call]: '%s' with args: %s", fc.name, f_args)`.

### 6. `backend/persona.py`
- Added **STRICT ANTI-HALLUCINATION & ACTION-FIRST EXECUTION MANDATE**:
  - Mandates immediate tool invocation upon any action request.
  - Strictly forbids claiming an action is done ("இதோ ஓபன் பண்ணிட்டேன்", "It is open in the background") without executing the tool.
  - Specifies two-stage commands: Open YouTube immediately (`query=""`), bring to front, then ask what to search.
  - Screen Vision Grounding: When Bharath mentions the screen is unchanged or YouTube is not visible, immediately trigger the tool and bring it to the foreground rather than arguing or excusing.

---

## Verification & Test Results

### Automated Test Suite
Created and executed `tests/test_automation_browser_tasks.py`:

```
tests/test_automation_browser_tasks.py::test_tool_declarations_schema PASSED [ 14%]
tests/test_automation_browser_tasks.py::test_dispatch_open_new_tab PASSED [ 28%]
tests/test_automation_browser_tasks.py::test_dispatch_open_youtube_empty_and_query PASSED [ 42%]
tests/test_automation_browser_tasks.py::test_dispatch_open_website PASSED [ 57%]
tests/test_automation_browser_tasks.py::test_app_finder_web_apps PASSED  [ 71%]
tests/test_automation_browser_tasks.py::test_app_finder_non_existent_safety PASSED [ 85%]
tests/test_automation_browser_tasks.py::test_persona_anti_hallucination_and_screen_grounding PASSED [100%]

============================== 7 passed in 7.90s ==============================
```

Existing test suites verified:
- `tests/test_trading_and_persona.py`: 5/5 passed.
- `tests/test_system_input_service.py`: 9/9 passed.
- `tests/test_diagnostics.py`: 3/3 passed.
- Total: **24 automated tests passed with 0 failures**.

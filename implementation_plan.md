# Implementation Plan - OS Cursoring, In-Depth Clicking, Scrolling & Windows Search Automation

The user requested:
> *"Can you add the typing automation and the cursoring automation? I need to scroll down like that. And in-depth clicking option also, I need in-depth clicking option. That means when I ask to move to the specific movie folder or something in the app, that will automatically click and move to that part like that. Also, when I say something like open search like that in the Windows or something, it should be open. I need this automation. How can we implement it?"*

This plan outlines the architecture, implementation, and verification for full OS GUI automation in Friday.

---

## 🏛️ Architecture Overview

```
                        User Spoken Command / Text Query
                                      │
            ┌─────────────────────────┴─────────────────────────┐
            ▼                                                   ▼
   [Fast Command Lexer]                                [Gemini Live / Tool Call]
   (0ms instant dispatch:                               (Full-Duplex Reasoner)
    "scroll down", "open search")                               │
            │                                                   │
            └─────────────────────────┬─────────────────────────┘
                                      ▼
                        [backend/tools.py Dispatcher]
                                      │
                                      ▼
                   [backend/system_input_service.py]
          ┌───────────────────────────┼───────────────────────────┐
          ▼                           ▼                           ▼
[Vision Grounding]            [OS Cursor & Click]         [System Windows & Shell]
• Capture screen frame        • move_cursor(x, y)         • open_windows_search(query)
• Gemini Multimodal detect    • click_target(single/      • open_or_focus_folder(name)
  normalized [x, y] coords      double/right)             • scroll_screen(up/down)
• Translate to pixel coords   • type_anywhere             • pyautogui / Win32 Shell
```

---

## 🛠️ Modules to Implement & Update

### 1. `backend/system_input_service.py`
Add comprehensive OS automation methods:
1. **API Key Fix**: Update `locate_target_via_vision()` to use `os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")` so Gemini 2.5 Flash vision grounding works seamlessly.
2. **`move_cursor(target_description=None, x=None, y=None, smooth=True)`**:
   - Moves mouse cursor smoothly (`pyautogui.moveTo(x, y, duration=0.25)`).
   - If `target_description` is provided, locates it on screen via Vision Mode grounding first.
3. **`click_target(target_description=None, click_type='single', x=None, y=None, target_app=None, smooth=True)`**:
   - Supports `single`, `double`, and `right` clicks (`pyautogui.click`, `pyautogui.doubleClick`, `pyautogui.rightClick`).
   - If `target_app` is specified, focuses the app window first.
   - If `target_description` is given (e.g. *"movies folder"*, *"submit button"*, *"play icon"*), visually grounds the item on screen and clicks/double-clicks it to enter/open.
4. **`scroll_screen(direction='down', amount=5, x=None, y=None)`**:
   - Smoothly scrolls up/down/left/right (`pyautogui.scroll()`).
   - Can optionally hover over a target window or coordinate before scrolling.
5. **`open_windows_search(query=None, press_enter=False)`**:
   - Triggers native Windows Search (`Win + S`).
   - If `query` is provided, types the search query into the search bar.
   - If `press_enter=True`, launches the best matching application or file.
6. **`open_or_focus_folder(folder_name_or_path: str)`**:
   - Resolves folder names like *"movies"*, *"videos"*, *"downloads"*, *"documents"* or custom paths, opens in Windows Explorer, and focuses it.

### 2. `backend/tools.py`
Expose the new tools to Friday's LLM tool registry:
- `move_cursor`: Move cursor to coordinate or visual element.
- `click_target`: Perform single, double, or right click on visual targets or coordinates.
- `scroll_screen`: Scroll up or down by a given amount.
- `open_windows_search`: Open Windows search and optionally query.
- `open_or_focus_folder`: Open or navigate to specific folders (e.g. Movies, Downloads).

### 3. `backend/fast_command_lexer.py`
Add 0ms instant regex patterns for common voice requests:
- *"scroll down"*, *"scroll up"*, *"page down"*, *"page up"*
- *"open search"*, *"open windows search"*, *"search in windows for [app]"*

### 4. `backend/persona.py`
Update Friday's instructions with the new cursoring, clicking, scrolling, and Windows search capabilities.

---

## 🧪 Verification Plan

1. **Automated Unit & Integration Tests**:
   - Extend `tests/test_system_input_service.py` to cover:
     - `test_move_cursor_coordinates_and_vision`
     - `test_click_target_single_double_right`
     - `test_scroll_screen_up_and_down`
     - `test_open_windows_search_and_query`
     - `test_open_or_focus_folder`
     - `test_tool_dispatch_cursoring_and_scrolling`
2. **Execute Pytest**:
   - Run `pytest tests/test_system_input_service.py -v` until all tests pass with exit code 0.

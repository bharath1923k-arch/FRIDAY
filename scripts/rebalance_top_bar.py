import os
import sys
import re

sys.stdout.reconfigure(encoding="utf-8")

def rebalance_top_bar():
    html_path = os.path.join("frontend", "index.html")
    with open(html_path, "r", encoding="utf-8") as f:
        html = f.read()

    # 1. Locate the header tag
    header_start = html.find('<header class="chrome">')
    header_end = html.find('</header>', header_start)
    if header_start == -1 or header_end == -1:
        print("ERROR: Could not find <header class='chrome'>")
        return

    old_header = html[header_start:header_end + 9]

    # Construct the perfectly balanced, symmetrical 3-zone header:
    # Zone 1 (Left Wing): Identity & Hardware Telemetry (Brand, Master Bharath, Divider, Volume, Brightness)
    # Zone 2 (Center Hub): Core Dual AI Comms (ENGINE selector + COMMS selector) - Exactly 50% dead center
    # Zone 3 (Right Wing): Action Suite & Status (Wake Word, Vision, Affect/Emotion, Agents Dropdown, Online)
    new_header = """<header class="chrome">
    <!-- Zone 1: Left Wing (Identity & Hardware Telemetry) -->
    <div class="chrome-left">
      <div class="chrome-brand">
        <svg class="brand-spider-icon" width="22" height="22" viewBox="0 0 24 24" fill="currentColor">
          <path d="M12 2C10.5 5 8 7 4 7v3c4 0 6 2 6.5 6H8v2h3v4h2v-4h3v-2h-2.5C14 12 16 10 20 10V7c-4 0-6.5-2-8-5z"/>
        </svg>
        <div class="brand-text-group">
          <span class="brand-title">SPIDER-SUIT OS</span>
          <span class="brand-version">v3.0</span>
        </div>
      </div>

      <button id="toggle-biometric-cam" class="top-nav-btn biometric-btn" title="Biometric Face and Voice Authentication (Master Bharath vs Guest Detection)">
        <span id="bio-status-icon" class="btn-icon">🟢</span>
        <span id="bio-status-label" style="font-weight: 700; font-size: 11px;">MASTER: BHARATH</span>
      </button>

      <div class="hud-divider"></div>

      <!-- Telemetry Cluster -->
      <div class="hud-corner-group">
        <div id="volume-badge" class="hud-pill volume-pill" title="Click or Drag to set volume • Click - / + buttons • Scroll wheel • Click speaker icon to mute">
          <svg id="vol-icon-btn" class="hud-icon vol-icon" viewBox="0 0 24 24" title="Toggle Mute">
            <path d="M3 9v6h4l5 5V4L7 9H3zm13.5 3c0-1.77-1.02-3.29-2.5-4.03v8.05c1.48-.73 2.5-2.25 2.5-4.02z"/>
          </svg>
          <button id="vol-down-btn" class="hud-step-btn" title="Decrease Volume (-10%)" type="button">−</button>
          <span id="vol-bar-wrap" class="hud-val-bar-wrap interactive-vol" title="Click or drag to adjust volume"><span id="vol-bar-fill" class="hud-bar-fill vol-fill" style="width: 100%;"></span></span>
          <button id="vol-up-btn" class="hud-step-btn" title="Increase Volume (+10%)" type="button">+</button>
          <span id="vol-text" class="hud-val-text">80%</span>
        </div>

        <div id="brightness-badge" class="hud-pill bright-pill" title="Click or Drag to set brightness • Click - / + buttons • Scroll wheel to adjust">
          <svg id="bright-icon-btn" class="hud-icon bright-icon" viewBox="0 0 24 24" title="Toggle Max Brightness / Restore" style="cursor: pointer;">
            <circle cx="12" cy="12" r="4"/>
            <path d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32l1.41 1.41M2 12h2m16 0h2M4.93 19.07l1.41-1.41m11.32-11.32l1.41-1.41" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
          </svg>
          <button id="bright-down-btn" class="hud-step-btn" title="Decrease Brightness (-10%)" type="button">−</button>
          <span id="bright-bar-wrap" class="hud-val-bar-wrap interactive-bright" title="Click or drag to adjust brightness"><span id="bright-bar-fill" class="hud-bar-fill bright-fill" style="width: 50%;"></span></span>
          <button id="bright-up-btn" class="hud-step-btn" title="Increase Brightness (+10%)" type="button">+</button>
          <span id="bright-text" class="hud-val-text">50%</span>
        </div>
      </div>
    </div>

    <!-- Zone 2: Center Controls (AI Engine & Comms Language - Dead Center) -->
    <div class="chrome-center">
      <div class="lang-selector-wrapper">
        <label for="engine-select" class="lang-label">🧠 ENGINE</label>
        <select id="engine-select" class="lang-select">
          <option value="gemini">⚡ Gemini Live (Cloud Multimodal)</option>
          <option value="ollama" selected>🔒 FRIDAY Local (RTX 5060)</option>
        </select>
      </div>

      <div class="lang-selector-wrapper">
        <label for="lang-select" class="lang-label">🌐 COMMS</label>
        <select id="lang-select" class="lang-select">
          <option value="auto" selected>🌐 Auto (Tamil/EN)</option>
          <option value="en-US">🇺🇸 EN-US</option>
          <option value="en-GB">🇬🇧 EN-UK</option>
          <option value="en-IN">🇮🇳 EN-IN</option>
          <option value="ta-IN">🇮🇳 Tamil</option>
          <option value="hi-IN">🇮🇳 Hindi</option>
          <option value="te-IN">🇮🇳 Telugu</option>
          <option value="es-ES">🇪🇸 Spanish</option>
          <option value="fr-FR">🇫🇷 French</option>
          <option value="de-DE">🇩🇪 German</option>
          <option value="ja-JP">🇯🇵 Japanese</option>
          <option value="pt-BR">🇧🇷 Portuguese</option>
          <option value="zh-CN">🇨🇳 Chinese</option>
        </select>
      </div>
    </div>

    <!-- Zone 3: Right Wing (Action Suite & Live Status Badge) -->
    <div class="chrome-right">
      <div class="action-btn-cluster">
        <button id="toggle-wake-word" class="top-nav-btn wake-btn" title="Toggle background Wake Word detection ('Hey Friday', 'Hey Karen')">
          <span class="btn-icon">🎙️</span>
          <span>WAKE: OFF</span>
        </button>

        <button id="toggle-vision-stream" class="top-nav-btn vision-btn" title="Toggle Real-Time Screen Vision Stream for Gemini Live">
          <span class="btn-icon">👁️</span>
          <span>VISION</span>
        </button>

        <!-- AFFECTIVE EMOTION & SENSOR FUSION PILL -->
        <button id="affect-sensor-pill" class="top-nav-btn affect-sensor-pill" title="View Emotional Empathy & Environmental Sensor Telemetry">
          <span id="affect-mood-emoji" class="btn-icon">🎭</span>
          <span id="affect-mood-text" style="color: #00E5FF; font-size: 11px; font-weight: 700;">Calm</span>
          <span class="sensor-sep" style="color: rgba(255,255,255,0.25); margin: 0 1px;">|</span>
          <span id="sensor-power-badge" style="color: #34D399; font-size: 11px; font-weight: 700;">⚡ Optimal</span>
        </button>

        <!-- AGENT SUITES COMMAND DROPDOWN -->
        <div id="agents-dropdown-container" class="agents-dropdown-container">
          <button id="toggle-agents-menu" class="top-nav-btn agents-dropdown-btn" title="Open Autonomous Agent Suites & Tools">
            <span class="btn-icon">⚡</span>
            <span>AGENTS</span>
            <span class="dropdown-chevron">▾</span>
          </button>
          <div id="agents-dropdown-menu" class="agents-dropdown-menu">
            <div class="agents-menu-header">
              <span class="agents-menu-header-title">AUTONOMOUS AGENT SUITES</span>
              <span class="agents-menu-header-badge" style="background: rgba(0, 229, 255, 0.2); color: #00E5FF; border-color: rgba(0, 229, 255, 0.4);">14 AGENTS</span>
            </div>
            <button type="button" class="agents-menu-item" id="menu-item-media-image" title="FLUX.1 Schnell Real-Time Image Studio">
              <span class="menu-icon" style="background: rgba(236, 72, 153, 0.2); border: 1px solid #EC4899; color: #F472B6;">🎨</span>
              <div class="menu-text">
                <div class="menu-title" style="display: flex; justify-content: space-between; align-items: center;">
                  <span style="color: #F472B6;">FLUX.1 Image Studio</span>
                  <span style="font-size: 10px; color: #F472B6; font-weight: 800; background: rgba(236,72,153,0.15); padding: 1px 6px; border-radius: 4px;">LOCAL SCHNELL</span>
                </div>
                <div class="menu-desc">Hyper-Realistic 12B/4-Step Image Synthesizer</div>
              </div>
              <span class="menu-shortcut" style="color: #F472B6; border-color: rgba(236, 72, 153, 0.4);">IMG</span>
            </button>
            <button type="button" class="agents-menu-item" id="menu-item-media-video" title="LTX-Video 24 FPS Cinematic Synthesizer">
              <span class="menu-icon" style="background: rgba(0, 229, 255, 0.2); border: 1px solid #00E5FF; color: #00E5FF;">🎬</span>
              <div class="menu-text">
                <div class="menu-title" style="display: flex; justify-content: space-between; align-items: center;">
                  <span style="color: #00E5FF;">LTX-Video Studio</span>
                  <span style="font-size: 10px; color: #00E5FF; font-weight: 800; background: rgba(0,229,255,0.15); padding: 1px 6px; border-radius: 4px;">24 FPS MP4</span>
                </div>
                <div class="menu-desc">Cinematic High-Motion Generative Video Studio</div>
              </div>
              <span class="menu-shortcut" style="color: #00E5FF; border-color: rgba(0, 229, 255, 0.4);">VID</span>
            </button>
            <button type="button" class="agents-menu-item" id="menu-item-trading" title="TradingView & MT5 Quant Terminal">
              <span class="menu-icon trading-theme">📈</span>
              <div class="menu-text">
                <div class="menu-title">Quant Trading View</div>
                <div class="menu-desc">MT5 Terminal & Live Charts</div>
              </div>
              <span class="menu-shortcut">MT5</span>
            </button>
            <button type="button" class="agents-menu-item" id="menu-item-healing" title="Self-Healing Sentinel Zero-Crash Telemetry">
              <span class="menu-icon" style="background: rgba(16, 185, 129, 0.2); border: 1px solid #10B981; color: #34D399;">🩺</span>
              <div class="menu-text">
                <div class="menu-title" style="display: flex; justify-content: space-between; align-items: center;">
                  <span style="color: #34D399;">Self-Healing Sentinel</span>
                  <span id="healing-menu-status" style="font-size: 12px; color: #34D399; font-weight: 700;">● ONLINE</span>
                </div>
                <div class="menu-desc" id="healing-menu-desc">Zero-Crash Shield • Auto RCA &amp; Repair</div>
              </div>
              <span class="menu-shortcut" id="healing-menu-badge" style="color: #34D399; border-color: rgba(52, 211, 153, 0.4);">HEAL</span>
            </button>
            <button type="button" class="agents-menu-item" id="menu-item-code" title="LeetCode & AST Engine">
              <span class="menu-icon code-theme">🧩</span>
              <div class="menu-text">
                <div class="menu-title">Code Intelligence</div>
                <div class="menu-desc">LeetCode Solver & AST Anti-Ban Engine</div>
              </div>
              <span class="menu-shortcut">HOTKEY</span>
            </button>
            <button type="button" class="agents-menu-item" id="menu-item-rag" title="Personal Knowledge Base">
              <span class="menu-icon rag-theme">🧠</span>
              <div class="menu-text">
                <div class="menu-title">Knowledge Base</div>
                <div class="menu-desc">Personal Documents & Vector RAG</div>
              </div>
              <span class="menu-shortcut">DOCS</span>
            </button>
            <button type="button" class="agents-menu-item" id="menu-item-scratchpad" title="Working Scratchpad">
              <span class="menu-icon scratchpad-theme">🗂️</span>
              <div class="menu-text">
                <div class="menu-title">Working Scratchpad</div>
                <div class="menu-desc">Holographic Memory, Tasks & Recipes</div>
              </div>
              <span class="menu-shortcut">MEM</span>
            </button>
            <button type="button" class="agents-menu-item" id="menu-item-github" title="Autonomous GitHub DevOps">
              <span class="menu-icon github-theme">🐙</span>
              <div class="menu-text">
                <div class="menu-title" style="display: flex; justify-content: space-between; align-items: center;">
                  <span>GitHub DevOps</span>
                  <span id="github-menu-status" style="font-size: 12px; color: #3FB950; font-weight: 700;">● ONLINE</span>
                </div>
                <div class="menu-desc" id="github-menu-desc">-- Repos • 🔥 --d Streak</div>
              </div>
              <span class="menu-shortcut" id="github-menu-badge">GIT</span>
            </button>
            <button type="button" class="agents-menu-item" id="menu-item-linkedin" title="LinkedIn Professional & Creator Co-Pilot">
              <span class="menu-icon linkedin-theme">💼</span>
              <div class="menu-text">
                <div class="menu-title">LinkedIn Professional</div>
                <div class="menu-desc">Viral Post Composer & Outreach Engine</div>
              </div>
              <span class="menu-shortcut">POST</span>
            </button>
            <button type="button" class="agents-menu-item" id="menu-item-mobile" title="Mobile Remote Access">
              <span class="menu-icon mobile-theme">📱</span>
              <div class="menu-text">
                <div class="menu-title">Mobile Remote Link</div>
                <div class="menu-desc">QR Code, Remote Audio & Live Tunnel</div>
              </div>
              <span class="menu-shortcut">LINK</span>
            </button>
          </div>
        </div>

        <!-- Hidden ID Compatibility Hooks -->
        <div style="display: none;" aria-hidden="true">
          <button id="toggle-trading-suite"></button>
          <button id="toggle-healing-btn"></button>
          <button id="toggle-code-suite"></button>
          <button id="toggle-rag-suite"></button>
          <button id="toggle-scratchpad-suite"></button>
          <button id="toggle-github-suite"></button>
          <button id="toggle-linkedin-suite"></button>
          <button id="toggle-mobile-suite"></button>
        </div>
      </div>

      <div class="hud-divider"></div>

      <div class="chrome-badge" title="Suit System Communications Status">
        <span class="status-pulse-dot"></span>
        <span>ONLINE</span>
      </div>
    </div>
  </header>"""

    html = html[:header_start] + new_header + html[header_end + 9:]
    print("✓ Successfully replaced <header class='chrome'> with balanced 3-zone structure.")

    # 2. Update CSS for .chrome, .chrome-left, .chrome-center, .chrome-right, .hud-pill, .top-nav-btn
    # Inject calibrated CSS rules in the <style> section to enforce zero-collision geometry:
    css_enhancement = """
  /* =========================================================================
     TOP HUD CALIBRATION: Symmetrical 3-Zone Architecture (Zero-Collision)
     ========================================================================= */
  .chrome {
    position: relative !important;
    z-index: 110 !important;
    width: 100% !important;
    min-height: 52px !important;
    height: 52px !important;
    padding: 0 16px !important;
    display: flex !important;
    justify-content: space-between !important;
    align-items: center !important;
    gap: 8px !important;
    box-sizing: border-box !important;
    border-bottom: 1px solid rgba(229, 25, 36, 0.28) !important;
    background: rgba(8, 10, 16, 0.96) !important;
    backdrop-filter: blur(20px) !important;
    box-shadow: 0 4px 24px rgba(0, 0, 0, 0.75) !important;
  }

  .chrome-left {
    flex: 0 0 auto !important;
    display: flex !important;
    align-items: center !important;
    justify-content: flex-start !important;
    gap: 7px !important;
  }

  .chrome-center {
    position: absolute !important;
    left: 50% !important;
    transform: translateX(-50%) !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    gap: 8px !important;
    pointer-events: auto !important;
    z-index: 120 !important;
    white-space: nowrap !important;
  }

  .chrome-right {
    flex: 0 0 auto !important;
    display: flex !important;
    align-items: center !important;
    justify-content: flex-end !important;
    gap: 7px !important;
    margin-left: auto !important;
  }

  /* Universal 34px Unified Height for Top Bar Controls */
  .hud-pill, .top-nav-btn, .lang-selector-wrapper, .chrome-badge {
    height: 34px !important;
    box-sizing: border-box !important;
  }

  .hud-pill {
    padding: 0 8px !important;
    gap: 5px !important;
    font-size: 11px !important;
  }

  .hud-step-btn {
    width: 16px !important;
    height: 18px !important;
    padding: 0 !important;
    font-size: 10px !important;
    line-height: 1 !important;
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
  }

  .hud-val-bar-wrap {
    width: 26px !important;
    height: 4px !important;
  }

  .hud-val-text {
    font-size: 11px !important;
    font-weight: 700 !important;
    min-width: 26px !important;
  }

  .top-nav-btn {
    padding: 0 8px !important;
    font-size: 11px !important;
    gap: 4px !important;
  }

  .lang-selector-wrapper {
    padding: 0 8px !important;
    gap: 5px !important;
  }

  .lang-label {
    font-size: 10.5px !important;
  }

  .lang-select {
    font-size: 11px !important;
    max-width: 120px !important;
    padding-right: 2px !important;
  }

  .chrome-badge {
    padding: 0 8px !important;
    font-size: 10.5px !important;
  }

  .hud-divider {
    height: 18px !important;
    margin: 0 2px !important;
  }

  /* Responsive Fallback: On screens <= 1180px, allow clean natural flex flow */
  @media (max-width: 1180px) {
    .chrome {
      height: auto !important;
      min-height: 52px !important;
      padding: 6px 12px !important;
      flex-wrap: wrap !important;
      justify-content: center !important;
      gap: 6px !important;
    }
    .chrome-center {
      position: static !important;
      transform: none !important;
      order: 1 !important;
      width: 100% !important;
      margin-bottom: 3px !important;
    }
    .chrome-left {
      order: 2 !important;
      flex: auto !important;
      justify-content: center !important;
    }
    .chrome-right {
      order: 3 !important;
      flex: auto !important;
      justify-content: center !important;
    }
  }
"""
    # Inject css_enhancement before </style>
    style_close = html.rfind("</style>")
    if style_close != -1:
        html = html[:style_close] + "\n" + css_enhancement + "\n" + html[style_close:]
        print("✓ Injected top HUD calibration CSS rules.")

    # 3. Bump version on main.js to invalidate cache
    html = re.sub(r'main\.js\?v=\d+', 'main.js?v=1000020', html)
    print("✓ Bumped main.js cache-buster version to 1000020.")

    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)
    print("✓ Successfully saved frontend/index.html.")

if __name__ == "__main__":
    rebalance_top_bar()

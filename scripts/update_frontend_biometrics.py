"""Script to safely inject Biometrics UI into frontend/index.html and update frontend/main.js."""
from pathlib import Path

index_html_path = Path("frontend/index.html")
text = index_html_path.read_text(encoding="utf-8")

# 1. Inject CSS for .biometric-btn
css_target = "  .vision-btn.vision-active, .hud-action-pill.vision-active {"
css_addition = """  /* Biometric Identity Pill */
  .biometric-btn {
    background: rgba(52, 211, 153, 0.1);
    border: 1px solid rgba(52, 211, 153, 0.45);
    color: #34D399;
    box-shadow: 0 0 8px rgba(52, 211, 153, 0.2);
    height: 40px;
    padding: 0 12px;
    border-radius: var(--radius-sm);
    gap: 6px;
    cursor: pointer;
    transition: all 0.25s ease;
    display: inline-flex;
    align-items: center;
  }
  .biometric-btn:hover {
    background: rgba(52, 211, 153, 0.2);
    border-color: #34D399;
    box-shadow: 0 0 16px rgba(52, 211, 153, 0.45);
  }
  .biometric-btn.guest-active {
    background: rgba(245, 158, 11, 0.15);
    border-color: rgba(245, 158, 11, 0.6);
    color: #FBBF24;
    box-shadow: 0 0 16px rgba(245, 158, 11, 0.35);
  }

"""
if ".biometric-btn" not in text:
    text = text.replace(css_target, css_addition + css_target, 1)
    print("CSS added to index.html")

# 2. Inject Biometric HUD Button right before toggle-vision-stream
btn_target = '<button id="toggle-vision-stream"'
btn_html = """<button id="toggle-biometric-cam" class="top-nav-btn biometric-btn" title="Biometric Face and Voice Authentication (Master Bharath vs Guest Detection)">
          <span id="bio-status-icon" class="btn-icon">🟢</span>
          <span id="bio-status-label" style="font-weight: 700; font-size: 11px;">MASTER: BHARATH</span>
        </button>

        """
if "toggle-biometric-cam" not in text:
    text = text.replace(btn_target, btn_html + btn_target, 1)
    print("HTML button added to index.html")

# 3. Add biometric webcam video element
if "biometric-webcam-video" not in text:
    text = text.replace("</body>", '  <video id="biometric-webcam-video" autoplay playsinline muted style="display: none;"></video>\n</body>', 1)
    print("Webcam video element added to index.html")

index_html_path.write_text(text, encoding="utf-8")
print("index.html successfully updated!")

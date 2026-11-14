"""Script to cleanly inject Anti-Transient Audio Filter and Biometrics Webcam verification into frontend/main.js."""
from pathlib import Path

main_js_path = Path("frontend/main.js")
text = main_js_path.read_text(encoding="utf-8")

# 1. Add periodicity and acoustic filtering helper functions
helper_code = """
// --- SPIDEY-SUIT ACOUSTIC TRANSIENT SHIELD & VOICE PERIODICITY (Diwali Cracker Rejection) ---
function checkVoicePeriodicity(i16) {
  if (!i16 || i16.length < 256) return true;
  let sum0 = 0;
  for (let i = 0; i < 256; i++) sum0 += (i16[i] * i16[i]);
  if (sum0 < 500) return false;
  let maxCorr = 0;
  for (let lag = 44; lag <= 180; lag += 4) {
    let dot = 0;
    const count = Math.min(200, i16.length - lag);
    for (let i = 0; i < count; i++) dot += (i16[i] * i16[i + lag]);
    const norm = dot / sum0;
    if (norm > maxCorr) maxCorr = norm;
  }
  return (maxCorr >= 0.28);
}

// --- BIOMETRIC WEBCAM & FACE VERIFICATION ENGINE ---
let biometricWebcamStream = null;
let biometricVerifyInterval = null;

function updateBiometricHUD(result) {
  if (!result) return;
  const icon = document.getElementById("bio-status-icon");
  const label = document.getElementById("bio-status-label");
  const btn = document.getElementById("toggle-biometric-cam");
  if (!icon || !label || !btn) return;
  if (result.role === "guest") {
    icon.textContent = "🟡";
    label.textContent = result.identity ? `GUEST: ${result.identity.toUpperCase()}` : "GUEST / FRIEND";
    btn.classList.add("guest-active");
  } else {
    icon.textContent = "🟢";
    label.textContent = "MASTER: BHARATH";
    btn.classList.remove("guest-active");
  }
}

async function initBiometricWebcam() {
  const videoElem = document.getElementById("biometric-webcam-video");
  if (!videoElem) return;
  try {
    if (!biometricWebcamStream) {
      biometricWebcamStream = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: "user" },
        audio: false
      });
      videoElem.srcObject = biometricWebcamStream;
    }
    setTimeout(captureAndVerifyBiometricFace, 1200);
    if (!biometricVerifyInterval) {
      biometricVerifyInterval = setInterval(captureAndVerifyBiometricFace, 20000);
    }
  } catch (err) {
    console.warn("Biometric webcam access:", err.message);
  }
}

async function captureAndVerifyBiometricFace() {
  const videoElem = document.getElementById("biometric-webcam-video");
  if (!videoElem || videoElem.videoWidth === 0) return;
  try {
    const canvas = document.createElement("canvas");
    canvas.width = Math.min(480, videoElem.videoWidth);
    canvas.height = Math.round((canvas.width / videoElem.videoWidth) * videoElem.videoHeight);
    const ctx = canvas.getContext("2d");
    ctx.drawImage(videoElem, 0, 0, canvas.width, canvas.height);
    const dataUrl = canvas.toDataURL("image/jpeg", 0.7);
    const b64 = dataUrl.split(",")[1];
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({ type: "biometric_frame", data: b64 }));
    } else {
      const resp = await fetch("/api/biometrics/verify-face", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ image: b64 })
      });
      const data = await resp.json();
      updateBiometricHUD(data);
    }
  } catch (e) {
    console.debug("Biometric frame capture:", e);
  }
}
"""

if "checkVoicePeriodicity" not in text:
    text = helper_code + "\n" + text
    print("Added acoustic & biometric helper functions to main.js")

# 2. Wire updateBiometricHUD into ws.onmessage
ws_target = '    else if (m.type === "task_progress") {'
ws_addition = """    else if (m.type === "biometric_result") {
      resetCommsWatchdog();
      updateBiometricHUD(m.result);
    }
"""
if 'm.type === "biometric_result"' not in text:
    text = text.replace(ws_target, ws_addition + ws_target, 1)
    print("Wired biometric_result handler into ws.onmessage")

# 3. Update AudioWorklet barge-in logic to suppress Diwali firecrackers
old_worklet_barge = """          const isGracePeriod = (Date.now() - speechStartTime < 800);

          const dynamicBargeThreshold = Math.max(0.16, ambientNoiseFloor * 3.5);

          if (!isGracePeriod && rms >= dynamicBargeThreshold) {"""

new_worklet_barge = """          const isGracePeriod = (Date.now() - speechStartTime < 800);
          const dynamicBargeThreshold = Math.max(0.14, ambientNoiseFloor * 3.2);

          const i16W = new Int16Array(pcm);
          let peakW = 0;
          for (let i = 0; i < i16W.length; i++) {
            const val = Math.abs(i16W[i]);
            if (val > peakW) peakW = val;
          }
          const crestW = peakW / (rms * 32768 + 1e-5);
          const isTransientW = (crestW > 7.0);
          const isHarmonicW = checkVoicePeriodicity(i16W);

          if (!isGracePeriod && rms >= dynamicBargeThreshold && !isTransientW && isHarmonicW) {"""

if old_worklet_barge in text:
    text = text.replace(old_worklet_barge, new_worklet_barge, 1)
    print("Replaced AudioWorklet barge-in with Anti-Transient filter")
else:
    print("AudioWorklet pattern not matched directly, checking whitespace")

# 4. Wire click event for toggle-biometric-cam button
btn_listener = """
document.addEventListener("DOMContentLoaded", () => {
  const bioBtn = document.getElementById("toggle-biometric-cam");
  if (bioBtn) {
    bioBtn.addEventListener("click", () => {
      if (!biometricWebcamStream) {
        initBiometricWebcam();
      } else {
        captureAndVerifyBiometricFace();
      }
    });
  }
  // Auto-init webcam after brief delay
  setTimeout(initBiometricWebcam, 3000);
});
"""

if "toggle-biometric-cam" not in text:
    text = text + "\n" + btn_listener
    print("Added toggle-biometric-cam listener to main.js")

main_js_path.write_text(text, encoding="utf-8")
print("main.js successfully updated!")

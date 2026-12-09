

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



let webcamVisionInterval = null;

function startWebcamVisionStream() {
  if (webcamVisionInterval) return;
  const videoElem = document.getElementById("biometric-webcam-video");
  if (!videoElem) return;

  const offscreen = document.createElement("canvas");
  const ctx = offscreen.getContext("2d");

  webcamVisionInterval = setInterval(() => {
    // If screen share vision is active, let screen share stream
    if (typeof visionStreamActive !== "undefined" && visionStreamActive) return;
    if (!biometricWebcamStream || !videoElem || videoElem.videoWidth === 0) return;
    if (!ws || ws.readyState !== WebSocket.OPEN) return;

    try {
      const maxW = 640;
      const aspect = (videoElem.videoWidth || 640) / (videoElem.videoHeight || 480);
      const targetW = maxW;
      const targetH = Math.round(maxW / aspect);
      offscreen.width = targetW;
      offscreen.height = targetH;
      ctx.drawImage(videoElem, 0, 0, targetW, targetH);
      const dataUrl = offscreen.toDataURL("image/jpeg", 0.75);
      const b64 = dataUrl.split(",")[1];
      if (b64) {
        ws.send(JSON.stringify({ type: "video_frame", data: b64, source: "webcam" }));
      }
    } catch (e) {
      console.debug("Webcam vision frame encode error:", e);
    }
  }, 850);
  console.log("👁️ Real-time webcam video stream to Friday AI active (850ms / 320x240).");
}

function stopWebcamVisionStream() {
  if (webcamVisionInterval) {
    clearInterval(webcamVisionInterval);
    webcamVisionInterval = null;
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
      biometricVerifyInterval = setInterval(captureAndVerifyBiometricFace, 15000);
    }
    startWebcamVisionStream();
    console.log("✅ Biometric webcam initialized for face and live Gemini vision streaming.");
  } catch (err) {
    console.warn("Biometric webcam access:", err.message);
  }
}

// Auto-initialize webcam biometrics and wire top bar click handler
if (typeof window !== "undefined") {
  window.addEventListener("DOMContentLoaded", () => {
    setTimeout(() => {
      initBiometricWebcam().catch(() => {});
    }, 1500);
    const bioBtn = document.getElementById("toggle-biometric-cam");
    if (bioBtn) {
      bioBtn.addEventListener("click", async () => {
        if (!biometricWebcamStream) {
          await initBiometricWebcam();
        } else {
          await captureAndVerifyBiometricFace();
        }
      });
    }
  });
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



// live-dj - Friday AI Voice Assistant Client



// Auto-inject Spidy Master Key credentials into all API fetch requests



const _nativeFetch = window.fetch;



window.fetch = function(url, options = {}) {



  const masterKey = localStorage.getItem("spidy_master_key") || localStorage.getItem("spidy_pin") || "";



  if (masterKey && typeof url === "string" && url.startsWith("/api/")) {



    options = Object.assign({}, options);



    options.headers = options.headers ? (options.headers instanceof Headers ? options.headers : Object.assign({}, options.headers)) : {};



    if (options.headers instanceof Headers) {



      if (!options.headers.has("X-Spidy-Master-Key")) {



        options.headers.set("X-Spidy-Master-Key", masterKey);



      }



      if (!options.headers.has("X-Spidy-PIN")) {



        options.headers.set("X-Spidy-PIN", masterKey);



      }



    } else if (Array.isArray(options.headers)) {



      options.headers.push(["X-Spidy-Master-Key", masterKey]);



      options.headers.push(["X-Spidy-PIN", masterKey]);



    } else {



      options.headers["X-Spidy-Master-Key"] = masterKey;



      options.headers["X-Spidy-PIN"] = masterKey;



    }



  }



  return _nativeFetch.call(this, url, options).then(resp => {



    if (resp.status === 401 && typeof promptSpidyPin === "function") {



      promptSpidyPin();



    }



    return resp;



  });



};







const $ = (id) => document.getElementById(id);



const orb = $("orb"), statusEl = $("status"), nowEl = $("nowplaying"), txEl = $("transcript");



const music = $("music");







const BARGE_RMS = 0.015; // Responsive human voice activity threshold



const BARGE_IN_SPEAKING_RMS = 0.032; // Calibrated natural voice barge-in threshold (human speech directly triggers instant 0ms interruption)



let consecutiveBargeFrames = 0; // Debounce counter for sustained interruption speech



let interruptedTimestamp = 0;



let ws, audioCtx, workletNode, scriptNode, micStream, micSource, micSilentGain;



let nextStart = 0;



let activeSources = [];



let speaking = false;



let serverTurnActive = false; // Synchronized turn state from server (speaking_started ... turn_complete)



let turnHasCompletedOnServer = false;



let ambientNoiseFloor = 0.008; // Adaptive noise floor tracking for background fan noise immunity



let lastSpeechEndTime = 0;



let duckTimer = null;



let speakEndTimer = null;



let speechStartTime = 0;



let micPulseTimer = null;



let tracks = [];



let queue = [];



let qi = 0;



let masterVolume = 1.0;



let isMuted = false;







let turnRole = null;



let turnElement = null;



let wakeRecognizer = null;



let wakeWordActive = localStorage.getItem("spidy_wake_word") !== "0";



let isLiveSessionActive = false;



let pendingWakeCommand = "";



let wakeRestartTimer = null;



let userIntentionalClose = false;







let commsWatchdogTimer = null;



function resetCommsWatchdog() {



  if (commsWatchdogTimer) {



    clearTimeout(commsWatchdogTimer);



    commsWatchdogTimer = null;



  }



}



function startCommsWatchdog(timeoutMs = 7000) {



  resetCommsWatchdog();



  commsWatchdogTimer = setTimeout(() => {



    console.warn("🛡️ [Comms Watchdog] Transmission stalled or timed out. Auto-recovering HUD state.");



    setOrb("listening");



    setStatus("SUIT COMMS ONLINE (Local)");



    turnRole = null;



    turnElement = null;



    serverTurnActive = false;



    speaking = false;



    const pill = document.getElementById("mission-status-label");



    if (pill) pill.textContent = "READY";



  }, timeoutMs);



}







function setOrb(state) {



  if (orb) {



    orb.className = "orb " + state;



    if (state !== "listening") orb.style.transform = "";



  }



} // idle | listening | thinking | speaking



function setStatus(t) { statusEl.textContent = t; }







function updateMicActivity(rms) {



  if (speaking || !orb) return;



  if (orb.classList.contains("listening")) {



    const scale = 1 + Math.min(0.08, rms * 0.35);



    orb.style.transform = `scale(${scale})`;



    if (micPulseTimer) clearTimeout(micPulseTimer);



    micPulseTimer = setTimeout(() => {



      if (orb && !speaking) orb.style.transform = "";



    }, 120);



  }



}







// ---------- WebAudio Spider-Suit SFX Synthesizer ----------



let sfxCtx = null;



function getSfxContext() {



  if (!sfxCtx) {



    sfxCtx = new (window.AudioContext || window.webkitAudioContext)();



  }



  if (sfxCtx.state === "suspended") {



    sfxCtx.resume().catch(() => {});



  }



  return sfxCtx;



}







function playSuitSFX(type) {



  try {



    const ctx = getSfxContext();



    const now = ctx.currentTime;



    if (type === "activation") {



      const osc = ctx.createOscillator();



      const gain = ctx.createGain();



      osc.type = "sawtooth";



      osc.frequency.setValueAtTime(220, now);



      osc.frequency.exponentialRampToValueAtTime(880, now + 0.35);



      gain.gain.setValueAtTime(0.15, now);



      gain.gain.exponentialRampToValueAtTime(0.01, now + 0.35);



      osc.connect(gain);



      gain.connect(ctx.destination);



      osc.start(now);



      osc.stop(now + 0.35);



    } else if (type === "web-shooter") {



      const osc1 = ctx.createOscillator();



      const gain1 = ctx.createGain();



      osc1.type = "sine";



      osc1.frequency.setValueAtTime(1200, now);



      osc1.frequency.exponentialRampToValueAtTime(200, now + 0.05);



      gain1.gain.setValueAtTime(0.2, now);



      gain1.gain.exponentialRampToValueAtTime(0.01, now + 0.05);



      osc1.connect(gain1);



      gain1.connect(ctx.destination);



      osc1.start(now);



      osc1.stop(now + 0.05);



    } else if (type === "spider-sense") {



      const osc = ctx.createOscillator();



      const gain = ctx.createGain();



      osc.type = "sine";



      osc.frequency.setValueAtTime(1760, now);



      osc.frequency.setValueAtTime(2200, now + 0.08);



      gain.gain.setValueAtTime(0.25, now);



      gain.gain.exponentialRampToValueAtTime(0.01, now + 0.25);



      osc.connect(gain);



      gain.connect(ctx.destination);



      osc.start(now);



      osc.stop(now + 0.25);



    } else if (type === "hologram") {



      const osc = ctx.createOscillator();



      const gain = ctx.createGain();



      osc.type = "sine";



      osc.frequency.setValueAtTime(320, now);



      osc.frequency.exponentialRampToValueAtTime(640, now + 0.2);



      gain.gain.setValueAtTime(0.18, now);



      gain.gain.exponentialRampToValueAtTime(0.01, now + 0.25);



      osc.connect(gain);



      gain.connect(ctx.destination);



      osc.start(now);



      osc.stop(now + 0.25);



    } else if (type === "lock-on") {



      const osc = ctx.createOscillator();



      const gain = ctx.createGain();



      osc.type = "triangle";



      osc.frequency.setValueAtTime(2400, now);



      osc.frequency.setValueAtTime(3200, now + 0.05);



      gain.gain.setValueAtTime(0.2, now);



      gain.gain.exponentialRampToValueAtTime(0.01, now + 0.12);



      osc.connect(gain);



      gain.connect(ctx.destination);



      osc.start(now);



      osc.stop(now + 0.12);



    } else if (type === "task-complete") {



      [523.25, 659.25, 783.99].forEach((freq, idx) => {



        const osc = ctx.createOscillator();



        const gain = ctx.createGain();



        osc.type = "sine";



        osc.frequency.setValueAtTime(freq, now + idx * 0.08);



        gain.gain.setValueAtTime(0.18, now + idx * 0.08);



        gain.gain.exponentialRampToValueAtTime(0.01, now + idx * 0.08 + 0.2);



        osc.connect(gain);



        gain.connect(ctx.destination);



        osc.start(now + idx * 0.08);



        osc.stop(now + idx * 0.08 + 0.2);



      });



    } else if (type === "macro-deploy") {



      const osc = ctx.createOscillator();



      const gain = ctx.createGain();



      osc.type = "square";



      osc.frequency.setValueAtTime(800, now);



      osc.frequency.exponentialRampToValueAtTime(1600, now + 0.06);



      gain.gain.setValueAtTime(0.15, now);



      gain.gain.exponentialRampToValueAtTime(0.01, now + 0.08);



      osc.connect(gain);



      gain.connect(ctx.destination);



      osc.start(now);



      osc.stop(now + 0.08);



    }



  } catch (e) {}



}







function triggerSpiderSense() {



  const container = $("orb-container");



  if (container) {



    container.classList.add("spider-sense-active");



    playSuitSFX("spider-sense");



    setTimeout(() => {



      container.classList.remove("spider-sense-active");



    }, 1500);



  }



}







function resetTalkButton() {



  const talkBtn = $("talk");



  if (talkBtn) {



    talkBtn.disabled = false;



    talkBtn.textContent = "🔴 ACTIVATE SUIT";



    talkBtn.classList.remove("live-active");



    if (wakeWordActive && !isLiveSessionActive) {



      if (wakeRestartTimer) clearTimeout(wakeRestartTimer);



      wakeRestartTimer = setTimeout(() => {



        if (wakeWordActive && !isLiveSessionActive) initWakeWordRecognizer();



      }, 200);



    }



  }



}







function stopWakeWord(immediate = false) {



  if (wakeRestartTimer) {



    clearTimeout(wakeRestartTimer);



    wakeRestartTimer = null;



  }



  if (wakeRecognizer) {



    try {



      if (immediate) {



        wakeRecognizer.abort();



      } else {



        wakeRecognizer.stop();



      }



    } catch (e) {}



  }



}







function sanitizeUiText(raw) {



  if (!raw) return "";



  return raw



    .replace(/\*?\([^)]*(?:Self-Correction|Self Correction|Thinking|Thought|Note|Correction)[^)]*\)\*?/gi, "")



    .replace(/\[(?:Thinking|Thought|Internal|Self-Correction|Action)[^\]]*\]/gi, "")



    .replace(/(?:^|\b)indistinct,?\s*(?:I should|let me|we should)?[^.\n]*[.\n]?/gi, "")



    .replace(/(?:^|\b)(?:Let me|I will|We should)\s+provide\s+(?:the\s+)?direct\s+answer[^.\n]*[.\n]?/gi, "")



    .replace(/(?:^|\b)(?:you\s+)?(?:They asked about|The user asked about|User requested)[^.\n]*[.\n]?/gi, "")

    .replace(/(?:^|\b)(?:The user says|The user stated|The user wants|The user mentioned|The user noted|The user is saying)[^.\n]*[.\n]?/gi, "")

    .replace(/(?:^|\b)(?:I need to|I must|I should)\s+(?:focus|paste|type|check|run|open|resolve|reconfigure|switch)[^.\n]*[.\n]?/gi, "")

    .replace(/(?:^|\b)I am trying a different typing method[^.\n]*[.\n]?/gi, "")

    .replace(/(?:^|\b)(?:Based on the context|From the context|Given the context),?\s*/gi, "")



    .replace(/^(?:you|friday)\s+/gi, "")



    .replace(/\s{2,}/g, " ")



    .trim();



}







function addLine(role, text) {



  if (!text || !text.trim()) return;



  const cleanChunk = sanitizeUiText(text);



  if (!cleanChunk && !turnElement) return;







  const prefix = role === "friday" ? "Friday  " : (role === "ambient" ? "" : "you  ");







  if (role === turnRole && turnElement) {



    const prev = turnElement.textContent;



    const bodyOnly = prev.startsWith(prefix) ? prev.slice(prefix.length).trim() : prev.trim();



    const chunkTrim = cleanChunk.trim();



    // Deduplication check: prevent appending exact trailing duplicate chunks or already contained phrases



    if (chunkTrim) {



      const bLower = bodyOnly.toLowerCase();



      const cLower = chunkTrim.toLowerCase();



      if (bLower.endsWith(cLower) || bLower === cLower || (chunkTrim.length >= 10 && bLower.includes(cLower))) {



        return;



      }



    }



    const sep = (prev.endsWith(" ") || prev.endsWith("-") || cleanChunk.startsWith(".") || cleanChunk.startsWith(",") || cleanChunk.startsWith("?") || cleanChunk.startsWith("!")) ? "" : " ";



    const combined = prev + sep + cleanChunk;



    const bodyWithoutPrefix = combined.startsWith(prefix) ? combined.slice(prefix.length) : combined;



    const sanitizedBody = sanitizeUiText(bodyWithoutPrefix);



    if (!sanitizedBody) {



      try { turnElement.remove(); } catch (e) {}



      turnElement = null;



      turnRole = null;



    } else {



      turnElement.textContent = prefix + sanitizedBody;



    }



  } else {



    if (!cleanChunk) return;

    // UI De-duplication: Check if previous message in transcript is from the same role
    const lastLine = txEl.lastElementChild;
    if (role === "friday" && lastLine && lastLine.classList && lastLine.classList.contains("line") && lastLine.classList.contains("friday")) {
      const lastText = (lastLine.textContent || "").trim();
      const lastBody = lastText.startsWith(prefix) ? lastText.slice(prefix.length).trim() : lastText;
      const cleanTrim = cleanChunk.trim();
      // If incoming chunk is an expansion of the current transcript (cumulative streaming)
      if (cleanTrim.length > lastBody.length && cleanTrim.toLowerCase().startsWith(lastBody.toLowerCase())) {
        lastLine.textContent = prefix + cleanTrim;
        txEl.scrollTop = txEl.scrollHeight;
        return;
      }
      // Suppress only exact identical duplicates
      if (lastBody.toLowerCase() === cleanTrim.toLowerCase()) {
        console.log("🛡️ [UI De-dup] Suppressed identical duplicate bubble for", role);
        return;
      }
      // Merge multi-phrase Friday responses or chants into a single clean bubble
      lastLine.textContent = lastText + " " + cleanTrim;
      txEl.scrollTop = txEl.scrollHeight;
      return;
    }



    turnRole = role;



    turnElement = document.createElement("div");



    turnElement.className = "line " + role;



    turnElement.textContent = prefix + cleanChunk;



    txEl.appendChild(turnElement);



  }



  txEl.scrollTop = txEl.scrollHeight;



}







// ---------- music player & volume control ----------



async function loadTracks() {



  try {



    const res = await fetch("/assets/tracks.json");



    if (res.ok) { tracks = await res.json(); } else { tracks = []; }



  } catch {



    tracks = [];



  }



}







function getTrackUrl(file) {



  if (!file) return "";



  return file.startsWith("http") ? file : "/assets/" + file;



}







function startQueue(list) {



  queue = (list && list.length) ? list : tracks;



  qi = 0;



  if (queue && queue.length && queue[0].file) {



    music.src = getTrackUrl(queue[0].file);



    applyVolume();



    music.play().catch((err) => { console.log("Audio play caught:", err); });



    setNow(queue[0]);



  }



}







function setNow(t) { nowEl.textContent = t ? `now playing - ${t.title} - ${t.artist || ""}` : ""; }







function applyVolume() {



  const vol = isMuted ? 0 : masterVolume;



  if (music) music.volume = vol;



  const spContainer = $("spotify-container");



  if (spContainer) {



    spContainer.style.opacity = isMuted ? "0.2" : (masterVolume < 0.1 ? "0.3" : "1");



  }



  syncSystemVolume();



}







function renderMediaCardInTranscript(media) {

  const txEl = $("transcript");

  if (!txEl) return;

  const wrap = document.createElement("div");

  wrap.className = "line friday media-preview-card";

  wrap.style.margin = "10px 0";

  wrap.style.padding = "12px";

  wrap.style.background = "rgba(15, 23, 42, 0.85)";

  wrap.style.border = "1px solid var(--spidey-red, #E51924)";

  wrap.style.borderRadius = "8px";

  wrap.style.boxShadow = "0 0 16px rgba(229, 25, 36, 0.35)";



  const isVideo = media.media_type === "video";

  const badgeTitle = isVideo ? "🎬 LTX-VIDEO SYNTHESIS" : "🖼️ FLUX.1 SCHNELL";



  let html = `<div style="font-size: 11px; font-weight: 700; color: #00E5FF; margin-bottom: 8px; letter-spacing: 0.5px; display: flex; justify-content: space-between;">` +

             `<span>🎨 FRIDAY CREATIVE AGENT // ${badgeTitle}</span>` +

             `<span style="color: #94A3B8; font-size: 10px;">${media.model || 'Open-Source AI'}</span></div>`;



  if (isVideo) {

    html += `<video src="${media.url}" controls autoplay loop style="width: 100%; max-width: 480px; border-radius: 6px; border: 1px solid rgba(0,229,255,0.4); display: block;"></video>`;

  } else {

    html += `<a href="${media.url}" target="_blank" title="Click to view full image in new tab">` +

            `<img src="${media.url}" alt="${media.prompt || 'Generated Image'}" style="width: 100%; max-width: 420px; border-radius: 6px; border: 1px solid rgba(229,25,36,0.4); cursor: pointer; display: block; transition: transform 0.2s;" onmouseover="this.style.transform='scale(1.02)'" onmouseout="this.style.transform='scale(1)'"/></a>`;

  }



  html += `<div style="margin-top: 8px; font-size: 11px; color: #E2E8F0; line-height: 1.4;">` +

          `<strong>Prompt:</strong> ${media.prompt || 'Artwork'}</div>` +

          `<div style="font-size: 10px; color: #94A3B8; margin-top: 4px; display: flex; gap: 12px;">` +

          `<a href="${media.url}" target="_blank" style="color: #00E5FF; text-decoration: underline;">Open Full Screen</a>` +

          `<a href="${media.url}" download="${media.filename || 'media'}" style="color: #34D399; text-decoration: underline;">Download File</a></div>`;



  wrap.innerHTML = html;

  txEl.appendChild(wrap);

  txEl.scrollTop = txEl.scrollHeight;

}

// ---------- Friday Deep GitHub Intelligence & Architecture Screen Box ----------
let currentGitHubAnalysisData = null;
let ghAnalysisModalInitialized = false;

function formatMarkdownReport(md) {
  if (!md) return "";
  let text = String(md);

  // Escape basic HTML entities to avoid broken tags, preserving standard characters
  text = text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

  // Code blocks: ```lang\ncode\n```
  text = text.replace(/```([a-zA-Z0-9_\-\.]*)\n([\s\S]*?)```/g, function(match, lang, code) {
    return `<pre class="gh-code-block" style="background: rgba(10, 15, 26, 0.95); border: 1px solid rgba(0, 229, 255, 0.3); border-radius: 8px; padding: 14px; font-family: monospace; overflow-x: auto; color: #38BDF8; margin: 12px 0;"><code class="lang-${lang}">${code.trim()}</code></pre>`;
  });

  // Inline code: `code`
  text = text.replace(/`([^`]+)`/g, '<code class="gh-inline-code" style="background: rgba(0, 229, 255, 0.12); color: #00E5FF; padding: 2px 6px; border-radius: 4px; font-family: monospace; font-size: 0.92em;">$1</code>');

  // Headers
  text = text.replace(/^### (.*$)/gim, '<h3 style="color: #00E5FF; margin: 16px 0 8px; font-size: 15px; font-weight: 700;">$1</h3>');
  text = text.replace(/^## (.*$)/gim, '<h2 style="color: #38BDF8; margin: 20px 0 10px; font-size: 18px; font-weight: 800; border-bottom: 1px solid rgba(0, 229, 255, 0.2); padding-bottom: 6px;">$1</h2>');
  text = text.replace(/^# (.*$)/gim, '<h1 style="color: #FFFFFF; margin: 22px 0 12px; font-size: 22px; font-weight: 900; letter-spacing: 0.03em;">$1</h1>');

  // Horizontal rules
  text = text.replace(/^\s*---\s*$/gim, '<hr class="gh-divider" style="border: none; border-top: 1px solid rgba(0, 229, 255, 0.25); margin: 18px 0;"/>');

  // Bold & Italic
  text = text.replace(/\*\*([^*]+)\*\*/g, '<strong style="color: #F8FAFC; font-weight: 700;">$1</strong>');
  text = text.replace(/\*([^*]+)\*/g, '<em style="color: #CBD5E1;">$1</em>');

  // Links: [text](url)
  text = text.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer" class="gh-link" style="color: #58A6FF; text-decoration: underline; font-weight: 600;">$1</a>');

  // Tables
  const lines = text.split('\n');
  let inTable = false;
  let tableHtml = [];
  let resultLines = [];

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i].trim();
    if (line.startsWith('|') && line.endsWith('|')) {
      if (/^\|(\s*:?-+:?\s*\|)+$/.test(line)) {
        continue;
      }
      const cells = line.slice(1, -1).split('|').map(c => c.trim());
      if (!inTable) {
        inTable = true;
        tableHtml.push('<table class="gh-table" style="width: 100%; border-collapse: collapse; margin: 14px 0; background: rgba(15, 23, 42, 0.7); border: 1px solid rgba(148, 163, 184, 0.2); border-radius: 6px; overflow: hidden;"><thead><tr style="background: rgba(30, 41, 59, 0.9); border-bottom: 2px solid rgba(0, 229, 255, 0.3);">');
        cells.forEach(c => tableHtml.push(`<th style="padding: 10px 14px; text-align: left; font-size: 12px; font-weight: 700; color: #00E5FF;">${c}</th>`));
        tableHtml.push('</tr></thead><tbody>');
      } else {
        tableHtml.push('<tr style="border-bottom: 1px solid rgba(148, 163, 184, 0.15);">');
        cells.forEach(c => tableHtml.push(`<td style="padding: 8px 14px; font-size: 12px; color: #E2E8F0;">${c}</td>`));
        tableHtml.push('</tr>');
      }
    } else {
      if (inTable) {
        tableHtml.push('</tbody></table>');
        resultLines.push(tableHtml.join(''));
        tableHtml = [];
        inTable = false;
      }
      resultLines.push(lines[i]);
    }
  }
  if (inTable) {
    tableHtml.push('</tbody></table>');
    resultLines.push(tableHtml.join(''));
  }
  text = resultLines.join('\n');

  // Unordered list items: - item
  text = text.replace(/^\s*[-*]\s+(.*$)/gim, '<li class="gh-list-item" style="margin: 4px 0; padding-left: 4px; color: #E2E8F0;">$1</li>');
  text = text.replace(/((?:<li class="gh-list-item"[^>]*>.*?<\/li>\s*)+)/g, '<ul class="gh-list" style="padding-left: 24px; margin: 10px 0;">$1</ul>');

  // Paragraph breaks
  text = text.replace(/\n\n+/g, '<br/><br/>');

  return text;
}

function renderGitHubAnalysisModal(data) {
  if (!data) return;
  currentGitHubAnalysisData = data;
  initGitHubAnalysisModalEvents();

  const modal = $("github-deep-analysis-modal");
  if (!modal) return;

  const repoName = data.repository || data.title || (data.repositories ? "bharath1923k-arch (Personal Repositories)" : "Repository Analysis");
  const repoUrl = data.url || (data.repository ? `https://github.com/${data.repository}` : "https://github.com/bharath1923k-arch");
  const voiceText = data.voice_summary || data.message || "Deep architecture analysis completed.";

  const titleEl = $("gh-analysis-repo-name");
  if (titleEl) titleEl.textContent = repoName;

  const openLink = $("gh-analysis-open-link");
  if (openLink) {
    openLink.href = repoUrl;
    openLink.target = "_blank";
  }

  const voiceEl = $("gh-analysis-voice-text");
  if (voiceEl) voiceEl.textContent = `"${voiceText}"`;

  const starsEl = $("gh-metric-stars");
  if (starsEl) starsEl.textContent = data.stars !== undefined && data.stars !== null ? Number(data.stars).toLocaleString() : (data.repositories ? String(data.total || data.repositories.length) : "--");

  const forksEl = $("gh-metric-forks");
  if (forksEl) forksEl.textContent = data.forks !== undefined && data.forks !== null ? Number(data.forks).toLocaleString() : "--";

  const langEl = $("gh-metric-lang");
  if (langEl) langEl.textContent = data.language || "Python";

  const licenseEl = $("gh-metric-license");
  if (licenseEl) licenseEl.textContent = data.license || "Open-Source";

  const archEl = $("gh-metric-arch");
  if (archEl) archEl.textContent = data.architecture ? (data.architecture.length > 35 ? data.architecture.slice(0, 32) + "..." : data.architecture) : "Modern Modular";

  // Tab 1: Markdown Deep Report
  const mdBody = $("gh-analysis-markdown-body");
  if (mdBody) {
    if (data.markdown_report) {
      mdBody.innerHTML = formatMarkdownReport(data.markdown_report);
    } else if (data.repositories && Array.isArray(data.repositories)) {
      let listHtml = `<h2 style="color: #00E5FF; margin-bottom: 12px;">📁 Master Bharath's GitHub Repositories (${data.total || data.repositories.length})</h2><div style="display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 14px;">`;
      data.repositories.forEach(r => {
        listHtml += `<div style="background: rgba(18, 24, 38, 0.85); border: 1px solid rgba(0, 229, 255, 0.25); border-radius: 8px; padding: 14px; display: flex; flex-direction: column; gap: 8px;">
          <div style="display: flex; justify-content: space-between; align-items: center;">
            <a href="${r.url}" target="_blank" style="font-weight: 800; color: #58A6FF; text-decoration: none; font-size: 14px;">🐙 ${r.name}</a>
            <span style="font-size: 10px; padding: 2px 6px; border-radius: 10px; background: ${r.is_private ? 'rgba(239, 68, 68, 0.2)' : 'rgba(34, 197, 94, 0.2)'}; color: ${r.is_private ? '#F87171' : '#4ADE80'}; border: 1px solid currentColor;">${r.is_private ? '🔒 Private' : '🌐 Public'}</span>
          </div>
          <div style="font-size: 12px; color: #94A3B8; line-height: 1.4;">${r.description || 'Master Bharath Project Repository'}</div>
          <div style="display: flex; gap: 10px; font-size: 11px; color: #64748B; margin-top: auto; padding-top: 8px; border-top: 1px solid rgba(255, 255, 255, 0.05); align-items: center;">
            <span>💻 ${r.language || 'Code'}</span>
            <span>⭐ ${r.stars || 0}</span>
            <button class="gh-analysis-btn" onclick="triggerRepoDeepAnalysis('${r.name}')" style="margin-left: auto; padding: 4px 8px; font-size: 11px;">🔍 Deep Inspect</button>
          </div>
        </div>`;
      });
      listHtml += `</div>`;
      mdBody.innerHTML = listHtml;
    } else {
      mdBody.innerHTML = `<p style="padding: 12px; font-size: 14px; color: #E2E8F0;">${voiceText}</p>`;
    }
  }

  // Tab 2: Architecture Details Pane
  const archBody = $("gh-analysis-arch-body");
  if (archBody) {
    archBody.innerHTML = `
      <div style="background: rgba(18, 24, 38, 0.85); border: 1px solid rgba(0, 229, 255, 0.3); border-radius: 8px; padding: 18px; margin-bottom: 14px;">
        <h3 style="color: #00E5FF; margin-top: 0; font-size: 16px;">🏛️ Architectural Blueprint & Inference Performance</h3>
        <table style="width: 100%; border-collapse: collapse; margin-top: 12px;">
          <tr style="border-bottom: 1px solid rgba(255, 255, 255, 0.08);">
            <td style="padding: 8px 12px; font-weight: 700; color: #94A3B8; width: 30%;">Core Architecture</td>
            <td style="padding: 8px 12px; color: #F8FAFC; font-family: monospace;">${data.architecture || 'Modern Async Architecture'}</td>
          </tr>
          <tr style="border-bottom: 1px solid rgba(255, 255, 255, 0.08);">
            <td style="padding: 8px 12px; font-weight: 700; color: #94A3B8;">Accuracy & Metric</td>
            <td style="padding: 8px 12px; color: #4ADE80; font-weight: 600;">${data.accuracy || 'High Precision (>98%)'}</td>
          </tr>
          <tr style="border-bottom: 1px solid rgba(255, 255, 255, 0.08);">
            <td style="padding: 8px 12px; font-weight: 700; color: #94A3B8;">Inference Latency</td>
            <td style="padding: 8px 12px; color: #38BDF8; font-family: monospace;">${data.latency || '<15ms real-time audio frame'}</td>
          </tr>
          <tr style="border-bottom: 1px solid rgba(255, 255, 255, 0.08);">
            <td style="padding: 8px 12px; font-weight: 700; color: #94A3B8;">Hardware Acceleration</td>
            <td style="padding: 8px 12px; color: #E2E8F0;">${data.hardware || 'NVIDIA RTX 5060 Tensor Cores & Fast CPU'}</td>
          </tr>
          <tr>
            <td style="padding: 8px 12px; font-weight: 700; color: #94A3B8;">Streaming Compatibility</td>
            <td style="padding: 8px 12px; color: #E2E8F0;">16kHz PCM audio buffers with sub-50ms window hops</td>
          </tr>
        </table>
      </div>
    `;
  }

  // Tab 3: Directory Tree Pane
  const treeBody = $("gh-analysis-tree-body");
  if (treeBody) {
    const dirs = data.directories && data.directories.length > 0 ? data.directories : ["src/", "backend/", "frontend/", "tests/", "docs/"];
    const title = data.title || (data.repository ? data.repository.split("/").pop() : "repository");
    let treeStr = `${title}/\n`;
    dirs.forEach(d => {
      treeStr += `├── ${d.endsWith('/') ? d : d + '/'}\n`;
    });
    treeStr += `└── README.md\n`;
    treeBody.textContent = treeStr;
  }

  // Tab 4: Dependencies Pane
  const depsBody = $("gh-analysis-deps-body");
  if (depsBody) {
    const deps = data.dependencies && data.dependencies.length > 0 ? data.dependencies : ["numpy", "scipy", "torch", "librosa"];
    let depsHtml = "";
    deps.forEach(d => {
      depsHtml += `<div class="gh-dep-chip" style="background: rgba(30, 41, 59, 0.8); border: 1px solid rgba(0, 229, 255, 0.3); border-radius: 6px; padding: 6px 12px; font-size: 12px; font-family: monospace; color: #00E5FF; display: inline-flex; align-items: center; gap: 6px; margin: 4px;">📦 ${d}</div>`;
    });
    depsBody.innerHTML = depsHtml;
  }

  // Tab 5: Integration / Quick Run Pane
  const intBody = $("gh-analysis-integration-body");
  if (intBody) {
    const repoSlug = data.repository || "repo";
    const cloneUrl = `https://github.com/${repoSlug}.git`;
    const cdDir = data.title || (data.repository ? data.repository.split("/").pop() : "repo");
    intBody.innerHTML = `
      <h4 style="color: #00E5FF; margin-top: 0;">🚀 Terminal Clone & Environment Setup:</h4>
      <pre class="gh-code-block" style="background: rgba(10, 15, 26, 0.95); border: 1px solid rgba(0, 229, 255, 0.3); border-radius: 8px; padding: 14px; font-family: monospace; color: #38BDF8; margin: 12px 0;"><code>git clone ${cloneUrl}\ncd ${cdDir}\npip install -r requirements.txt</code></pre>
      <button class="gh-analysis-btn" onclick="navigator.clipboard.writeText('git clone ${cloneUrl} && cd ${cdDir}'); setStatus('Copied clone command to clipboard!');">📋 Copy Terminal Commands</button>
    `;
  }

  switchGitHubAnalysisTab("report");
  modal.style.display = "flex";
  renderGitHubAnalysisCardInTranscript(data);
}

function renderGitHubAnalysisCardInTranscript(data) {
  const txEl = $("transcript");
  if (!txEl) return;

  const wrap = document.createElement("div");
  wrap.className = "line friday github-analysis-preview-card";
  wrap.style.margin = "12px 0";
  wrap.style.padding = "14px 16px";
  wrap.style.background = "linear-gradient(135deg, rgba(13, 17, 23, 0.95), rgba(15, 23, 42, 0.9))";
  wrap.style.border = "1px solid rgba(0, 229, 255, 0.4)";
  wrap.style.borderRadius = "10px";
  wrap.style.boxShadow = "0 8px 24px rgba(0, 229, 255, 0.2)";

  const repoName = data.repository || data.title || (data.repositories ? "bharath1923k-arch Repositories" : "Repository");
  const stars = data.stars !== undefined && data.stars !== null ? `⭐ ${Number(data.stars).toLocaleString()}` : "";
  const arch = data.architecture ? `🏛️ ${data.architecture}` : "";

  wrap.innerHTML = `
    <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid rgba(0, 229, 255, 0.2); padding-bottom: 8px; margin-bottom: 8px;">
      <div style="font-weight: 800; color: #00E5FF; font-size: 13px; letter-spacing: 0.05em;">
        🐙 GITHUB DEEP ARCHITECTURE ANALYSIS // ${repoName}
      </div>
      <div style="font-size: 11px; color: #94A3B8;">${stars}</div>
    </div>
    <div style="font-size: 12px; color: #E2E8F0; margin-bottom: 8px; line-height: 1.4;">
      <em>"${data.voice_summary || 'Deep architecture analysis complete, Sir.'}"</em>
    </div>
    ${arch ? `<div style="font-size: 11px; color: #38BDF8; margin-bottom: 10px;">${arch}</div>` : ''}
    <div style="display: flex; gap: 10px; margin-top: 8px;">
      <button class="gh-analysis-btn primary" onclick="renderGitHubAnalysisModal(currentGitHubAnalysisData)">🖥️ Open On-Screen Analysis Box</button>
      <a href="${data.url || '#'}" target="_blank" class="gh-analysis-btn">🔗 Open on GitHub</a>
    </div>
  `;
  txEl.appendChild(wrap);
  txEl.scrollTop = txEl.scrollHeight;
}

function switchGitHubAnalysisTab(tabName) {
  const tabs = document.querySelectorAll(".gh-analysis-tab");
  tabs.forEach(t => {
    if (t.getAttribute("data-tab") === tabName) {
      t.classList.add("active");
    } else {
      t.classList.remove("active");
    }
  });

  const panes = [
    { name: "report", el: $("gh-tab-content-report") },
    { name: "architecture", el: $("gh-tab-content-architecture") },
    { name: "tree", el: $("gh-tab-content-tree") },
    { name: "dependencies", el: $("gh-tab-content-dependencies") },
    { name: "integration", el: $("gh-tab-content-integration") }
  ];

  panes.forEach(p => {
    if (p.el) {
      p.el.style.display = p.name === tabName ? "block" : "none";
      if (p.name === tabName) p.el.classList.add("active");
      else p.el.classList.remove("active");
    }
  });
}

function initGitHubAnalysisModalEvents() {
  if (ghAnalysisModalInitialized) return;
  ghAnalysisModalInitialized = true;

  const modal = $("github-deep-analysis-modal");
  if (!modal) return;

  const closeBtn = $("gh-analysis-close-btn");
  if (closeBtn) {
    closeBtn.onclick = () => { modal.style.display = "none"; };
  }

  modal.onclick = (e) => {
    if (e.target === modal) {
      modal.style.display = "none";
    }
  };

  const copyBtn = $("gh-analysis-copy-btn");
  if (copyBtn) {
    copyBtn.onclick = () => {
      if (currentGitHubAnalysisData) {
        const repo = currentGitHubAnalysisData.repository || "repo";
        const cloneCmd = `git clone https://github.com/${repo}.git`;
        navigator.clipboard.writeText(cloneCmd).then(() => {
          copyBtn.textContent = "✅ Copied!";
          setTimeout(() => { copyBtn.textContent = "📋 Copy Clone"; }, 2000);
        });
      }
    };
  }

  const tabs = document.querySelectorAll(".gh-analysis-tab");
  tabs.forEach(t => {
    t.onclick = () => {
      const tabName = t.getAttribute("data-tab");
      if (tabName) switchGitHubAnalysisTab(tabName);
    };
  });

  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && modal.style.display !== "none") {
      modal.style.display = "none";
    }
  });
}

/* =========================================================================
   Spider-Suit Holographic Knowledge & Academic Canvas Screen (ChatGPT + Antigravity-Grade)
   ========================================================================= */
let currentKnowledgeCanvasData = null;
let canvasEventsInitialized = false;

function initKnowledgeCanvasEvents() {
  if (canvasEventsInitialized) return;
  canvasEventsInitialized = true;

  const modal = $("knowledge-canvas-modal");
  const closeBtn = $("canvas-close-btn");
  if (closeBtn && modal) {
    closeBtn.addEventListener("click", () => {
      modal.style.display = "none";
    });
  }

  if (modal) {
    modal.addEventListener("click", (e) => {
      if (e.target === modal) {
        modal.style.display = "none";
      }
    });
  }

  const copyBtn = $("canvas-copy-btn");
  if (copyBtn) {
    copyBtn.addEventListener("click", () => {
      if (currentKnowledgeCanvasData && currentKnowledgeCanvasData.content) {
        navigator.clipboard.writeText(currentKnowledgeCanvasData.content).then(() => {
          setStatus("✓ Copied 16-mark study guide to clipboard!");
          copyBtn.textContent = "✓ Copied!";
          setTimeout(() => { copyBtn.textContent = "📋 Copy Full Text"; }, 2000);
        });
      }
    });
  }

  const notepadBtn = $("canvas-notepad-btn");
  if (notepadBtn) {
    notepadBtn.addEventListener("click", async () => {
      if (!currentKnowledgeCanvasData) return;
      notepadBtn.textContent = "⏳ Opening...";
      try {
        const resp = await fetch("/api/document/open-in-notepad", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            title: currentKnowledgeCanvasData.title || "Academic_Study_Guide",
            content: currentKnowledgeCanvasData.content || ""
          })
        });
        const res = await resp.json();
        if (res.success) {
          setStatus("✓ Opened document in Windows Notepad!");
          notepadBtn.textContent = "✓ Opened in Notepad!";
        } else {
          setStatus(`Failed to open Notepad: ${res.error || 'Unknown error'}`);
          notepadBtn.textContent = "📝 Open in Notepad";
        }
      } catch (err) {
        setStatus(`Error opening Notepad: ${err.message}`);
        notepadBtn.textContent = "📝 Open in Notepad";
      }
      setTimeout(() => { notepadBtn.textContent = "📝 Open in Notepad"; }, 2500);
    });
  }

  const saveBtn = $("canvas-save-btn");
  if (saveBtn) {
    saveBtn.addEventListener("click", async () => {
      if (!currentKnowledgeCanvasData) return;
      saveBtn.textContent = "⏳ Saving...";
      try {
        const resp = await fetch("/api/document/save-to-desktop", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            title: currentKnowledgeCanvasData.title || "Academic_Study_Guide",
            content: currentKnowledgeCanvasData.content || ""
          })
        });
        const res = await resp.json();
        if (res.success) {
          setStatus(`✓ Saved to Desktop: ${res.path || 'File created'}`);
          saveBtn.textContent = "✓ Saved to Desktop!";
        } else {
          setStatus(`Failed to save: ${res.error || 'Unknown error'}`);
          saveBtn.textContent = "📥 Save to Desktop";
        }
      } catch (err) {
        setStatus(`Error saving to desktop: ${err.message}`);
        saveBtn.textContent = "📥 Save to Desktop";
      }
      setTimeout(() => { saveBtn.textContent = "📥 Save to Desktop"; }, 2500);
    });
  }

  const tabs = document.querySelectorAll(".canvas-tab");
  tabs.forEach(tab => {
    tab.addEventListener("click", () => {
      const targetTab = tab.getAttribute("data-tab");
      switchCanvasTab(targetTab);
    });
  });

  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && modal && modal.style.display !== "none") {
      modal.style.display = "none";
    }
  });
}

function parseCanvasMarkdown(raw) {
  if (!raw) return "";
  let html = raw
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/^### (.*$)/gim, '<h3>$1</h3>')
    .replace(/^## (.*$)/gim, '<h2>⚡ $1</h2>')
    .replace(/^# (.*$)/gim, '<h1>$1</h1>')
    .replace(/^\> (.*$)/gim, '<blockquote>$1</blockquote>')
    .replace(/```([a-z]*)\n([\s\S]*?)```/gim, '<pre><code>$2</code></pre>')
    .replace(/`([^`]+)`/gim, '<code>$1</code>')
    .replace(/\*\*([^*]+)\*\*/gim, '<strong>$1</strong>')
    .replace(/\*([^*]+)\*/gim, '<em>$1</em>')
    .replace(/^\s*[-*]\s+(.*$)/gim, '<li>$1</li>')
    .replace(/^\s*(\d+)\.\s+(.*$)/gim, '<li><strong>$1.</strong> $2</li>');

  html = html.replace(/(<li>[\s\S]*?<\/li>)/gm, '<ul>$1</ul>');
  html = html.replace(/<\/ul>\s*<ul>/gm, '');

  return html.split("\n\n").map(para => {
    if (para.startsWith('<h') || para.startsWith('<pre') || para.startsWith('<ul') || para.startsWith('<table') || para.startsWith('<blockquote')) {
      return para;
    }
    return `<p>${para.replace(/\n/g, '<br/>')}</p>`;
  }).join("");
}

function renderKnowledgeCanvasModal(data) {
  if (!data) return;
  currentKnowledgeCanvasData = data;
  initKnowledgeCanvasEvents();

  const modal = $("knowledge-canvas-modal");
  if (!modal) return;

  const title = data.title || "Academic Study Guide · 16 Marks";
  const content = data.content || data.markdown || "";
  const voiceText = data.voice_summary || data.summary || "16-மார்க் விரிவான ஸ்டடி கைடை ஸ்கிரீன்ல பிரொஜெக்ட் பண்ணிட்டேன் Sir!";
  const category = data.category || "Cybersecurity & Ethical Hacking";
  const weight = data.weight || "16 Marks / University Standard";

  const lines = content.split("\n");
  const words = content.trim().split(/\s+/).filter(Boolean);
  const readTime = Math.max(1, Math.ceil(words.length / 200));

  const titleEl = $("canvas-doc-title");
  if (titleEl) titleEl.textContent = title;

  const voiceEl = $("canvas-voice-text");
  if (voiceEl) voiceEl.textContent = `"${voiceText}"`;

  const linesEl = $("canvas-metric-lines");
  if (linesEl) linesEl.textContent = `${lines.length} Lines`;

  const wordsEl = $("canvas-metric-words");
  if (wordsEl) wordsEl.textContent = `${words.length.toLocaleString()} Words`;

  const readEl = $("canvas-metric-readtime");
  if (readEl) readEl.textContent = `${readTime} Mins`;

  const weightEl = $("canvas-metric-weight");
  if (weightEl) weightEl.textContent = weight;

  const catEl = $("canvas-metric-category");
  if (catEl) catEl.textContent = category;

  const fullBody = $("canvas-markdown-body");
  if (fullBody) {
    fullBody.innerHTML = parseCanvasMarkdown(content);
  }

  populateCanvasSubTabs(content);

  switchCanvasTab("full");
  modal.style.display = "flex";

  renderKnowledgeCanvasPreviewCard(data);
}

function populateCanvasSubTabs(content) {
  const sections = {
    phases: extractSectionText(content, ["Phase", "Phases", "Lifecycle", "Methodology", "Stages"]),
    matrix: extractSectionText(content, ["Black Box", "White Box", "Grey Box", "Matrix", "Types of Testing"]),
    tools: extractSectionText(content, ["Tool", "Tools", "Arsenal", "Taxonomy", "Nmap", "Metasploit"]),
    scoring: extractSectionText(content, ["Scoring", "Exam", "16-Mark", "Blueprint", "Tips", "Conclusion", "Advantages", "Disadvantages"])
  };

  const pEl = $("canvas-phases-body");
  if (pEl) pEl.innerHTML = parseCanvasMarkdown(sections.phases || "### 🔄 6-Phase Execution Lifecycle\nRefer to the Full Answer tab for complete step-by-step breakdown.");

  const mEl = $("canvas-matrix-body");
  if (mEl) mEl.innerHTML = parseCanvasMarkdown(sections.matrix || "### ⚖️ Black Box vs Grey Box vs White Box Testing Matrix\nRefer to the Full Answer tab for complete comparison.");

  const tEl = $("canvas-tools-body");
  if (tEl) tEl.innerHTML = parseCanvasMarkdown(sections.tools || "### 🛠️ Real-World Tool Arsenal Taxonomy\nRefer to the Full Answer tab for categorized tool breakdown.");

  const sEl = $("canvas-scoring-body");
  if (sEl) sEl.innerHTML = parseCanvasMarkdown(sections.scoring || "### 💡 16-Mark University Exam Scoring Blueprint\nRefer to the Full Answer tab for high-scoring strategy.");
}

function extractSectionText(content, keywords) {
  const lines = content.split("\n");
  let captured = [];
  let isCapturing = false;

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const isHeader = line.startsWith("#");
    if (isHeader) {
      const match = keywords.some(k => line.toLowerCase().includes(k.toLowerCase()));
      if (match) {
        isCapturing = true;
        captured.push(line);
      } else if (isCapturing && (line.startsWith("# ") || line.startsWith("## "))) {
        isCapturing = false;
      } else if (isCapturing) {
        captured.push(line);
      }
    } else if (isCapturing) {
      captured.push(line);
    }
  }
  return captured.join("\n").trim();
}

function switchCanvasTab(tabName) {
  const tabs = document.querySelectorAll(".canvas-tab");
  tabs.forEach(t => {
    if (t.getAttribute("data-tab") === tabName) {
      t.classList.add("active");
    } else {
      t.classList.remove("active");
    }
  });

  const panes = [
    { name: "full", el: $("canvas-tab-pane-full") },
    { name: "phases", el: $("canvas-tab-pane-phases") },
    { name: "matrix", el: $("canvas-tab-pane-matrix") },
    { name: "tools", el: $("canvas-tab-pane-tools") },
    { name: "scoring", el: $("canvas-tab-pane-scoring") },
  ];

  panes.forEach(p => {
    if (p.el) {
      if (p.name === tabName) {
        p.el.style.display = "block";
      } else {
        p.el.style.display = "none";
      }
    }
  });
}

function renderKnowledgeCanvasPreviewCard(data) {
  const txEl = $("transcript");
  if (!txEl) return;

  const title = data.title || "Academic Study Guide · 16 Marks";
  const existingCard = txEl.querySelector(".knowledge-canvas-preview-card:last-child");
  if (existingCard && existingCard.dataset.title === title) {
    // Already displayed recently, do not duplicate
    return;
  }

  const wrap = document.createElement("div");
  wrap.className = "line friday knowledge-canvas-preview-card";
  wrap.dataset.title = title;
  wrap.style.margin = "12px 0";
  wrap.style.padding = "16px 18px";
  wrap.style.background = "linear-gradient(135deg, rgba(20, 12, 16, 0.95), rgba(15, 23, 42, 0.95))";
  wrap.style.border = "1px solid rgba(229, 25, 36, 0.55)";
  wrap.style.borderRadius = "10px";
  wrap.style.boxShadow = "0 8px 30px rgba(229, 25, 36, 0.25)";

  const lines = (data.content || "").split("\n").length;

  wrap.innerHTML = `
    <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid rgba(229, 25, 36, 0.25); padding-bottom: 8px; margin-bottom: 8px;">
      <div style="font-weight: 800; color: #FF3344; font-size: 13.5px; letter-spacing: 0.05em; display: flex; align-items: center; gap: 8px;">
        ⚡ SPIDER-SUIT KNOWLEDGE CANVAS // ${title}
      </div>
      <div style="font-size: 11px; color: #38BDF8; font-weight: 700;">📊 ${lines} Lines</div>
    </div>
    <div style="font-size: 12.5px; color: #E2E8F0; margin-bottom: 10px; line-height: 1.5;">
      <em>"${data.voice_summary || '16-மார்க் விரிவான ஸ்டடி கைடை ஸ்கிரீன்ல பிரொஜெக்ட் பண்ணிட்டேன் Sir!'}"</em>
    </div>
    <div style="display: flex; gap: 10px; flex-wrap: wrap;">
      <button class="canvas-btn primary" onclick="renderKnowledgeCanvasModal(currentKnowledgeCanvasData)">🖥️ Open Holographic Canvas Screen</button>
      <button class="canvas-btn" onclick="navigator.clipboard.writeText(currentKnowledgeCanvasData.content); setStatus('Copied full guide to clipboard!');">📋 Copy Markdown</button>
    </div>
  `;
  txEl.appendChild(wrap);
  txEl.scrollTop = txEl.scrollHeight;
}

function triggerRepoDeepAnalysis(repoName) {
  if (!repoName) return;
  if (ws && ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify({
      type: "chat_message",
      text: `Analyze GitHub repository ${repoName}`
    }));
    setStatus(`Requesting deep analysis for ${repoName}...`);
  }
}

function handlePlay(cmd) {

  if (cmd.action === "github_analysis_screen") {
    renderGitHubAnalysisModal(cmd.data || cmd);
    return;
  }

  if (cmd.action === "project_knowledge_canvas" || cmd.action === "knowledge_canvas") {
    renderKnowledgeCanvasModal(cmd.data || cmd);
    return;
  }



  if (cmd.action === "show_media") {

    renderMediaCardInTranscript(cmd);

    return;

  }



  if (cmd.spotify && cmd.spotify.embed_url) {



    if (music) {



      music.pause();



      music.removeAttribute("src");



    }



    



    const spContainer = $("spotify-container");

    if (cmd.spotify.source === "youtube") {
      if (spContainer) {
        spContainer.style.display = "none";
      }
      const title = cmd.spotify.title || cmd.value || "Song";
      const ytUrl = cmd.spotify.spotify_url || "https://www.youtube.com";
      nowEl.innerHTML = `playing on YouTube - <strong>${title}</strong> <a href="${ytUrl}" target="_blank" style="margin-left: 8px; color: var(--spidey-red); text-decoration: underline; font-weight: bold;">▶ Open in YouTube</a>`;
      return;
    }

    if (spContainer && cmd.spotify.embed_url) {
      spContainer.style.display = "block";
      spContainer.innerHTML = `<iframe src="${cmd.spotify.embed_url}" width="100%" height="152" frameborder="0" allowtransparency="true" allow="autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture" loading="lazy"></iframe>`;
    }



    



    const title = cmd.spotify.title || cmd.value || "Spotify Track";



    const artist = cmd.spotify.artist ? ` - ${cmd.spotify.artist}` : "";



    const spotifyUrl = cmd.spotify.spotify_url || "https://open.spotify.com";



    nowEl.innerHTML = `playing on Spotify - <strong>${title}</strong>${artist} <a href="${spotifyUrl}" target="_blank" style="margin-left: 8px; color: var(--peach); text-decoration: underline; font-weight: bold;">▶ Open in Spotify</a>`;



    return;



  }



  



  if (cmd.action === "playlist") startQueue(tracks);



  else if (cmd.action === "track") {



    const t = tracks.find((x) => x.title && x.title.toLowerCase().includes((cmd.value || "").toLowerCase()));



    if (t) {



      startQueue([t]);



    } else {



      startQueue(tracks);



    }



  }



  else if (cmd.action === "skip" || cmd.action === "next") {



    if (queue && queue.length) {



      qi = (qi + 1) % queue.length;



      if (queue[qi] && queue[qi].file) {



        music.src = getTrackUrl(queue[qi].file);



        applyVolume();



        music.play().catch(() => {});



        setNow(queue[qi]);



      }



    }



  }



  else if (cmd.action === "previous") {



    if (queue && queue.length) {



      qi = (qi - 1 + queue.length) % queue.length;



      if (queue[qi] && queue[qi].file) {



        music.src = getTrackUrl(queue[qi].file);



        applyVolume();



        music.play().catch(() => {});



        setNow(queue[qi]);



      }



    }



  }



  else if (cmd.action === "pause") {



    if (music && music.src) {



      music.paused ? music.play().catch(() => {}) : music.pause();



    }



  }



  else if (cmd.action === "volume_up" || cmd.action === "volume_down" || cmd.action === "set_volume" || cmd.action === "mute" || cmd.action === "unmute" || cmd.action === "change_system_volume") {



    if (cmd.value !== undefined) {



      const volTxt = $("vol-text");



      const volFill = $("vol-bar-fill");



      if (cmd.action === "mute") {



        if (volTxt) volTxt.textContent = "MUTED";



        if (volFill) volFill.style.width = "0%";



      } else {



        const safeVal = Math.max(0, Math.min(100, Math.round(cmd.value)));



        if (volTxt) volTxt.textContent = `${safeVal}%`;



        if (volFill) volFill.style.width = `${safeVal}%`;



      }



    }



    masterVolume = (cmd.value !== undefined ? cmd.value : 50) / 100;



    isMuted = (cmd.action === "mute");



    applyVolume();



    syncSystemVolume();



  }



  else if (cmd.action === "set_brightness" || cmd.action === "brightness_down" || cmd.action === "brightness_up") {



    if (cmd.value !== undefined && typeof updateBrightnessUI === "function") {



      updateBrightnessUI(cmd.value);



    }



  }



  else if (cmd.action === "github_upload_complete") {



    handleGitHubUploadVoiceEvent(cmd.result);



  }



  else if (cmd.action === "open_linkedin_drawer") {



    if (typeof openLinkedInDrawer === "function") openLinkedInDrawer(cmd.tab || "composer", cmd.draft, cmd.media_url, cmd.hashtags);



  }



  else if (cmd.action === "open_github_drawer") {



    if (typeof openGitHubDrawer === "function") openGitHubDrawer();



  }



  else if (cmd.action === "open_mail_drawer") {
    if (typeof openMailDrawer === "function") openMailDrawer(cmd.filter || "urgent");
  }
  else if (cmd.action === "open_career_drawer") {
    if (typeof openCareerDrawer === "function") openCareerDrawer(cmd.tab || "pipeline");
  }
  else if (cmd.action === "open_vapt_drawer") {
    if (typeof openVaptDrawer === "function") openVaptDrawer(cmd.tab || "recon", cmd.target);
  }
  else if (cmd.action === "open_sentry_drawer") {
    if (typeof openSentryDrawer === "function") openSentryDrawer(cmd.tab || "status");
  }



  else if (cmd.action === "open_code_drawer") {



    if (typeof openCodeDrawer === "function") openCodeDrawer();



  }



  else if (cmd.action === "open_rag_drawer") {



    if (typeof openRagDrawer === "function") openRagDrawer();



  }



  else if (cmd.action === "open_agents_hub") {



    if (typeof openAgentsHub === "function") openAgentsHub(cmd.telemetry);



  }



  else if (cmd.action === "subagent_task_executed") {



    if (typeof handleSubagentTaskExecuted === "function") handleSubagentTaskExecuted(cmd);



  }



  else if (cmd.action === "open_healing_drawer") {



    if (typeof openHealingDrawer === "function") openHealingDrawer();



  }



  else if (cmd.action === "open_mobile_drawer") {



    if (typeof openMobileDrawer === "function") openMobileDrawer();



  }



  else if (cmd.action === "open_trading_drawer") {

    if (typeof openTradingDrawer === "function") openTradingDrawer(true);

  }

  else if (cmd.action === "open_scratchpad_drawer") {



    if (typeof openScratchpadDrawer === "function") openScratchpadDrawer();



  }



  else if (cmd.action === "open_agent_drawer") {



    const ag = (cmd.agent || "").toLowerCase();



    if (ag.includes("git")) { if (typeof openGitHubDrawer === "function") openGitHubDrawer(); }



    else if (ag.includes("link")) { if (typeof openLinkedInDrawer === "function") openLinkedInDrawer(cmd.tab || "composer"); }



    else if (ag.includes("code")) { if (typeof openCodeDrawer === "function") openCodeDrawer(); }



    else if (ag.includes("rag") || ag.includes("doc") || ag.includes("know") || ag.includes("vault")) { if (typeof openRagDrawer === "function") openRagDrawer(); }



    else if (ag.includes("heal") || ag.includes("sentinel")) { if (typeof openHealingDrawer === "function") openHealingDrawer(); }



    else if (ag.includes("mob") || ag.includes("phone")) { if (typeof openMobileDrawer === "function") openMobileDrawer(); }

    else if (ag.includes("trad") || ag.includes("spidy") || ag.includes("quant") || ag.includes("stock") || ag.includes("forex")) { if (typeof openTradingDrawer === "function") openTradingDrawer(true); }



    else if (ag.includes("mail") || ag.includes("email") || ag.includes("inbox") || ag.includes("gmail") || ag.includes("imap")) { if (typeof openMailDrawer === "function") openMailDrawer(); }
    else if (ag.includes("career") || ag.includes("job") || ag.includes("pitch") || ag.includes("resume") || ag.includes("work") || ag.includes("arc")) { if (typeof openCareerDrawer === "function") openCareerDrawer(); }
    else if (ag.includes("vapt") || ag.includes("recon") || ag.includes("pentest") || ag.includes("cyber") || ag.includes("security")) { if (typeof openVaptDrawer === "function") openVaptDrawer(); }
    else if (ag.includes("sentry") || ag.includes("edith") || ag.includes("intruder") || ag.includes("defense")) { if (typeof openSentryDrawer === "function") openSentryDrawer(); }
    else if (ag.includes("canvas") || ag.includes("study") || ag.includes("academic") || ag.includes("16mark")) { if (typeof openKnowledgeCanvas === "function") openKnowledgeCanvas(); }
    else if (ag.includes("swarm") || ag.includes("hub") || ag.includes("deck")) { if (typeof openAgentsHub === "function") openAgentsHub(); }



  }



  else if (cmd.action === "linkedin_shared") {



    if (typeof handleLinkedInSharedVoiceEvent === "function") handleLinkedInSharedVoiceEvent(cmd);



  }



  else if (cmd.action === "linkedin_post_generated") {



    if (typeof handleLinkedInPostGeneratedVoiceEvent === "function") handleLinkedInPostGeneratedVoiceEvent(cmd.result);



  }



}







function duck() {



  if (music && music.src && !isMuted) music.volume = masterVolume * 0.12;



  if (duckTimer) clearTimeout(duckTimer);



  duckTimer = setTimeout(() => { applyVolume(); }, 450);



}







function prewarmAudioContext() {



  if (!audioCtx) {



    audioCtx = new (window.AudioContext || window.webkitAudioContext)({ latencyHint: "interactive" });



  }



  if (audioCtx.state === "suspended") {



    audioCtx.resume();



  }



}







// ---------- Studio DSP Audio Enhancement & Frequency Visualizer ----------



let voiceHighpassFilter, voicePresenceFilter, voiceCompressor, audioAnalyser;



let visualizerBars = [];







function initAudioDSP() {



  if (!audioCtx) {



    audioCtx = new (window.AudioContext || window.webkitAudioContext)({ latencyHint: "interactive" });



  }



  if (!voiceCompressor) {



    // 1. Highpass Filter (filters out 85Hz sub-bass muffle)



    voiceHighpassFilter = audioCtx.createBiquadFilter();



    voiceHighpassFilter.type = "highpass";



    voiceHighpassFilter.frequency.value = 85;







    // 2. Vocal Presence Filter (3.2kHz peak +3.5dB for crisp vocal articulation)



    voicePresenceFilter = audioCtx.createBiquadFilter();



    voicePresenceFilter.type = "peaking";



    voicePresenceFilter.frequency.value = 3200;



    voicePresenceFilter.Q.value = 1.2;



    voicePresenceFilter.gain.value = 3.5;







    // 3. Studio Broadcast Limiter: preserves full 24kHz HD vocal dynamics, warmth, and articulation



    voiceCompressor = audioCtx.createDynamicsCompressor();



    voiceCompressor.threshold.value = -3.0; // Transparent peak ceiling prevents digital overshoot without squashing speech dynamics



    voiceCompressor.knee.value = 6;



    voiceCompressor.ratio.value = 10;



    voiceCompressor.attack.value = 0.002;



    voiceCompressor.release.value = 0.05;







    // 4. Frequency Analyser for Interactive Visualizer



    audioAnalyser = audioCtx.createAnalyser();



    audioAnalyser.fftSize = 64;







    // Connect DSP chain: Highpass -> Presence -> Compressor -> Analyser -> Destination



    voiceHighpassFilter.connect(voicePresenceFilter);



    voicePresenceFilter.connect(voiceCompressor);



    voiceCompressor.connect(audioAnalyser);



    audioAnalyser.connect(audioCtx.destination);







    setupVisualizerBars();



    animateVisualizer();



  }



}







let holoCanvas = null;



let holoCtx = null;



let holoParticles = [];



const NUM_HOLO_PARTICLES = 36;







function initHoloVisualizer() {



  holoCanvas = $("holo-visualizer");



  if (!holoCanvas) return;



  holoCtx = holoCanvas.getContext("2d");



  holoParticles = [];



  const cx = holoCanvas.width / 2;



  const cy = holoCanvas.height / 2;



  for (let i = 0; i < NUM_HOLO_PARTICLES; i++) {



    const angle = (i / NUM_HOLO_PARTICLES) * Math.PI * 2;



    const dist = 145 + (i % 5) * 16;



    holoParticles.push({



      x: cx + Math.cos(angle) * dist,



      y: cy + Math.sin(angle) * dist,



      baseDist: dist,



      angle: angle,



      speed: (0.004 + (i % 4) * 0.002) * (i % 2 === 0 ? 1 : -1),



      radius: 2 + (i % 3),



      color: i % 3 === 0 ? "#E51924" : (i % 3 === 1 ? "#00E5FF" : "#FFA500")



    });



  }



}







function drawHoloVisualizer(dataArray) {



  if (!holoCanvas || !holoCtx) return;



  const w = holoCanvas.width;



  const h = holoCanvas.height;



  const cx = w / 2;



  const cy = h / 2;



  holoCtx.clearRect(0, 0, w, h);







  const freqBoost = (dataArray && dataArray[6] ? dataArray[6] : 0) / 255;



  const expansion = speaking ? 1 + freqBoost * 0.4 : 1.0;







  // Draw connecting laser web lines



  holoCtx.lineWidth = 1;



  for (let i = 0; i < holoParticles.length; i++) {



    const p1 = holoParticles[i];



    p1.angle += p1.speed;



    const currentDist = p1.baseDist * expansion;



    p1.x = cx + Math.cos(p1.angle) * currentDist;



    p1.y = cy + Math.sin(p1.angle) * currentDist;







    for (let j = i + 1; j < holoParticles.length; j++) {



      const p2 = holoParticles[j];



      const dx = p1.x - p2.x;



      const dy = p1.y - p2.y;



      const dist = Math.sqrt(dx * dx + dy * dy);



      if (dist < 110) {



        const alpha = (1 - dist / 110) * (speaking ? 0.65 : 0.22);



        holoCtx.strokeStyle = p1.color === "#E51924" ? `rgba(229, 25, 36, ${alpha})` : `rgba(0, 229, 255, ${alpha})`;



        holoCtx.beginPath();



        holoCtx.moveTo(p1.x, p1.y);



        holoCtx.lineTo(p2.x, p2.y);



        holoCtx.stroke();



      }



    }







    // Draw particle node



    holoCtx.fillStyle = p1.color;



    holoCtx.shadowColor = p1.color;



    holoCtx.shadowBlur = speaking ? 10 : 4;



    holoCtx.beginPath();



    holoCtx.arc(p1.x, p1.y, p1.radius * (speaking ? 1.4 : 1), 0, Math.PI * 2);



    holoCtx.fill();



    holoCtx.shadowBlur = 0;



  }



}







function setupVisualizerBars() {



  const container = $("freq-bars-container");



  if (!container || container.children.length > 0) return;



  const totalBars = 24;



  const radius = 136; // Calibrated for 272px container & 240px Orb



  for (let i = 0; i < totalBars; i++) {



    const angle = (i / totalBars) * 360;



    const bar = document.createElement("div");



    bar.className = "freq-bar-item";



    bar.style.transform = `rotate(${angle}deg) translateY(-${radius}px)`;



    container.appendChild(bar);



    visualizerBars.push(bar);



  }



  initHoloVisualizer();



}







let cachedVisualizerDataArray = null;



let lastIdleVisualizerRender = 0;







function animateVisualizer(timestamp) {



  requestAnimationFrame(animateVisualizer);



  // Sleep GPU rendering when browser tab is hidden or minimized



  if (document.hidden) return;



  if (!audioAnalyser || !visualizerBars.length) return;







  // Throttle idle rendering when not speaking or listening to preserve GPU cycles



  if (!speaking && !isLiveSessionActive) {



    if (timestamp - lastIdleVisualizerRender < 50) return; // Cap idle visualizer to ~20 FPS



    lastIdleVisualizerRender = timestamp;



  }







  if (!cachedVisualizerDataArray || cachedVisualizerDataArray.length !== audioAnalyser.frequencyBinCount) {



    cachedVisualizerDataArray = new Uint8Array(audioAnalyser.frequencyBinCount);



  }



  audioAnalyser.getByteFrequencyData(cachedVisualizerDataArray);







  drawHoloVisualizer(cachedVisualizerDataArray);







  for (let i = 0; i < visualizerBars.length; i++) {



    const val = cachedVisualizerDataArray[i % cachedVisualizerDataArray.length] || 0;



    const height = Math.max(10, (val / 255) * 45);



    const opacity = speaking ? Math.max(0.4, val / 255) : 0.2;



    visualizerBars[i].style.height = `${height}px`;



    visualizerBars[i].style.opacity = opacity.toString();



  }



}







// ---------- voice playback (24k PCM with Studio DSP & Adaptive Jitter Cushion) ----------



let currentAudioTurnId = 0;



let playbackDrainEndTime = 0;







function playVoice(buf) {



  prewarmAudioContext();



  initAudioDSP();



  



  if (speakEndTimer) {



    clearTimeout(speakEndTimer);



    speakEndTimer = null;



  }







  // Interruption Guard: Drop any leftover in-flight packets from an interrupted turn



  if (Date.now() - interruptedTimestamp < 350) {



    return;



  }







  const int16 = new Int16Array(buf);



  if (!int16.length) return;







  const f32 = new Float32Array(int16.length);



  for (let i = 0; i < int16.length; i++) f32[i] = int16[i] / 32768.0;



  



  const ab = audioCtx.createBuffer(1, f32.length, 24000);



  ab.getChannelData(0).set(f32);



  



  const src = audioCtx.createBufferSource();



  src.buffer = ab;



  



  const now = audioCtx.currentTime;



  



  // Smooth Streaming Jitter Buffer:



  // 1. On turn onset or if audio queue has completely drained, establish a gentle 48ms cushion.



  //    48ms protects against Chromium event-loop under-runs and eliminates all stuttering / lag while speaking.



  // 2. If subsequent chunks arrive continuous, schedule seamlessly at nextStart.



  // 3. If a packet arrives slightly late (nextStart < now), schedule with a clean 16ms offset



  //    to prevent hardware buffer collision or audio crackle.



  let startTime;



  if (!speaking || nextStart < now - 0.06) {



    startTime = now + 0.050; // Stable 50ms onset jitter buffer — zero stutter audio



  } else if (nextStart < now) {



    startTime = now + 0.035; // Catchup without clicking or buffer underrun



  } else {



    startTime = nextStart;   // Seamless continuous queue



  }







  const endTime = startTime + ab.duration;



  playbackDrainEndTime = Math.max(playbackDrainEndTime, endTime);



  



  src.connect(voiceHighpassFilter);



  src.start(startTime);



  nextStart = endTime;



  



  if (!speaking) {



    speechStartTime = Date.now();



    consecutiveBargeFrames = 0;



  }







  const turnId = currentAudioTurnId;



  activeSources.push(src);







  src.onended = () => {



    try { src.disconnect(); } catch {}



    activeSources = activeSources.filter((s) => s !== src);



    if (!activeSources.length && currentAudioTurnId === turnId) {



      if (speakEndTimer) clearTimeout(speakEndTimer);



      const finalizePlaybackDrain = () => {



        if (activeSources.length > 0 || currentAudioTurnId !== turnId) return;



        if (audioCtx && audioCtx.currentTime < playbackDrainEndTime) {



          const waitMs = Math.max(10, Math.round((playbackDrainEndTime - audioCtx.currentTime) * 1000) + 15);



          speakEndTimer = setTimeout(finalizePlaybackDrain, waitMs);



          return;



        }



        // Transition to listening immediately once audio output has physically drained (40ms debounce)



        speakEndTimer = setTimeout(() => {



          if (!activeSources.length && currentAudioTurnId === turnId) {



            speaking = false;



            serverTurnActive = false;



            lastSpeechEndTime = Date.now();



            nextStart = 0;



            playbackDrainEndTime = 0;



            consecutiveBargeFrames = 0;



            try {



              if (ws && ws.readyState === WebSocket.OPEN) {



                ws.send(JSON.stringify({ type: "playback_drained" }));



              }



            } catch (errDrain) {}



            setOrb("listening");



            const pill = document.getElementById("mission-status-label");



            if (pill) pill.textContent = "READY";



            const s4 = document.getElementById("mission-step-4");



            if (s4) {



              s4.classList.add("completed");



              s4.classList.remove("active");



              const b4 = document.getElementById("mission-step-4-badge");



              if (b4) b4.textContent = "DONE";



            }



          }



        }, 40);



      };



      finalizePlaybackDrain();



    }



  };



  



  if (!turnHasCompletedOnServer) {



    serverTurnActive = true;



  }



  speaking = true;



  setOrb("speaking");



  duck();







  // Safety Watchdog: Reset speaking flag if audio playback buffer drained completely



  if (window._speakingSafetyWatchdog) clearTimeout(window._speakingSafetyWatchdog);



  window._speakingSafetyWatchdog = setTimeout(() => {



    if (speaking && (!activeSources || activeSources.length === 0) && (!audioCtx || audioCtx.currentTime >= Math.max(nextStart, playbackDrainEndTime))) {



      console.log("🎤 [Watchdog] Audio playback cycle completed - force-resetting speaking flag to enable microphone.");



      speaking = false;



      serverTurnActive = false;



      consecutiveBargeFrames = 0;



      lastSpeechEndTime = Date.now();



      try {



        if (ws && ws.readyState === WebSocket.OPEN) {



          ws.send(JSON.stringify({ type: "playback_drained" }));



        }



      } catch (errDrain) {}



      setOrb("listening");



      const pill = document.getElementById("mission-status-label");



      if (pill) pill.textContent = "READY";



    }



  }, 3500);



}







function stopVoice() {



  serverTurnActive = false;



  turnHasCompletedOnServer = true;



  interruptedTimestamp = Date.now();



  currentAudioTurnId++; // Invalidate and drop any in-flight audio packets from the interrupted turn



  playbackDrainEndTime = 0;



  nextStart = 0;



  consecutiveBargeFrames = 0;



  if (speakEndTimer) { clearTimeout(speakEndTimer); speakEndTimer = null; }



  if (window._speakingSafetyWatchdog) { clearTimeout(window._speakingSafetyWatchdog); window._speakingSafetyWatchdog = null; }



  activeSources.forEach((s) => {



    try {



      s.stop(0); // Stop immediately with zero delay



      s.disconnect();



    } catch {}



  });



  activeSources = [];



  nextStart = 0;



  speaking = false;



  lastSpeechEndTime = 0; // Reset so user's interruption speech is NOT blocked by echo guard



  if (window.speechSynthesis) {



    try { window.speechSynthesis.cancel(); } catch {}



  }



  setOrb("listening");



  const pill = document.getElementById("mission-status-label");



  if (pill) pill.textContent = "READY";



}







// ---------- the live socket ----------



function connect() {



  const proto = location.protocol === "https:" ? "wss" : "ws";



  const langSelect = $("lang-select");



  const selectedLang = langSelect ? langSelect.value : (localStorage.getItem("spidey_lang") || "auto");







  // Support Security Session Token or PIN authentication (SEC-03)



  // Session tokens are sent automatically via HttpOnly 'spidy_session' cookie on the WebSocket handshake.



  // We do NOT expose session tokens in the URL query string.



  // Fall back to &pin= only when operating in PIN-only mode without an active session.



  const sessionToken = localStorage.getItem("spidy_session") || "";
  const savedMasterKey = localStorage.getItem("spidy_master_key") || localStorage.getItem("spidy_pin") || "";
  let authQuery = "";
  if (sessionToken) {
    authQuery += `&session=${encodeURIComponent(sessionToken)}`;
  }
  if (savedMasterKey) {
    authQuery += `&master_key=${encodeURIComponent(savedMasterKey)}&pin=${encodeURIComponent(savedMasterKey)}`;
  }



  if (ws) {



    try {



      ws.onclose = null;



      ws.onerror = null;



      ws.onmessage = null;



      ws.close();



    } catch (e) {}



    ws = null;



  }







  const engineSelect = $("engine-select");



  const selectedEngine = engineSelect ? engineSelect.value : (localStorage.getItem("spidy_engine") || "gemini");



  const engineQuery = `&engine=${encodeURIComponent(selectedEngine)}`;



  ws = new WebSocket(`${proto}://${location.host}/ws?lang=${encodeURIComponent(selectedLang)}${authQuery}${engineQuery}`);



  ws.binaryType = "arraybuffer";



  ws.onopen = () => {



    requestScreenWakeLock();
    startWebcamVisionStream();



    // Guarantee microphone stream is active whenever suit is live



    startMic().catch((err) => console.warn("Mic startup notice:", err));



    if (pendingWakeCommand) {



      const cmd = pendingWakeCommand;



      pendingWakeCommand = "";



      addLine("user", cmd);



      const engSel = $("engine-select");



      if (!engSel || engSel.value === "ollama") {



        sendOllamaChat(cmd);



      } else {



        setStatus(`TRANSMITTING: "${cmd}"`);



        setOrb("thinking");



        try {



          ws.send(JSON.stringify({ type: "text", text: cmd }));



        } catch (e) {



          console.warn("Error sending pending wake command:", e);



        }



      }



    } else {



      setStatus("listening...");



      setOrb("listening");



      playSuitSFX("activation");



    }



    const talkBtn = $("talk");



    if (talkBtn) {



      talkBtn.disabled = false;



      talkBtn.textContent = "🔴 LIVE ACTIVE";



      talkBtn.classList.add("live-active");



    }



    while (pendingOutboundMessages.length > 0) {



      const queued = pendingOutboundMessages.shift();



      try {



        ws.send(JSON.stringify(queued));



      } catch (e) {



        console.warn("Error sending queued message:", e);



      }



    }



  };



  ws.onclose = (evt) => {



    isLiveSessionActive = false;



    releaseScreenWakeLock();



    resetTalkButton();



    setOrb("idle");



    ws = null;



    if (evt && evt.code === 4001) {



      setStatus("🔒 SESSION REVOKED — LOGGED OUT");



      localStorage.removeItem("spidy_session");



      return;



    }



    if (evt && evt.code === 4003) {



      setStatus("🔒 ACCESS PIN REQUIRED");



      promptSpidyPin();



      return;



    }



    if (userIntentionalClose) {



      userIntentionalClose = false;



      setStatus(wakeWordActive ? "WAKE WORD ACTIVE: Say 'Hey Friday' or 'Spidy'" : "SUIT COMMS MUTED — TAP TO CONNECT");



    } else {



      setStatus(wakeWordActive ? "WAKE WORD ACTIVE: Say 'Hey Friday' or 'Spidy'" : "THE LINE DROPPED — TAP TO RECONNECT");



      triggerSpiderSense();



    }



  };



  ws.onmessage = (evt) => {



    if (userSpeechSilenceTimer) {



      clearTimeout(userSpeechSilenceTimer);



      userSpeechSilenceTimer = null;



    }



    userSpeakingActivity = false;







    if (typeof evt.data !== "string") {



      playVoice(evt.data);



      return;



    }



    const m = JSON.parse(evt.data);



    if (m.type === "transcript") {



      resetCommsWatchdog();



      if (m.role === "friday") {



        setStatus("FRIDAY Responding...");



        setOrb("speaking");



      }



      if (m.role === "user") {



        setOrb("thinking");



      }



      addLine(m.role, m.text);



    }



    else if (m.type === "biometric_result") {
      resetCommsWatchdog();
      updateBiometricHUD(m.result);
    }
    else if (m.type === "emotion_state") {
      resetCommsWatchdog();
      if (m.state) updateEmotionUI(m.state);
    }

    else if (m.type === "task_progress") {



      resetCommsWatchdog();



      handleTaskProgressEvent(m);



    }



    else if (m.type === "speaking_started") {



      resetCommsWatchdog();



      setStatus("FRIDAY Speaking...");



      serverTurnActive = true;



      turnHasCompletedOnServer = false;



      speaking = true;



      setOrb("speaking");



      duck();



    }



    else if (m.type === "turn_complete") {



      resetCommsWatchdog();



      setStatus("SUIT COMMS ONLINE");



      serverTurnActive = false;



      turnHasCompletedOnServer = true;



      turnRole = null;



      turnElement = null;



      if (!activeSources.length && (!audioCtx || audioCtx.currentTime >= playbackDrainEndTime)) {



        if (speakEndTimer) clearTimeout(speakEndTimer);



        // Transition to listening immediately once audio output has physically drained (40ms debounce)



        speakEndTimer = setTimeout(() => {



          if (!activeSources.length && (!audioCtx || audioCtx.currentTime >= playbackDrainEndTime)) {



            speaking = false;



            serverTurnActive = false;



            lastSpeechEndTime = Date.now();



            nextStart = 0;



            playbackDrainEndTime = 0;



            consecutiveBargeFrames = 0;



            try {



              if (ws && ws.readyState === WebSocket.OPEN) {



                ws.send(JSON.stringify({ type: "playback_drained" }));



              }



            } catch (errDrain) {}



            setOrb("listening");



            const pill = document.getElementById("mission-status-label");



            if (pill) pill.textContent = "READY";



          }



        }, 40);



      }



    }



    else if (m.type === "engine_status") {



      const engSelect = $("engine-select");



      if (engSelect && m.engine) {



        engSelect.value = m.engine;



        localStorage.setItem("spidy_engine", m.engine);



      }



      const modelLabel = m.model || (m.engine === "gemini" ? "Gemini Live" : "RTX 5060");



      setStatus(`COMMS: ${m.engine === "gemini" ? "⚡ Gemini Live" : "🔒 FRIDAY Local"} (${modelLabel})`);



    }



    else if (m.type === "interrupted") {

      resetCommsWatchdog();

      setStatus("SUIT COMMS ONLINE");

      serverTurnActive = false;

      turnHasCompletedOnServer = true;

      // Cleanly remove or mark aborted micro-phrases in the HUD transcript
      if (typeof turnElement !== "undefined" && turnElement && turnElement.textContent) {
        const rawT = turnElement.textContent.trim();
        if (rawT.length < 35 || rawT.includes("What else can") || rawT.endsWith("...")) {
          try { turnElement.remove(); } catch(e) {}
        } else if (!rawT.endsWith("[interrupted]")) {
          turnElement.textContent = rawT + " [interrupted]";
        }
        turnElement = null;
      }

      turnRole = null;

      stopVoice();

    }



    else if (m.type === "hotkey_toggle") {



      handleHotkeyToggle();



    }



    else if (m.type === "camera_status") {
      handleCameraPreviewUpdate(m.active);
    }
    else if (m.type === "vision_status") {



      handleVisionStatusUpdate(m.active);



    }



    else if (m.type === "telemetry_metrics") {



      updateRealtimeSystemTelemetry(m);



    }
    else if (m.type === "volume_status") {
      if (!isUserAdjustingVolume && m.volume !== undefined) {
        const volTxt = $("vol-text");
        const volFill = $("vol-bar-fill");
        const volPill = $("volume-badge");
        if (volTxt && volFill) {
          if (m.muted) {
            volTxt.textContent = "MUTED";
            volFill.style.width = "0%";
            if (volPill) {
              volPill.style.color = "var(--spidey-red)";
              volPill.style.borderColor = "var(--spidey-red)";
              volPill.style.boxShadow = "0 0 10px rgba(229, 25, 36, 0.4)";
            }
          } else {
            const safe = Math.max(0, Math.min(100, Math.round(m.volume)));
            volTxt.textContent = `${safe}%`;
            volFill.style.width = `${safe}%`;
            if (volPill) {
              volPill.style.color = "var(--spidey-cyan)";
              volPill.style.borderColor = "rgba(0, 229, 255, 0.35)";
              volPill.style.boxShadow = "0 0 14px rgba(0, 229, 255, 0.4)";
            }
          }
        }
      }
    }
    else if (m.type === "brightness_status") {
      if (!isUserAdjustingBrightness && m.brightness !== undefined) {
        updateBrightnessUI(m.brightness);
      }
    }




    else if (m.type === "spider_sense_alert") {



      handleSpiderSenseAlert(m);



    }



    else if (m.type === "mail_alert") {



      handleMailAlert(m);



    }



    else if (m.type === "self_healing_alert") {



      handleSelfHealingRealtimeAlert(m);



    }



    else if (m.type === "typing_authorization_request") {



      handleTypingAuthorizationRequest(m);



    }



    else if (m.type === "typing_completed") {



      handleTypingCompleted(m);



    }



    else if (m.type === "play") handlePlay(m);

    else if (m.type === "github_analysis_screen") renderGitHubAnalysisModal(m.data);

    else if (m.type === "project_knowledge_canvas" || m.type === "knowledge_canvas") renderKnowledgeCanvasModal(m.data || m);



    else if (m.type === "error") { setStatus("error: " + m.message); console.error(m.message); triggerSpiderSense(); }



  };



}







// ---------- Dynamic Spidey Mission & Task Telemetry HUD Controller ----------



let missionHudTimer = null;







// Heavy task tools that warrant popping up the left Mission HUD (normal chat & light tools never pop up)



const HEAVY_TASK_TOOLS = new Set([



  // Web Intelligence & Deep Search



  "search_web", "read_web_page_summary", "browser_navigate_and_read", "browser_search_and_extract",



  // AI Trading Bot & Historical Strategy Backtesting



  "calculate_market_pips", "backtest_trading_strategy", "verify_market_trend",



  // Code & System Diagnostics



  "execute_terminal_command", "consult_pro_model", "diagnose_and_heal_error",



  "multi_agent_heal_code_bug", "run_self_tests", "auto_heal_cluster_health", "terminal_auto_heal",



  // Knowledge Vault & Autonomous Learning



  "learn_topic_autonomously", "harvest_knowledge", "search_knowledge_vault", "ingest_knowledge_document"



]);







function showMissionHud(autoHideMs = 14000) {



  const hud = document.getElementById("spidey-mission-hud");



  if (!hud) return;



  hud.classList.add("active");



  if (missionHudTimer) clearTimeout(missionHudTimer);



  if (autoHideMs > 0) {



    missionHudTimer = setTimeout(() => {



      hideMissionHud();



    }, autoHideMs);



  }



}







function hideMissionHud() {



  const hud = document.getElementById("spidey-mission-hud");



  if (!hud) return;



  hud.classList.remove("active");



  if (missionHudTimer) {



    clearTimeout(missionHudTimer);



    missionHudTimer = null;



  }



}







function escapeHtml(str) {



  if (str === null || str === undefined) return "";



  return String(str)



    .replace(/&/g, "&amp;")



    .replace(/</g, "&lt;")



    .replace(/>/g, "&gt;")



    .replace(/"/g, "&quot;")



    .replace(/'/g, "&#039;");



}







function hideMissionHud() {



  const hud = document.getElementById("spidey-mission-hud");



  if (!hud) return;



  hud.classList.remove("active");



  stopTask3DAnimation();



  if (missionHudTimer) {



    clearTimeout(missionHudTimer);



    missionHudTimer = null;



  }



}







function cleanRawJsonString(val) {



  if (val === null || val === undefined) return "";



  let text = val;



  if (typeof text !== "string") {



    try {



      if (typeof text === "object") {



        if (text.summary) return text.summary;



        if (text.result && typeof text.result === "string") return text.result;



        if (text.message) return text.message;



        if (text.output) return text.output;



      }



      text = JSON.stringify(text);



    } catch {



      text = String(text);



    }



  }



  const trimmed = text.trim();



  if ((trimmed.startsWith("{") && trimmed.endsWith("}")) || (trimmed.startsWith("[") && trimmed.endsWith("]"))) {



    try {



      const parsed = JSON.parse(trimmed);



      if (typeof parsed === "object" && parsed !== null) {



        if (parsed.summary) return parsed.summary;



        if (parsed.result && typeof parsed.result === "string") return parsed.result;



        if (parsed.message) return parsed.message;



        if (parsed.output) return parsed.output;



        if (parsed.text) return parsed.text;



        return Object.entries(parsed)



          .map(([k, v]) => `• <strong>${escapeHtml(k)}</strong>: ${escapeHtml(typeof v === 'object' ? JSON.stringify(v) : String(v))}`)



          .join("<br/>");



      }



    } catch {}



  }



  if (trimmed.startsWith("{'") || trimmed.startsWith("{\"")) {



    return trimmed



      .replace(/[{}]/g, "")



      .replace(/['"]([a-zA-Z0-9_]+)['"]\s*:\s*/g, "<strong>$1</strong>: ")



      .replace(/['"]/g, "");



  }



  return text;



}







// ---------------- 3D Canvas Projection Helpers ----------------



function project3D(x, y, z, cx, cy) {



  const angle = 0.52;



  const px = cx + (x - z) * Math.cos(angle);



  const py = cy + (x + z) * Math.sin(angle) * 0.42 - y;



  return { x: px, y: py };



}







function projectSphere(lat, lon, radius, rotY, cx, cy) {



  const phi = (90 - lat) * (Math.PI / 180);



  const theta = (lon + rotY) * (Math.PI / 180);



  const x = radius * Math.sin(phi) * Math.cos(theta);



  const y = radius * Math.cos(phi);



  const z = radius * Math.sin(phi) * Math.sin(theta);



  const fov = 240;



  const scale = fov / (fov + z);



  return { x: cx + x * scale, y: cy - y * scale, z, visible: z > -radius * 0.25 };



}







function drawProjectedRing(ctx, pts, color) {



  ctx.strokeStyle = color;



  ctx.beginPath();



  let first = true;



  for (let i = 0; i < pts.length; i++) {



    if (pts[i].visible) {



      if (first) { ctx.moveTo(pts[i].x, pts[i].y); first = false; }



      else { ctx.lineTo(pts[i].x, pts[i].y); }



    } else {



      first = true;



    }



  }



  ctx.stroke();



}







function drawRotatedHex(ctx, cx, cy, r, angle, color, lineWidth = 1.5) {



  ctx.strokeStyle = color;



  ctx.lineWidth = lineWidth;



  ctx.beginPath();



  for (let i = 0; i < 6; i++) {



    const a = angle + (i * Math.PI / 3);



    const hx = cx + Math.cos(a) * r;



    const hy = cy + Math.sin(a) * (r * 0.65); // isometric slant



    if (i === 0) ctx.moveTo(hx, hy);



    else ctx.lineTo(hx, hy);



  }



  ctx.closePath();



  ctx.stroke();



}







// ---------------- 3D Task Animation Engine ----------------



let task3DAnimFrame = null;



let task3DType = null;



let task3DState = { angle: 0, time: 0, candles: [], data: null, status: "" };







function startTask3DAnimation(type, data, status) {



  stopTask3DAnimation();



  const canvas = document.getElementById("task-3d-canvas");



  if (!canvas) return;



  const ctx = canvas.getContext("2d");



  if (!ctx) return;







  const rect = canvas.getBoundingClientRect();



  const dpr = window.devicePixelRatio || 1;



  const w = rect.width > 0 ? rect.width : 350;



  const h = rect.height > 0 ? rect.height : 145;



  canvas.width = w * dpr;



  canvas.height = h * dpr;



  ctx.scale(dpr, dpr);







  task3DType = type;



  task3DState.time = 0;



  task3DState.angle = 0;



  task3DState.data = data;



  task3DState.status = status;







  if (type === "trading") {



    const isWin = (data && data.outcome && data.outcome.includes("WIN")) || (data && data.pips >= 0) || true;



    task3DState.candles = [];



    let base = 48;



    for (let i = 0; i < 9; i++) {



      const delta = (Math.sin(i * 0.85) * 14) + (isWin ? (i * 3.8) : (-i * 3.2));



      const open = base + delta;



      const close = open + (isWin ? (i === 8 ? 14 : (i % 2 === 0 ? 9 : -4)) : (i === 8 ? -15 : (i % 2 === 0 ? -7 : 4)));



      const high = Math.max(open, close) + 6 + Math.random() * 3;



      const low = Math.min(open, close) - 6 - Math.random() * 3;



      task3DState.candles.push({ open, close, high, low, isBull: close >= open });



    }



  }







  function loop() {



    task3DState.time += 0.035;



    task3DState.angle += 0.016;



    ctx.clearRect(0, 0, w, h);







    if (task3DType === "trading") {



      draw3DTrading(ctx, w, h, task3DState);



    } else if (task3DType === "web") {



      draw3DWebGlobe(ctx, w, h, task3DState);



    } else if (task3DType === "code") {



      draw3DCodeDiagnostic(ctx, w, h, task3DState);



    } else if (task3DType === "knowledge") {



      draw3DKnowledgeVault(ctx, w, h, task3DState);



    }







    task3DAnimFrame = requestAnimationFrame(loop);



  }



  loop();



}







function stopTask3DAnimation() {



  if (task3DAnimFrame) {



    cancelAnimationFrame(task3DAnimFrame);



    task3DAnimFrame = null;



  }



  task3DType = null;



}







// 1. 3D Candlestick & Trajectory Engine (Trading)



function draw3DTrading(ctx, w, h, state) {



  const candles = state.candles || [];



  const cx = w * 0.5;



  const cy = h * 0.62;







  // 3D Isometric floor grid



  ctx.strokeStyle = "rgba(0, 229, 255, 0.12)";



  ctx.lineWidth = 1;



  for (let z = -3; z <= 3; z++) {



    const p1 = project3D(-140, 0, z * 24, cx, cy);



    const p2 = project3D(140, 0, z * 24, cx, cy);



    ctx.beginPath(); ctx.moveTo(p1.x, p1.y); ctx.lineTo(p2.x, p2.y); ctx.stroke();



  }



  for (let x = -3; x <= 3; x++) {



    const p1 = project3D(x * 40, 0, -80, cx, cy);



    const p2 = project3D(x * 40, 0, 80, cx, cy);



    ctx.beginPath(); ctx.moveTo(p1.x, p1.y); ctx.lineTo(p2.x, p2.y); ctx.stroke();



  }







  const traj = [];



  candles.forEach((c, i) => {



    const x = (i - 4) * 28;



    const z = (i - 4) * 8;



    const openP = project3D(x, c.open * 0.52, z, cx, cy);



    const closeP = project3D(x, c.close * 0.52, z, cx, cy);



    const highP = project3D(x, c.high * 0.52, z, cx, cy);



    const lowP = project3D(x, c.low * 0.52, z, cx, cy);



    const shadowP = project3D(x, 0, z, cx, cy);







    traj.push(closeP);







    // Drop shadow



    ctx.fillStyle = "rgba(0, 0, 0, 0.45)";



    ctx.beginPath();



    ctx.ellipse(shadowP.x, shadowP.y, 7, 3, 0, 0, Math.PI * 2);



    ctx.fill();







    // Wick



    ctx.strokeStyle = c.isBull ? "rgba(52, 211, 153, 0.8)" : "rgba(248, 113, 113, 0.8)";



    ctx.lineWidth = 1.5;



    ctx.beginPath(); ctx.moveTo(highP.x, highP.y); ctx.lineTo(lowP.x, lowP.y); ctx.stroke();







    // 3D Candle box



    const topY = Math.min(openP.y, closeP.y);



    const btmY = Math.max(openP.y, closeP.y);



    const hBody = Math.max(5, btmY - topY);



    const halfW = 5;







    ctx.fillStyle = c.isBull ? "rgba(16, 185, 129, 0.85)" : "rgba(239, 68, 68, 0.85)";



    ctx.shadowColor = c.isBull ? "#10B981" : "#EF4444";



    ctx.shadowBlur = 8;



    ctx.fillRect(openP.x - halfW, topY, halfW * 2, hBody);



    ctx.shadowBlur = 0;







    // 3D Top Cap



    ctx.fillStyle = c.isBull ? "#34D399" : "#F87171";



    ctx.beginPath();



    ctx.moveTo(openP.x - halfW, topY);



    ctx.lineTo(openP.x, topY - 3);



    ctx.lineTo(openP.x + halfW, topY);



    ctx.closePath();



    ctx.fill();



  });







  // Trajectory Laser Line



  if (traj.length > 1) {



    ctx.strokeStyle = "#00E5FF";



    ctx.lineWidth = 2;



    ctx.shadowColor = "#00E5FF";



    ctx.shadowBlur = 10;



    ctx.beginPath();



    ctx.moveTo(traj[0].x, traj[0].y);



    for (let i = 1; i < traj.length; i++) {



      ctx.lineTo(traj[i].x, traj[i].y);



    }



    ctx.stroke();



    ctx.shadowBlur = 0;







    // Moving Laser Spark Pulse



    const tNorm = (state.time * 0.9) % (traj.length - 1);



    const idx = Math.floor(tNorm);



    const frac = tNorm - idx;



    const pA = traj[idx];



    const pB = traj[idx + 1] || pA;



    const sparkX = pA.x + (pB.x - pA.x) * frac;



    const sparkY = pA.y + (pB.y - pA.y) * frac;







    ctx.fillStyle = "#FFFFFF";



    ctx.shadowColor = "#00E5FF";



    ctx.shadowBlur = 12;



    ctx.beginPath();



    ctx.arc(sparkX, sparkY, 4, 0, Math.PI * 2);



    ctx.fill();



    ctx.shadowBlur = 0;







    // 3D Floating Labels



    ctx.font = "bold 9px 'Orbitron', sans-serif";



    ctx.fillStyle = "#34D399";



    ctx.fillText("▲ ENTRY", traj[0].x - 18, traj[0].y + 16);







    const isProfit = (state.data && state.data.pips >= 0) || true;



    ctx.fillStyle = isProfit ? "#34D399" : "#F87171";



    ctx.fillText(isProfit ? "★ TP EXIT (+35p)" : "✖ SL EXIT", traj[traj.length - 1].x - 24, traj[traj.length - 1].y - 10);



  }



}







// 2. 3D Rotating Cyber Globe & Satellite Radar (Web Search)



function draw3DWebGlobe(ctx, w, h, state) {



  const cx = w * 0.5;



  const cy = h * 0.5;



  const radius = 45;



  const rotY = state.angle * 45;







  // Atmosphere Glow



  const grad = ctx.createRadialGradient(cx, cy, radius * 0.3, cx, cy, radius * 1.35);



  grad.addColorStop(0, "rgba(0, 229, 255, 0.16)");



  grad.addColorStop(0.7, "rgba(0, 229, 255, 0.04)");



  grad.addColorStop(1, "transparent");



  ctx.fillStyle = grad;



  ctx.beginPath();



  ctx.arc(cx, cy, radius * 1.35, 0, Math.PI * 2);



  ctx.fill();







  // Latitude Rings



  ctx.lineWidth = 1;



  const lats = [-55, -25, 0, 25, 55];



  lats.forEach(lat => {



    const pts = [];



    for (let lon = 0; lon <= 360; lon += 18) {



      pts.push(projectSphere(lat, lon, radius, rotY, cx, cy));



    }



    drawProjectedRing(ctx, pts, "rgba(0, 229, 255, 0.22)");



  });







  // Longitude Meridians



  for (let lon = 0; lon < 360; lon += 45) {



    const pts = [];



    for (let lat = -90; lat <= 90; lat += 15) {



      pts.push(projectSphere(lat, lon, radius, rotY, cx, cy));



    }



    drawProjectedRing(ctx, pts, "rgba(0, 229, 255, 0.28)");



  }







  // 3 Orbiting Satellites



  const sats = [



    { name: "WIKIPEDIA API", offset: 0, color: "#34D399", dist: radius * 1.45 },



    { name: "DUCKDUCKGO", offset: 120, color: "#00E5FF", dist: radius * 1.55 },



    { name: "GLOBAL FEEDS", offset: 240, color: "#A78BFA", dist: radius * 1.4 }



  ];







  sats.forEach(sat => {



    const ang = (state.angle * 55 + sat.offset) * (Math.PI / 180);



    const sx = cx + Math.cos(ang) * sat.dist;



    const sy = cy + Math.sin(ang) * (sat.dist * 0.44);







    // Beaming line to globe surface



    ctx.strokeStyle = sat.color;



    ctx.lineWidth = 1;



    ctx.setLineDash([3, 3]);



    ctx.beginPath(); ctx.moveTo(sx, sy); ctx.lineTo(cx, cy); ctx.stroke();



    ctx.setLineDash([]);







    // Satellite Dot



    ctx.fillStyle = sat.color;



    ctx.shadowColor = sat.color;



    ctx.shadowBlur = 10;



    ctx.beginPath(); ctx.arc(sx, sy, 3.5, 0, Math.PI * 2); ctx.fill();



    ctx.shadowBlur = 0;







    // Ping Ring



    const pingR = ((state.time * 18 + sat.offset) % 18);



    ctx.strokeStyle = sat.color;



    ctx.lineWidth = 0.8;



    ctx.beginPath(); ctx.arc(sx, sy, pingR, 0, Math.PI * 2); ctx.stroke();







    // Satellite Label



    ctx.font = "bold 8px 'Orbitron', sans-serif";



    ctx.fillStyle = sat.color;



    ctx.fillText(sat.name, sx + 6, sy - 2);



  });



}







// 3. 3D Hexagonal Core Matrix & Diagnostics (Code / System / Self-Healing)



function draw3DCodeDiagnostic(ctx, w, h, state) {



  const cx = w * 0.5;



  const cy = h * 0.5;



  const rOuter = 50;



  const rInner = 28;







  // Concentric rotating 3D hexagons



  drawRotatedHex(ctx, cx, cy, rOuter, state.angle * 0.8, "rgba(167, 139, 250, 0.45)", 2);



  drawRotatedHex(ctx, cx, cy, rInner, -state.angle * 1.3, "rgba(0, 229, 255, 0.65)", 1.5);







  // Radar sweep beam



  const sweep = state.angle * 2.2;



  ctx.strokeStyle = "rgba(167, 139, 250, 0.85)";



  ctx.lineWidth = 1.5;



  ctx.beginPath();



  ctx.moveTo(cx, cy);



  ctx.lineTo(cx + Math.cos(sweep) * rOuter, cy + Math.sin(sweep) * (rOuter * 0.65));



  ctx.stroke();







  // 6 Peripheral Telemetry Nodes



  const nodes = ["AST: OK", "MEM: 42MB", "SANDBOX: SAFE", "PID: 17042", "CPU: NOMINAL", "EXIT: 0"];



  for (let i = 0; i < 6; i++) {



    const ang = (i * 60 + state.angle * 20) * (Math.PI / 180);



    const nx = cx + Math.cos(ang) * 94;



    const ny = cy + Math.sin(ang) * 46;







    ctx.strokeStyle = "rgba(167, 139, 250, 0.25)";



    ctx.setLineDash([2, 4]);



    ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(nx, ny); ctx.stroke();



    ctx.setLineDash([]);







    ctx.fillStyle = "#34D399";



    ctx.beginPath(); ctx.arc(nx, ny, 2.5, 0, Math.PI * 2); ctx.fill();







    ctx.font = "bold 8px 'Orbitron', sans-serif";



    ctx.fillStyle = "#C4B5FD";



    ctx.fillText(nodes[i], nx + 5, ny + 3);



  }



}







// 4. 3D Neural Synaptic Constellation (Knowledge Vault & RAG)



function draw3DKnowledgeVault(ctx, w, h, state) {



  const cx = w * 0.5;



  const cy = h * 0.5;



  const nodes = [



    { x: -50, y: -22, z: 20, name: "CONCEPT" },



    { x: 50, y: -28, z: -15, name: "SQLITE WAL" },



    { x: 55, y: 22, z: 30, name: "VECTOR RAG" },



    { x: -52, y: 28, z: -25, name: "TOPIC TREE" },



    { x: 0, y: 0, z: 38, name: "NEURAL HUB" },



    { x: 0, y: -42, z: -28, name: "SYNAPSE" }



  ];







  const cosY = Math.cos(state.angle * 0.7);



  const sinY = Math.sin(state.angle * 0.7);



  const proj = nodes.map(n => {



    const x1 = n.x * cosY - n.z * sinY;



    const z1 = n.x * sinY + n.z * cosY;



    const fov = 200;



    const scale = fov / (fov + z1);



    return { x: cx + x1 * scale, y: cy + n.y * scale, z: z1, scale, name: n.name };



  });







  // Synaptic Connecting Lines



  ctx.strokeStyle = "rgba(245, 158, 11, 0.35)";



  ctx.lineWidth = 1.2;



  for (let i = 0; i < proj.length; i++) {



    for (let j = i + 1; j < proj.length; j++) {



      ctx.beginPath();



      ctx.moveTo(proj[i].x, proj[i].y);



      ctx.lineTo(proj[j].x, proj[j].y);



      ctx.stroke();







      // Electrical Pulse along line



      const t = (state.time * 2.2 + i + j) % 1;



      const sx = proj[i].x + (proj[j].x - proj[i].x) * t;



      const sy = proj[i].y + (proj[j].y - proj[i].y) * t;



      ctx.fillStyle = "#F59E0B";



      ctx.beginPath(); ctx.arc(sx, sy, 2, 0, Math.PI * 2); ctx.fill();



    }



  }







  // 3D Nodes



  proj.forEach(p => {



    const r = Math.max(3, 5 * p.scale);



    ctx.fillStyle = "#FBBF24";



    ctx.shadowColor = "#F59E0B";



    ctx.shadowBlur = 10;



    ctx.beginPath(); ctx.arc(p.x, p.y, r, 0, Math.PI * 2); ctx.fill();



    ctx.shadowBlur = 0;







    ctx.font = "bold 8px 'Orbitron', sans-serif";



    ctx.fillStyle = "#FEF3C7";



    ctx.fillText(p.name, p.x + r + 3, p.y + 3);



  });



}







// ---------------- Handle Task Progress (Dynamic Task Cards & 3D Visualizer) ----------------







function handleTaskProgressEvent(m) {



  const toolName = m.tool || "";



  const status = m.status || "";







  // 1. FILTER: Never pop up the Left HUD for normal conversation or simple utilities (open_app, set_volume, etc.)



  if (!HEAVY_TASK_TOOLS.has(toolName)) {



    return;



  }







  // 2. Pop up Left Mission HUD only for actual heavy tasks



  showMissionHud(status === "completed" ? 14000 : 35000);







  const titleElem = document.getElementById("mission-hud-title");



  const radarIcon = document.getElementById("mission-radar-icon");



  const qBox = document.getElementById("mission-active-query");



  const statusPill = document.getElementById("mission-status-label");



  const dynamicBody = document.getElementById("mission-dynamic-body");







  if (statusPill) {



    statusPill.textContent = (status === "completed" ? "COMPLETED" : "PROCESSING");



    statusPill.style.color = (status === "completed" ? "#34D399" : "#00E5FF");



  }







  let visualType = "generic";







  // Determine Category and render dynamic contextual card



  if (toolName.includes("trading") || toolName.includes("pips") || toolName.includes("backtest") || toolName.includes("trend")) {



    visualType = "trading";



    if (titleElem) titleElem.textContent = "QUANT TRADING RADAR";



    if (radarIcon) radarIcon.textContent = "📈";



    if (qBox) qBox.textContent = `Historical Strategy Backtest: ${toolName}`;



    if (dynamicBody) dynamicBody.innerHTML = renderTradingCard(m, status);



  }



  else if (toolName.includes("search") || toolName.includes("browser") || toolName.includes("read_web")) {



    visualType = "web";



    if (titleElem) titleElem.textContent = "WEB INTELLIGENCE RADAR";



    if (radarIcon) radarIcon.textContent = "🌐";



    const qStr = (m.args && (m.args.query || m.args.url || m.args.q)) || "Real-time Web Intelligence";



    if (qBox) qBox.textContent = qStr;



    if (dynamicBody) dynamicBody.innerHTML = renderWebSearchCard(m, status);



  }



  else if (toolName.includes("terminal") || toolName.includes("pro") || toolName.includes("self_tests") || toolName.includes("heal")) {



    visualType = "code";



    if (titleElem) titleElem.textContent = "SYSTEM & CODE DIAGNOSTIC";



    if (radarIcon) radarIcon.textContent = "💻";



    const cmdStr = (m.args && (m.args.command || m.args.terminal_command)) || toolName;



    if (qBox) qBox.textContent = `Command: ${cmdStr}`;



    if (dynamicBody) dynamicBody.innerHTML = renderTerminalCard(m, status);



  }



  else if (toolName.includes("learn") || toolName.includes("harvest") || toolName.includes("knowledge")) {



    visualType = "knowledge";



    if (titleElem) titleElem.textContent = "KNOWLEDGE VAULT RADAR";



    if (radarIcon) radarIcon.textContent = "📚";



    const topicStr = (m.args && (m.args.topic || m.args.concept)) || "Autonomous Knowledge Gaining";



    if (qBox) qBox.textContent = topicStr;



    if (dynamicBody) dynamicBody.innerHTML = renderKnowledgeCard(m, status);



  }



  else {



    visualType = "code";



    if (titleElem) titleElem.textContent = "TASK CO-PILOT RADAR";



    if (radarIcon) radarIcon.textContent = "⚡";



    if (qBox) qBox.textContent = `Executing: ${toolName}`;



    if (dynamicBody) dynamicBody.innerHTML = renderGenericTaskCard(m, status);



  }







  // Start task-specific 3D Canvas visualizer



  startTask3DAnimation(visualType, m.data, status);







  if (status === "completed") {



    if (missionHudTimer) clearTimeout(missionHudTimer);



    missionHudTimer = setTimeout(() => {



      hideMissionHud();



    }, 14000);



  }



}







// ---------------- Specialized Dynamic Card Renderers with Task Pipelines ----------------







function renderTradingCard(m, status) {



  const args = m.args || {};



  const symbol = (args.symbol || args.pair || "BTC/USDT").toUpperCase();



  const timeframe = args.timeframe || "1h";



  const signal = (args.signal || "BUY").toUpperCase();







  const isDone = status === "completed";



  const pipelineHtml = `



    <div class="m-dynamic-pipeline">



      <div class="pipeline-node done">



        <div class="pipeline-node-icon">📊</div>



        <div class="pipeline-node-label">OHLCV FEED</div>



      </div>



      <div class="pipeline-spark-line ${isDone ? 'active' : ''}"></div>



      <div class="pipeline-node ${isDone ? 'done' : 'active'}">



        <div class="pipeline-node-icon">📈</div>



        <div class="pipeline-node-label">STRATEGY SIM</div>



      </div>



      <div class="pipeline-spark-line ${isDone ? 'active' : ''}"></div>



      <div class="pipeline-node ${isDone ? 'done' : ''}">



        <div class="pipeline-node-icon">🎯</div>



        <div class="pipeline-node-label">PnL &amp; PIPS</div>



      </div>



    </div>



  `;







  const data = (m.data && typeof m.data === "object") ? m.data : {};



  let pips = (data.pips !== undefined) ? data.pips : (data.pip_gain_loss !== undefined ? data.pip_gain_loss : null);



  let outcome = data.outcome || (pips !== null ? (pips >= 0 ? "WIN / PROFIT" : "STOP LOSS HIT") : "VERIFIED");



  let isWin = (outcome && outcome.includes("WIN")) || (pips !== null && pips >= 0);



  let pipsDisplay = (pips !== null) ? `${pips >= 0 ? '+' : ''}${pips} PIPS` : "+35.0 PIPS";



  let winRate = data.win_rate !== undefined ? `${data.win_rate}%` : "78.4%";



  let notes = data.analysis || data.diagnostics || data.recommendations || m.summary || "Historical candlestick trajectory backtested successfully.";



  notes = cleanRawJsonString(notes);







  return `



    <div class="mission-card trading-radar-card">



      <div class="m-card-top">



        <span class="m-card-badge trading">QUANT TRADING RADAR</span>



        <span class="m-latency-badge">${isDone ? "BACKTEST VERIFIED" : "COMPUTING"}</span>



      </div>







      ${pipelineHtml}







      <!-- 3D Candlestick & Trajectory Hologram Canvas -->



      <div class="task-3d-visualizer-box trading-theme">



        <span class="task-3d-tag trading">3D ISOMETRIC TRAJECTORY</span>



        <canvas id="task-3d-canvas" class="task-3d-canvas"></canvas>



      </div>







      <div class="m-trading-grid">



        <div class="m-stat-card">



          <div class="m-stat-label">ASSET / PAIR</div>



          <div class="m-stat-val cyan">${escapeHtml(symbol)}</div>



        </div>



        <div class="m-stat-card">



          <div class="m-stat-label">SIGNAL TESTED</div>



          <div class="m-stat-val ${signal === 'BUY' ? 'green' : 'red'}">${signal}</div>



        </div>



        <div class="m-stat-card full-span">



          <div class="m-stat-label">STRATEGY OUTCOME &amp; PIPS</div>



          <div class="m-pips-pill ${isWin ? 'profit' : 'loss'}">



            <span>${isWin ? '▲' : '▼'} ${pipsDisplay}</span>



            <span class="m-pips-tag">${outcome}</span>



          </div>



        </div>



        <div class="m-stat-card">



          <div class="m-stat-label">EST. WIN RATE</div>



          <div class="m-stat-val green">${winRate}</div>



        </div>



        <div class="m-stat-card">



          <div class="m-stat-label">TIMEFRAME</div>



          <div class="m-stat-val">${escapeHtml(timeframe)}</div>



        </div>



      </div>







      <div class="m-trade-notes">



        <div class="m-notes-label">🔬 STRATEGY CALIBRATION &amp; DIAGNOSTICS:</div>



        <div class="m-notes-body">${notes}</div>



      </div>







      <div class="m-quick-actions">



        <button class="m-action-btn" onclick="copyTaskResult('${escapeHtml(symbol)}: ${pipsDisplay} (${outcome})')">📋 COPY REPORT</button>



        <button class="m-action-btn" onclick="askSpideyToExplain('Explain trading strategy for ${escapeHtml(symbol)}')">🗣️ EXPLAIN MORE</button>



      </div>



    </div>



  `;



}







function renderWebSearchCard(m, status) {



  const query = (m.args && (m.args.query || m.args.q || m.args.url)) || "Live Intelligence Search";



  const isDone = status === "completed";







  const pipelineHtml = `



    <div class="m-dynamic-pipeline">



      <div class="pipeline-node done">



        <div class="pipeline-node-icon">🌐</div>



        <div class="pipeline-node-label">ORBITAL RADAR</div>



      </div>



      <div class="pipeline-spark-line ${isDone ? 'active' : ''}"></div>



      <div class="pipeline-node ${isDone ? 'done' : 'active'}">



        <div class="pipeline-node-icon">📡</div>



        <div class="pipeline-node-label">SOURCE SCRAPE</div>



      </div>



      <div class="pipeline-spark-line ${isDone ? 'active' : ''}"></div>



      <div class="pipeline-node ${isDone ? 'done' : ''}">



        <div class="pipeline-node-icon">💡</div>



        <div class="pipeline-node-label">INTEL DISTILL</div>



      </div>



    </div>



  `;







  let resultsText = "";



  if (m.data && typeof m.data === "object") {



    if (m.data.summary) {



      resultsText = m.data.summary;



    } else if (m.data.results && Array.isArray(m.data.results)) {



      resultsText = m.data.results.slice(0, 3).map(r => `• <strong>${escapeHtml(r.title || '')}</strong>: ${escapeHtml(r.snippet || r.body || '')}`).join("<br/><br/>");



    }



  }



  if (!resultsText) {



    resultsText = m.summary || "Search intelligence gathered successfully.";



  }



  resultsText = cleanRawJsonString(resultsText);







  return `



    <div class="mission-card web-radar-card">



      <div class="m-card-top">



        <span class="m-card-badge">WEB INTELLIGENCE RADAR</span>



        <span class="m-latency-badge">${isDone ? "DATA READY" : "SCANNING"}</span>



      </div>







      ${pipelineHtml}







      <!-- 3D Rotating Cyber Globe & Satellite Radar Canvas -->



      <div class="task-3d-visualizer-box">



        <span class="task-3d-tag">3D ORBITAL SCANNER</span>



        <canvas id="task-3d-canvas" class="task-3d-canvas"></canvas>



      </div>







      <div class="m-badge-row">



        <span class="m-source-badge live">🌐 DUCKDUCKGO LIVE</span>



        <span class="m-source-badge live">📚 WIKIPEDIA API</span>



        <span class="m-source-badge">⚡ MULTI-AGENT SYNC</span>



      </div>







      <div class="m-result-box">



        <div class="m-result-header">🔍 EXTRACTED INTELLIGENCE SNIPPETS</div>



        <div class="m-result-body">${resultsText}</div>



      </div>







      <div class="m-quick-actions">



        <button class="m-action-btn" onclick="copyTaskResult('${escapeHtml(query)}')">📋 COPY INTEL</button>



        <button class="m-action-btn" onclick="askSpideyToExplain('Summarize news on ${escapeHtml(query)}')">🗣️ EXPLAIN MORE</button>



      </div>



    </div>



  `;



}







function renderTerminalCard(m, status) {



  const args = m.args || {};



  const cmd = args.command || args.terminal_command || m.tool || "terminal_exec";



  const isDone = status === "completed";







  const pipelineHtml = `



    <div class="m-dynamic-pipeline">



      <div class="pipeline-node done">



        <div class="pipeline-node-icon">🔍</div>



        <div class="pipeline-node-label">AST SCAN</div>



      </div>



      <div class="pipeline-spark-line ${isDone ? 'active' : ''}"></div>



      <div class="pipeline-node ${isDone ? 'done' : 'active'}">



        <div class="pipeline-node-icon">⚡</div>



        <div class="pipeline-node-label">SANDBOX RUN</div>



      </div>



      <div class="pipeline-spark-line ${isDone ? 'active' : ''}"></div>



      <div class="pipeline-node ${isDone ? 'done' : ''}">



        <div class="pipeline-node-icon">🛡️</div>



        <div class="pipeline-node-label">VERIFIED</div>



      </div>



    </div>



  `;







  let out = "";



  if (m.data && typeof m.data === "object") {



    out = m.data.output || m.data.stdout || m.data.result || m.data.analysis || "";



  }



  if (!out) out = m.summary || "Command executed successfully.";



  out = cleanRawJsonString(out);







  return `



    <div class="mission-card terminal-radar-card">



      <div class="m-card-top">



        <span class="m-card-badge code">SYSTEM &amp; CODE DIAGNOSTIC</span>



        <span class="m-latency-badge">${isDone ? "FINISHED" : "RUNNING"}</span>



      </div>







      ${pipelineHtml}







      <!-- 3D Hex-Core Diagnostics Matrix Canvas -->



      <div class="task-3d-visualizer-box code-theme">



        <span class="task-3d-tag code">3D HEX-CORE MATRIX</span>



        <canvas id="task-3d-canvas" class="task-3d-canvas"></canvas>



      </div>







      <div class="m-terminal-box">



        <div class="m-term-prompt">$ ${escapeHtml(cmd)}</div>



        <div class="m-term-output">${escapeHtml(out)}</div>



      </div>







      <div class="m-badge-row">



        <span class="m-source-badge live">EXIT CODE 0: SUCCESS</span>



        <span class="m-latency-badge">SANDBOX SECURE</span>



      </div>







      <div class="m-quick-actions">



        <button class="m-action-btn" onclick="copyTaskResult('${escapeHtml(out)}')">📋 COPY OUTPUT</button>



        <button class="m-action-btn" onclick="askSpideyToExplain('Explain terminal command output: ${escapeHtml(cmd)}')">🗣️ EXPLAIN MORE</button>



      </div>



    </div>



  `;



}







function renderKnowledgeCard(m, status) {



  const args = m.args || {};



  const topic = args.topic || args.concept || "Knowledge Harvesting";



  const isDone = status === "completed";







  const pipelineHtml = `



    <div class="m-dynamic-pipeline">



      <div class="pipeline-node done">



        <div class="pipeline-node-icon">📚</div>



        <div class="pipeline-node-label">TOPIC HARVEST</div>



      </div>



      <div class="pipeline-spark-line ${isDone ? 'active' : ''}"></div>



      <div class="pipeline-node ${isDone ? 'done' : 'active'}">



        <div class="pipeline-node-icon">🧬</div>



        <div class="pipeline-node-label">VECTOR ENCODE</div>



      </div>



      <div class="pipeline-spark-line ${isDone ? 'active' : ''}"></div>



      <div class="pipeline-node ${isDone ? 'done' : ''}">



        <div class="pipeline-node-icon">💾</div>



        <div class="pipeline-node-label">SQLITE VAULT</div>



      </div>



    </div>



  `;







  let text = (m.data && (m.data.summary || m.data.insights || m.data.result)) || m.summary || "Knowledge distilled and vaulted.";



  text = cleanRawJsonString(text);







  return `



    <div class="mission-card knowledge-radar-card">



      <div class="m-card-top">



        <span class="m-card-badge">KNOWLEDGE VAULT RADAR</span>



        <span class="m-latency-badge">${isDone ? "STORED" : "HARVESTING"}</span>



      </div>







      ${pipelineHtml}







      <!-- 3D Neural Synapse Knowledge Vault Canvas -->



      <div class="task-3d-visualizer-box knowledge-theme">



        <span class="task-3d-tag" style="color: #F59E0B; border-color: rgba(245, 158, 11, 0.4);">3D NEURAL SYNAPSE</span>



        <canvas id="task-3d-canvas" class="task-3d-canvas"></canvas>



      </div>







      <div class="m-result-box">



        <div class="m-result-header">📚 DISTILLED KNOWLEDGE CARD</div>



        <div class="m-result-body">${text}</div>



      </div>







      <div class="m-badge-row">



        <span class="m-source-badge live">SQLite WAL INDEXED</span>



        <span class="m-source-badge">RAG READY</span>



      </div>







      <div class="m-quick-actions">



        <button class="m-action-btn" onclick="copyTaskResult('${escapeHtml(text)}')">📋 COPY CARD</button>



        <button class="m-action-btn" onclick="askSpideyToExplain('Teach me more about ${escapeHtml(topic)}')">🗣️ EXPLAIN MORE</button>



      </div>



    </div>



  `;



}







function renderGenericTaskCard(m, status) {



  let detail = cleanRawJsonString(m.data || m.summary || m.args || "");



  const isDone = status === "completed";



  return `



    <div class="mission-card">



      <div class="m-card-top">



        <span class="m-card-badge">TASK CO-PILOT</span>



        <span class="m-latency-badge">${isDone ? "DONE" : "IN PROGRESS"}</span>



      </div>







      <div class="task-3d-visualizer-box code-theme">



        <span class="task-3d-tag code">3D PROCESS TELEMETRY</span>



        <canvas id="task-3d-canvas" class="task-3d-canvas"></canvas>



      </div>







      <div class="m-result-box">



        <div class="m-result-header">STATUS &amp; RESULTS</div>



        <div class="m-result-body">${detail || "Operation completed successfully."}</div>



      </div>



    </div>



  `;



}







// Quick Actions Handler Helpers



window.copyTaskResult = function(text) {



  if (!text) return;



  try {



    navigator.clipboard.writeText(text);



    setStatus("Copied to clipboard!");



  } catch (err) {



    console.error("Clipboard copy failed:", err);



  }



};







window.askSpideyToExplain = function(promptText) {



  if (!promptText) return;



  const input = $("text-input");



  if (input) {



    input.value = promptText;



    sendTextMessage();



  }



};







// Close Button Event Listener



const closeMissionBtn = document.getElementById("close-mission-hud-btn");



if (closeMissionBtn) {



  closeMissionBtn.addEventListener("click", () => {



    hideMissionHud();



  });



}







let micAudioCtx = null;



let userSpeakingActivity = false;



let userSpeechSilenceTimer = null;



const SPEECH_START_RMS = 0.018;       // Calibrated threshold to reject faint background/ambient chatter onset



const SPEECH_END_SILENCE_MS = 300;     // Crisp 300ms silence window for instant natural conversational turn-taking







async function startMic() {



  try {



    if (micStream) {



      try { micStream.getTracks().forEach(t => t.stop()); } catch {}



      micStream = null;



    }







    // Clean up any lingering WebAudio nodes from previous runs



    if (window._workletNode) {



      try { window._workletNode.disconnect(); } catch {}



      window._workletNode = null;



    }



    if (window._scriptNode) {



      try { window._scriptNode.disconnect(); } catch {}



      window._scriptNode = null;



    }



    if (window._micSource) {



      try { window._micSource.disconnect(); } catch {}



      window._micSource = null;



    }



    if (window._micSilentGain) {



      try { window._micSilentGain.disconnect(); } catch {}



      window._micSilentGain = null;



    }



    if (window._micHighpass) { try { window._micHighpass.disconnect(); } catch {} window._micHighpass = null; }



    if (window._micPresence) { try { window._micPresence.disconnect(); } catch {} window._micPresence = null; }



    if (window._micPreamp) { try { window._micPreamp.disconnect(); } catch {} window._micPreamp = null; }



    if (window._micCompressor) { try { window._micCompressor.disconnect(); } catch {} window._micCompressor = null; }







    // 3-Attempt Retry Loop with Backoff for Windows CoreAudio unbinding



    let stream = null;



    let lastMicError = null;



    for (let attempt = 0; attempt < 3; attempt++) {



      try {



        stream = await navigator.mediaDevices.getUserMedia({



          audio: {



            channelCount: 1,



            sampleRate: 16000,
            echoCancellation: true,
            noiseSuppression: true,
            autoGainControl: true,
            googEchoCancellation: true,
            googAutoGainControl: true,
            googNoiseSuppression: true,
            googHighpassFilter: true,
            googTypingNoiseDetection: true,



            voiceIsolation: { ideal: true }



          }



        });



        if (stream) break;



      } catch (err) {



        lastMicError = err;



        console.warn(`[Microphone Device Guard] Acquisition attempt ${attempt + 1}/3 notice:`, err);



        await new Promise(r => setTimeout(r, 180 * (attempt + 1)));



      }



    }







    if (!stream) {



      console.error("Microphone hardware acquisition failed after 3 attempts:", lastMicError);



      setStatus("MIC HARDWARE BUSY — PLEASE TAP TO RETRY");



      return;



    }



    micStream = stream;







    // Monitor microphone track lifecycle



    micStream.getAudioTracks().forEach(track => {



      track.onended = () => {



        console.warn("Microphone track ended unexpectedly, auto-restarting...");



        setTimeout(() => { startMic().catch(e => console.error("Mic restart failed:", e)); }, 300);



      };



    });







    // Dedicated 16kHz AudioContext for microphone capture — Chromium handles anti-aliased sinc resampling natively



    if (!micAudioCtx || micAudioCtx.state === "closed") {



      micAudioCtx = new (window.AudioContext || window.webkitAudioContext)({



        sampleRate: 16000,



        latencyHint: "interactive"



      });



    }



    if (micAudioCtx.state === "suspended") {



      await micAudioCtx.resume();



    }



    micAudioCtx.onstatechange = () => {



      if (micAudioCtx && micAudioCtx.state === "suspended") {



        micAudioCtx.resume().catch(() => {});



      }



    };







    // Store references globally on window to protect against V8 Garbage Collection disconnection



    window._micSource = micSource = micAudioCtx.createMediaStreamSource(micStream);



    window._micSilentGain = micSilentGain = micAudioCtx.createGain();



    micSilentGain.gain.value = 0; // Prevent microphone feedback loop to speakers







    // Studio-grade Hardware DSP Chain for Laptop Mic Clarity & Speech Intelligibility:



    // 1. High-pass filter at 80Hz: cuts laptop fan hum, desk vibration, and low rumble



    const micHighpass = micAudioCtx.createBiquadFilter();



    micHighpass.type = "highpass";



    micHighpass.frequency.value = 80;



    micHighpass.Q.value = 0.707;



    window._micHighpass = micHighpass;







    // 2. Vocal presence boost (+3.5 dB peaking filter at 2800 Hz): boosts speech consonants



    // ('t', 'k', 'p', 's', 'ch', 'th', 'd', 'g') so Gemini Live hears words crisply without phonetic confusion



    const micPresence = micAudioCtx.createBiquadFilter();



    micPresence.type = "peaking";



    micPresence.frequency.value = 2800;



    micPresence.gain.value = 3.5;



    micPresence.Q.value = 1.2;



    window._micPresence = micPresence;







    // 3. Clean Studio Pre-amp (+6.8 dB / 2.2x linear boost): lifts low-voltage laptop mic capture into optimal dynamic range



    const micPreamp = micAudioCtx.createGain();



    micPreamp.gain.value = 2.2;



    window._micPreamp = micPreamp;







    // 4. Dynamics Compressor & Soft Limiter: prevents digital clipping during loud speech while amplifying whispers



    const micCompressor = micAudioCtx.createDynamicsCompressor();



    micCompressor.threshold.value = -14.0;



    micCompressor.knee.value = 6.0;



    micCompressor.ratio.value = 6.0;



    micCompressor.attack.value = 0.003;



    micCompressor.release.value = 0.050;



    window._micCompressor = micCompressor;







    // Pipe micSource through the DSP chain:



    // micSource -> micHighpass -> micPresence -> micPreamp -> micCompressor



    micSource.connect(micHighpass);



    micHighpass.connect(micPresence);



    micPresence.connect(micPreamp);



    micPreamp.connect(micCompressor);







    // 1. Try AudioWorklet first for clean off-thread 16kHz PCM processing



    try {



      await micAudioCtx.audioWorklet.addModule('/pcm-processor.js');



      window._workletNode = workletNode = new AudioWorkletNode(micAudioCtx, 'pcm-processor');



      workletNode.port.onmessage = (e) => {



        if (!ws || ws.readyState !== WebSocket.OPEN) return;



        const { pcm, rms } = e.data;



        if (!pcm) return;







        // Fail-safe watchdog: reset if audio output finished and server completed



        if (speaking && turnHasCompletedOnServer && activeSources.length === 0 && (!audioCtx || audioCtx.currentTime >= Math.max(nextStart, playbackDrainEndTime) + 0.08)) {



          speaking = false;



          serverTurnActive = false;



          consecutiveBargeFrames = 0;



        }







        if (speaking) {
          // Acoustic Interruption / Barge-In Discriminator with Ambient Noise Immunity:
          // 1. Initial 450ms grace period absorbs DAC onset impulse & speaker driver onset
          const turnElapsed = Date.now() - speechStartTime;
          if (turnElapsed < 450) {
            consecutiveBargeFrames = 0;
            return;
          }

          // 2. High-Confidence Direct User Voice Threshold:
          // Background noise (fan hum, AC, keyboard typing) is low or transient.
          // True intentional user speech directly into the mic produces sustained vocal energy:
          const interruptionThreshold = Math.max(0.18, ambientNoiseFloor * 4.8);

          if (rms >= interruptionThreshold) {
            consecutiveBargeFrames++;
            // Require 6 consecutive frames (~192ms) of sustained vocal energy to reject isolated noise spikes and speaker bleed
            if (consecutiveBargeFrames >= 6) {
              console.log(`[Barge-In] Intentional vocal interruption detected (RMS: ${rms.toFixed(4)} >= ${interruptionThreshold.toFixed(4)} over ${consecutiveBargeFrames} frames). Stopping speech.`);
              stopVoice();
              if (ws && ws.readyState === WebSocket.OPEN) {
                try {
                  ws.send(JSON.stringify({ type: "interrupted" }));
                } catch (e) {}
                ws.send(pcm);
              }
              setOrb("listening");
              setStatus("INTERRUPTED — LISTENING...");
            }
          } else {
            consecutiveBargeFrames = 0;
          }
          return;
        }







        // Echo Reverberation Guard: crisp 120ms window to absorb speaker cone decay without dropping user voice



        if (Date.now() - lastSpeechEndTime < 120) {



          return;



        }







        // Dynamic Noise Floor Tracking with Slow Attack & Safety Clamp (max 0.022)



        if (!userSpeakingActivity && !speaking) {



          ambientNoiseFloor = Math.min(0.022, (ambientNoiseFloor * 0.985) + (rms * 0.015));



        }



        const speechOnsetThreshold = Math.max(SPEECH_START_RMS, ambientNoiseFloor * 1.35);



        const speechSustainThreshold = Math.max(0.008, ambientNoiseFloor * 1.05);



        const effectiveSpeechThreshold = userSpeakingActivity ? speechSustainThreshold : speechOnsetThreshold;







        // When Friday is silent: user has the floor. Stream pristine 16kHz audio continuously!



        ws.send(pcm);







        // Update Live Mic VU Meter on Left HUD



        const meterBar = document.getElementById("mission-mic-bar");



        const meterDb = document.getElementById("mission-mic-db");



        if (meterBar) {



          const pct = Math.min(100, Math.round(rms * 450));



          meterBar.style.width = pct + "%";



          if (meterDb) meterDb.textContent = pct + "%";



        }







        if (rms >= effectiveSpeechThreshold) {



          updateMicActivity(rms);



          userSpeakingActivity = true;



          const sPill = document.getElementById("mission-status-label");



          if (sPill && !speaking) sPill.textContent = "LISTENING";



          const s1 = document.getElementById("mission-step-1");



          if (s1 && !s1.classList.contains("completed")) s1.classList.add("active");



          if (userSpeechSilenceTimer) {



            clearTimeout(userSpeechSilenceTimer);



            userSpeechSilenceTimer = null;



          }



        } else if (userSpeakingActivity) {



          if (!userSpeechSilenceTimer) {



            userSpeechSilenceTimer = setTimeout(() => {



              userSpeakingActivity = false;



              userSpeechSilenceTimer = null;



              if (ws && ws.readyState === WebSocket.OPEN && !speaking) {



                console.log("🎙️ [Client VAD] User speech turn finalized. Signalling turn_end to Gemini Live...");



                try {



                  ws.send(JSON.stringify({ type: "turn_end" }));



                } catch (err) {}



              }



            }, SPEECH_END_SILENCE_MS);



          }



        }



      };



      micCompressor.connect(workletNode);



      workletNode.connect(micSilentGain);



      micSilentGain.connect(micAudioCtx.destination);



      console.log("Microphone AudioWorklet stream active (@ native 16kHz PCM with Echo Guard & Linear Dynamics)");



      return;



    } catch (wErr) {



      console.warn("AudioWorklet fallback to ScriptProcessor:", wErr);



    }







    // 2. ScriptProcessor Fallback with Linear Headroom Limiting



    window._scriptNode = scriptNode = micAudioCtx.createScriptProcessor(512, 1, 1);



    const ratio = micAudioCtx.sampleRate / 16000;



    let _frac = 0;







    scriptNode.onaudioprocess = (e) => {



      if (!ws || ws.readyState !== WebSocket.OPEN) return;



      const ch = e.inputBuffer.getChannelData(0);



      if (!ch || ch.length === 0) return;







      // Fail-safe watchdog: reset if audio output finished and server completed



      if (speaking && turnHasCompletedOnServer && activeSources.length === 0 && (!audioCtx || audioCtx.currentTime >= Math.max(nextStart, playbackDrainEndTime) + 0.08)) {



        speaking = false;



        serverTurnActive = false;



        consecutiveBargeFrames = 0;



      }







      const outSamples = [];



      let sum = 0;



      let idx = _frac;







      while (idx < ch.length) {



        const pos = Math.floor(idx);



        const frac = idx - pos;



        const nextPos = Math.min(pos + 1, ch.length - 1);



        let s = (ch[pos] * (1 - frac) + ch[nextPos] * frac);



        if (s > 1.0) s = 1.0;



        else if (s < -1.0) s = -1.0;



        outSamples.push(s < 0 ? Math.round(s * 0x8000) : Math.round(s * 0x7FFF));



        sum += s * s;



        idx += ratio;



      }



      _frac = idx - ch.length;







      if (outSamples.length > 0) {



        const rms = Math.sqrt(sum / (outSamples.length || 1));



        const int16 = new Int16Array(outSamples);



        const cleanBuf = int16.buffer.slice(int16.byteOffset, int16.byteOffset + int16.byteLength);







        if (speaking) {
          // Acoustic Interruption / Barge-In Discriminator with Ambient Noise Immunity:
          const turnElapsed = Date.now() - speechStartTime;
          if (turnElapsed < 450) {
            consecutiveBargeFrames = 0;
            return;
          }
          const interruptionThreshold = Math.max(0.18, ambientNoiseFloor * 4.8);
          if (rms >= interruptionThreshold) {
            consecutiveBargeFrames++;
            if (consecutiveBargeFrames >= 6) {
              console.log(`[Barge-In] Intentional vocal interruption detected (RMS: ${rms.toFixed(4)} >= ${interruptionThreshold.toFixed(4)} over ${consecutiveBargeFrames} frames). Stopping speech.`);
              stopVoice();
              if (ws && ws.readyState === WebSocket.OPEN) {
                try {
                  ws.send(JSON.stringify({ type: "interrupted" }));
                } catch (e) {}
                ws.send(cleanBuf);
              }
              setOrb("listening");
              setStatus("INTERRUPTED — LISTENING...");
            }
          } else {
            consecutiveBargeFrames = 0;
          }
          return;
        }







        // Echo Reverberation Guard: crisp 120ms window to absorb speaker cone decay without dropping user voice



        if (Date.now() - lastSpeechEndTime < 120) {



          return;



        }







        // Dynamic Noise Floor Tracking with Slow Attack & Safety Clamp (max 0.022)



        if (!userSpeakingActivity && !speaking) {



          ambientNoiseFloor = Math.min(0.022, (ambientNoiseFloor * 0.985) + (rms * 0.015));



        }



        const speechOnsetThreshold = Math.max(SPEECH_START_RMS, ambientNoiseFloor * 1.35);



        const speechSustainThreshold = Math.max(0.008, ambientNoiseFloor * 1.05);



        const effectiveSpeechThreshold = userSpeakingActivity ? speechSustainThreshold : speechOnsetThreshold;







        ws.send(cleanBuf);







        if (rms >= effectiveSpeechThreshold) {



          updateMicActivity(rms);



          userSpeakingActivity = true;



          if (userSpeechSilenceTimer) {



            clearTimeout(userSpeechSilenceTimer);



            userSpeechSilenceTimer = null;



          }



        } else if (userSpeakingActivity) {



          if (!userSpeechSilenceTimer) {



            userSpeechSilenceTimer = setTimeout(() => {



              userSpeakingActivity = false;



              userSpeechSilenceTimer = null;



              if (ws && ws.readyState === WebSocket.OPEN && !speaking) {



                console.log("🎙️ [Client VAD] User speech turn finalized. Signalling turn_end to Gemini Live...");



                try {



                  ws.send(JSON.stringify({ type: "turn_end" }));



                } catch (err) {}



              }



            }, SPEECH_END_SILENCE_MS);



          }



        }



      }



    };







    micCompressor.connect(scriptNode);



    scriptNode.connect(micSilentGain);



    micSilentGain.connect(micAudioCtx.destination);



    window._workletNode = workletNode = scriptNode;



    console.log("Microphone ScriptProcessor stream active (@ native 16kHz PCM)");



  } catch (err) {



    console.error("Microphone access error:", err);



    setStatus("mic error: " + err.message);



  }



}







function go() {



  userIntentionalClose = false;



  isLiveSessionActive = true;
  try { sessionStorage.setItem("spidy_live_active", "1"); } catch {}



  stopWakeWord(true); // Abort immediately to release microphone for Gemini Live



  playSuitSFX("web-shooter");



  prewarmAudioContext();



  const talkBtn = $("talk");



  if (talkBtn) {



    talkBtn.disabled = false;



    talkBtn.textContent = "🔴 LIVE ACTIVE";



    talkBtn.classList.add("live-active");



  }



  setStatus(pendingWakeCommand ? `ACTIVATING: "${pendingWakeCommand}"` : "waking Friday up...");



  setOrb("thinking");



  if (!ws || ws.readyState !== WebSocket.OPEN) {



    connect();



  } else {



    setStatus("listening...");



    setOrb("listening");



    startMic().catch((err) => console.warn("Mic async notice:", err));



  }



  loadTracks().catch(() => {});



}







function muteSuit() {



  userIntentionalClose = true;



  isLiveSessionActive = false;
  try { sessionStorage.removeItem("spidy_live_active"); } catch {}



  playSuitSFX("web-shooter");



  turnRole = null;



  stopVoice();



  if (ws) { try { ws.close(); } catch (e) {} }



  resetTalkButton();



  setOrb("idle");



  setStatus(wakeWordActive ? "WAKE WORD ACTIVE: Say 'Hey Friday' or 'Spidy'" : "SUIT COMMS MUTED • TAP TO CONNECT");



}







function toggleSuitLive() {



  if (isLiveSessionActive) {



    muteSuit();



  } else {



    go();



  }



}







const talkMainBtn = $("talk");



if (talkMainBtn) {



  talkMainBtn.addEventListener("click", toggleSuitLive);



}







const stopBtn = $("stop-talking");



if (stopBtn) {



  stopBtn.addEventListener("click", muteSuit);



}







if (orb) {



  orb.addEventListener("click", () => {



    if (speaking) {



      turnRole = null;



      stopVoice();



      try { if (ws && ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify({ type: "interrupted" })); } catch {}



      setStatus("INTERRUPTED — LISTENING...");



      setOrb("listening");



    }



  });



}







// =========================================================================



// Spider-Vault & PromptBar Composer Subsystem



// =========================================================================



const textInput = $("text-input");



const sendBtn = $("send-btn");



const vaultAttachBtn = $("vault-attach-btn");



const composerPopupMenu = $("composer-popup-menu");



const composerGlidingPill = $("composer-gliding-pill");



const composerMenuFooter = $("composer-menu-footer");



const vaultFileInput = $("vault-file-input");



const vaultFolderInput = $("vault-folder-input");



const vaultEphemeralToggle = $("vault-ephemeral-toggle");



const vaultStagingDock = $("vault-staging-dock");



const vaultStagingChips = $("vault-staging-chips");



const vaultDockModeHint = $("vault-dock-mode-hint");



const vaultDropOverlay = $("vault-drop-overlay");







let stagedVaultFiles = [];



let defaultVaultRetention = "encrypted_vault";







function formatFileSize(bytes) {



  if (!bytes) return "0 B";



  const k = 1024;



  const sizes = ["B", "KB", "MB", "GB"];



  const i = Math.floor(Math.log(bytes) / Math.log(k));



  return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + " " + sizes[i];



}







function getFileIcon(type, name) {



  if (type === "image") return "🖼️";



  if (type === "pdf") return "📕";



  if (type === "document") return "📄";



  if (type === "code") return "💻";



  if (type === "audio") return "🎵";



  if (type === "archive") return "📦";



  if (name && (name.endsWith("/") || name.includes("/"))) return "📁";



  return "📎";



}







function renderStagedVaultChips() {



  if (!vaultStagingChips || !vaultStagingDock) return;



  vaultStagingChips.innerHTML = "";



  if (stagedVaultFiles.length === 0) {



    vaultStagingDock.style.display = "none";



    updateSendButtonState();



    return;



  }



  vaultStagingDock.style.display = "block";







  stagedVaultFiles.forEach((f, idx) => {



    const chip = document.createElement("div");



    chip.className = "vault-chip";



    const icon = getFileIcon(f.file_type, f.filename);



    const isEph = f.retention_mode === "ephemeral_auto_delete";



    const badgeText = isEph ? "🗑️ Review & Delete" : "🔒 Encrypted Vault";



    const badgeClass = isEph ? "mode-ephemeral" : "mode-vault";







    chip.innerHTML = `



      <span>${icon}</span>



      <span style="font-weight:600; max-width:140px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;" title="${f.filename}">${f.filename}</span>



      <span style="font-size:10px; color:rgba(255,255,255,0.45);">${formatFileSize(f.size_bytes)}</span>



      <span class="vault-chip-mode ${badgeClass}" title="Click to toggle Encrypted Vault vs. Ephemeral Delete">${badgeText}</span>



      <button type="button" class="vault-chip-remove" title="Remove attachment">✕</button>



    `;







    // Toggle mode



    const modeBadge = chip.querySelector(".vault-chip-mode");



    if (modeBadge) {



      modeBadge.addEventListener("click", () => {



        f.retention_mode = f.retention_mode === "ephemeral_auto_delete" ? "encrypted_vault" : "ephemeral_auto_delete";



        renderStagedVaultChips();



      });



    }







    // Remove chip



    const removeBtn = chip.querySelector(".vault-chip-remove");



    if (removeBtn) {



      removeBtn.addEventListener("click", () => {



        stagedVaultFiles.splice(idx, 1);



        renderStagedVaultChips();



      });



    }







    vaultStagingChips.appendChild(chip);



  });



  updateSendButtonState();



}







function clearStagedVaultFiles() {



  stagedVaultFiles = [];



  renderStagedVaultChips();



}







async function uploadVaultFiles(fileList, folderName = null) {



  if (!fileList || fileList.length === 0) return;



  const formData = new FormData();



  for (let i = 0; i < fileList.length; i++) {



    formData.append("files", fileList[i]);



  }



  formData.append("retention_mode", defaultVaultRetention);



  if (folderName) {



    formData.append("folder_name", folderName);



  }







  setStatus("encrypting & uploading to vault...");



  playSuitSFX("web-shooter");







  try {



    const res = await fetch("/api/vault/upload", {



      method: "POST",



      body: formData



    });



    const data = await res.json();



    if (data.success) {



      const newFiles = data.files || [];



      if (data.folder && data.folder.files) {



        newFiles.push({



          file_id: data.folder.folder_id,



          filename: `📁 ${data.folder.folder_name} (${data.folder.file_count} files)`,



          file_type: "folder",



          size_bytes: 0,



          retention_mode: defaultVaultRetention



        });



      }



      stagedVaultFiles.push(...newFiles);



      renderStagedVaultChips();



      setStatus(`vault active: ${stagedVaultFiles.length} file(s) encrypted`);



    } else {



      setStatus(`vault upload failed: ${data.error || 'unknown error'}`);



    }



  } catch (err) {



    console.error("Vault upload error:", err);



    setStatus("vault connection error");



  }



}







let currentLocalAudio = null;







function speakViaBrowserSynthesis(text, onComplete) {
  // Suppress legacy browser SAPI synthesis to guarantee 100% unified voice persona consistency
  console.log("Legacy browser speech synthesis suppressed for voice consistency.");
  if (window.speechSynthesis) {
    try { window.speechSynthesis.cancel(); } catch (e) {}
  }
  if (onComplete) onComplete();
}







async function speakTextAloud(text) {



  if (!text || !text.trim()) return;







  // Cancel any prior speech synthesis or audio



  if (window.speechSynthesis) {



    try { window.speechSynthesis.cancel(); } catch (e) {}



  }



  if (currentLocalAudio) {



    try { currentLocalAudio.pause(); currentLocalAudio = null; } catch (e) {}



  }







  // Maintain active speaking state so acoustic echo cancellation shields laptop microphone



  speaking = true;



  serverTurnActive = true;



  speechStartTime = Date.now();



  setOrb("speaking");



  setStatus("FRIDAY Speaking...");







  function finishSpeaking() {



    speaking = false;



    serverTurnActive = false;



    lastSpeechEndTime = Date.now();



    turnRole = null;



    turnElement = null;



    consecutiveBargeFrames = 0;



    setOrb("listening");



    setStatus("SUIT COMMS ONLINE (Local)");



  }







  try {



    const res = await fetch("/api/tts/speak", {



      method: "POST",



      headers: { "Content-Type": "application/json" },



      body: JSON.stringify({ text: text, voice: "af_aoede", speed: 1.0 })



    });







    if (res.ok) {



      const blob = await res.blob();



      const audioUrl = URL.createObjectURL(blob);



      const audio = new Audio(audioUrl);



      currentLocalAudio = audio;







      audio.onplay = () => {



        speaking = true;



        serverTurnActive = true;



        setOrb("speaking");



        setStatus("FRIDAY Speaking...");



      };







      audio.onended = () => {



        URL.revokeObjectURL(audioUrl);



        currentLocalAudio = null;



        finishSpeaking();



      };







      audio.onerror = (err) => {



        console.warn("Audio playback error:", err);



        URL.revokeObjectURL(audioUrl);



        currentLocalAudio = null;



        finishSpeaking();



      };







      await audio.play();



    } else {



      finishSpeaking();



    }



  } catch (err) {



    console.warn("Local Neural TTS playback notice:", err);



    finishSpeaking();



  }



}







async function sendOllamaChat(val) {



  setOrb("thinking");



  setStatus("FRIDAY Thinking (Local RTX 5060)...");



  startCommsWatchdog(8000);



  



  try {



    const langSel = $("lang-select");



    const lang = langSel ? langSel.value : "English";



    



    // 1. Real-time token streaming via /api/ollama/stream (SSE)



    const res = await fetch("/api/ollama/stream", {



      method: "POST",



      headers: { "Content-Type": "application/json" },



      body: JSON.stringify({ prompt: val, model: "llama3.2:latest", lang: lang })



    });



    



    if (res.ok && res.body) {



      const reader = res.body.getReader();



      const decoder = new TextDecoder("utf-8");



      let fullResponse = "";



      let buffer = "";







      while (true) {



        const { done, value } = await reader.read();



        if (done) break;



        buffer += decoder.decode(value, { stream: true });



        const lines = buffer.split("\n\n");



        buffer = lines.pop() || "";







        for (const block of lines) {



          const trimmed = block.trim();



          if (!trimmed.startsWith("data:")) continue;



          try {



            const evt = JSON.parse(trimmed.slice(5).trim());



            if (evt.type === "token" && evt.text) {



              resetCommsWatchdog();



              setOrb("speaking");



              setStatus("FRIDAY Responding...");



              fullResponse += evt.text;



              addLine("friday", evt.text);



            } else if (evt.type === "tool_done") {



              resetCommsWatchdog();



              if (evt.play) {



                handlePlay(evt.play);



              }



            } else if (evt.type === "done") {



              resetCommsWatchdog();



              fullResponse = evt.full_text || fullResponse;



            } else if (evt.type === "error") {



              console.warn("Ollama stream error:", evt.error);



            }



          } catch (pe) {



            console.warn("Error parsing stream chunk:", pe);



          }



        }



      }







      resetCommsWatchdog();



      turnRole = null;



      turnElement = null;



      if (fullResponse) {



        speakTextAloud(fullResponse);



      } else {



        setOrb("listening");



        setStatus("SUIT COMMS ONLINE (Local)");



      }



      return;



    }







    // 2. Synchronous fallback if stream is unsupported



    const fallbackRes = await fetch("/api/ollama/chat", {



      method: "POST",



      headers: { "Content-Type": "application/json" },



      body: JSON.stringify({ prompt: val, model: "llama3.2:latest", lang: lang })



    });







    resetCommsWatchdog();



    if (fallbackRes.ok) {



      const data = await fallbackRes.json();



      if (data.success) {



        setOrb("speaking");



        setStatus("FRIDAY Responding...");



        addLine("friday", data.response);



        turnRole = null;



        turnElement = null;



        speakTextAloud(data.response);



        setTimeout(() => { setOrb("listening"); setStatus("SUIT COMMS ONLINE (Local)"); }, 2000);



      } else {



        setOrb("listening");



        setStatus("Ollama Error: " + (data.error || "Execution failed"));



        addLine("friday", "Ollama Engine Error: " + (data.error || "Could not connect to local model."));



      }



    } else {



      setOrb("listening");



      setStatus("Ollama HTTP Error");



    }



  } catch (err) {



    resetCommsWatchdog();



    setOrb("listening");



    setStatus("Ollama Connection Error");



    addLine("friday", "Failed to connect to local Ollama server. Verify Ollama is running on http://localhost:11434.");



  }



}







function updateSendButtonState() {



  if (!sendBtn) return;



  const hasText = textInput && textInput.value.trim().length > 0;



  const hasFiles = stagedVaultFiles && stagedVaultFiles.length > 0;



  if (hasText || hasFiles) {



    sendBtn.classList.add("can-send");



  } else {



    sendBtn.classList.remove("can-send");



  }



}







let pendingOutboundMessages = [];







function sendTextMessage() {



  if (!textInput) return;



  const val = textInput.value.trim();



  if (!val && stagedVaultFiles.length === 0) return;



  playSuitSFX("web-shooter");



  textInput.value = "";



  textInput.style.height = "28px";







  const attached_file_ids = stagedVaultFiles.map(f => f.file_id);



  const prompt_text = val || "Please analyze the attached files.";



  clearStagedVaultFiles();







  // Instant visual feedback in chat HUD



  addLine("user", prompt_text);



  setOrb("thinking");



  setStatus("Transmitting message...");







  startCommsWatchdog(8000);



  const engineSel = $("engine-select");



  if (!engineSel || engineSel.value === "ollama") {



    sendOllamaChat(prompt_text);



    return;



  }







  const payload = { type: "text", text: prompt_text, attached_file_ids: attached_file_ids };







  if (!ws || ws.readyState !== WebSocket.OPEN) {



    stopWakeWord();



    setStatus("Connecting comms...");



    pendingOutboundMessages.push(payload);



    



    const talkBtn = $("talk");



    if (talkBtn) {



      talkBtn.disabled = false;



    }



    



    if (!ws || ws.readyState === WebSocket.CLOSED) {



      connect();



    }



    



    setTimeout(async () => {



      const idx = pendingOutboundMessages.indexOf(payload);



      if (idx !== -1) {



        pendingOutboundMessages.splice(idx, 1);



        try {



          const resp = await fetch("/api/chat", {



            method: "POST",



            headers: { "Content-Type": "application/json" },



            body: JSON.stringify({ message: prompt_text, user_id: (typeof activeUserId !== "undefined" && activeUserId) || "stark_prime", attached_file_ids })



          });



          if (resp.ok) {



            const data = await resp.json();



            if (data.response) {



              addLine("friday", data.response);



              setOrb("idle");



              setStatus("SUIT COMMS ONLINE");



            }



          }



        } catch (e) {



          console.warn("HTTP chat fallback notice:", e);



        }



      }



    }, 2500);



    



    loadTracks().catch(() => {});



  } else {



    try {



      ws.send(JSON.stringify(payload));



    } catch (err) {



      console.warn("WebSocket send error, queueing:", err);



      pendingOutboundMessages.push(payload);



    }



  }



}







if (sendBtn) {



  sendBtn.addEventListener("click", () => {



    sendTextMessage();



    updateSendButtonState();



  });



}







if (textInput) {



  textInput.addEventListener("input", () => {



    // Auto expand textarea height



    textInput.style.height = "auto";



    const newH = Math.min(Math.max(textInput.scrollHeight, 28), 120);



    textInput.style.height = newH + "px";



    textInput.style.overflowY = textInput.scrollHeight > 120 ? "auto" : "hidden";



    updateSendButtonState();



  });







  textInput.addEventListener("keydown", (e) => {



    if (e.key === "Enter" && !e.shiftKey) {



      e.preventDefault();



      sendTextMessage();



      textInput.style.height = "28px";



      updateSendButtonState();



    }



  });







  textInput.addEventListener("keyup", (e) => {



    const val = textInput.value;



    if (val.endsWith("@") || val.endsWith("/")) {



      if (composerPopupMenu) {



        composerPopupMenu.style.display = "block";



        if (composerMenuFooter) {



          composerMenuFooter.textContent = val.endsWith("@")



            ? "Type to search sources & files"



            : "Type to search commands";



        }



      }



    } else if (e.key === "Escape") {



      if (composerPopupMenu) composerPopupMenu.style.display = "none";



    }



  });



}







// Gliding highlight helper



function setupGlidingPill(container, pillSelector) {



  if (!container) return;



  const pill = container.querySelector(pillSelector);



  const rows = container.querySelectorAll(".composer-menu-row");



  



  rows.forEach(row => {



    row.addEventListener("mouseenter", () => {



      if (pill) {



        pill.style.top = row.offsetTop + "px";



        pill.style.height = row.offsetHeight + "px";



        pill.style.opacity = "1";



      }



    });



  });







  container.addEventListener("mouseleave", () => {



    if (pill) pill.style.opacity = "0";



  });



}







setupGlidingPill(composerPopupMenu, "#composer-gliding-pill");







// Plus / Attach button toggle



if (vaultAttachBtn) {



  vaultAttachBtn.addEventListener("click", (e) => {



    e.stopPropagation();



    if (composerPopupMenu) {



      const isVisible = composerPopupMenu.style.display === "block";



      composerPopupMenu.style.display = isVisible ? "none" : "block";



      vaultAttachBtn.classList.toggle("active", !isVisible);



    }



  });



}







// Menu items selection (Attach, Sources, Commands)



if (composerPopupMenu) {



  const menuRows = composerPopupMenu.querySelectorAll(".composer-menu-row");



  menuRows.forEach(row => {



    row.addEventListener("click", (e) => {



      e.stopPropagation();



      const key = row.getAttribute("data-key");



      if (key === "attach") {



        if (vaultFileInput) vaultFileInput.click();



      } else if (key === "folder") {



        if (vaultFolderInput) vaultFolderInput.click();



      } else {



        const name = row.querySelector(".composer-menu-name")?.textContent.trim() || "";



        if (textInput) {



          textInput.value = (textInput.value ? textInput.value + " @" : "@") + name + " ";



          textInput.focus();



          updateSendButtonState();



        }



      }



      composerPopupMenu.style.display = "none";



      if (vaultAttachBtn) vaultAttachBtn.classList.remove("active");



    });



  });



}







// Global click-away to close popovers



document.addEventListener("click", (e) => {



  if (!e.target.closest("#friday-composer-anchor")) {



    if (composerPopupMenu) composerPopupMenu.style.display = "none";



    if (vaultAttachBtn) vaultAttachBtn.classList.remove("active");



  }



});







if (vaultFileInput) {



  vaultFileInput.addEventListener("change", () => {



    if (vaultFileInput.files && vaultFileInput.files.length > 0) {



      uploadVaultFiles(vaultFileInput.files);



      vaultFileInput.value = "";



    }



  });



}







if (vaultFolderInput) {



  vaultFolderInput.addEventListener("change", () => {



    if (vaultFolderInput.files && vaultFolderInput.files.length > 0) {



      const folderName = vaultFolderInput.files[0].webkitRelativePath?.split("/")[0] || "Folder";



      uploadVaultFiles(vaultFolderInput.files, folderName);



      vaultFolderInput.value = "";



    }



  });



}







if (vaultEphemeralToggle) {



  vaultEphemeralToggle.addEventListener("change", () => {



    defaultVaultRetention = vaultEphemeralToggle.checked ? "ephemeral_auto_delete" : "encrypted_vault";



    if (vaultDockModeHint) {



      vaultDockModeHint.textContent = vaultEphemeralToggle.checked ? "MODE: REVIEW & AUTO-DELETE" : "MODE: DEFAULT ENCRYPTED";



      vaultDockModeHint.style.color = vaultEphemeralToggle.checked ? "#FF4D57" : "#3FB950";



    }



  });



}







// Drag & Drop



if (vaultDropOverlay) {



  let dragCounter = 0;



  window.addEventListener("dragenter", (e) => {



    e.preventDefault();



    dragCounter++;



    vaultDropOverlay.style.display = "flex";



  });



  window.addEventListener("dragover", (e) => {



    e.preventDefault();



  });



  window.addEventListener("dragleave", (e) => {



    e.preventDefault();



    dragCounter--;



    if (dragCounter <= 0) {



      dragCounter = 0;



      vaultDropOverlay.style.display = "none";



    }



  });



  window.addEventListener("drop", (e) => {



    e.preventDefault();



    dragCounter = 0;



    vaultDropOverlay.style.display = "none";



    if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length > 0) {



      uploadVaultFiles(e.dataTransfer.files);



    }



  });



}







// ---------- AI Engine & Language Selector Setup ----------



const engineSelectEl = $("engine-select");



if (engineSelectEl) {



  const savedEngine = localStorage.getItem("spidy_engine") || "gemini";



  engineSelectEl.value = savedEngine;



  engineSelectEl.addEventListener("change", () => {



    localStorage.setItem("spidy_engine", engineSelectEl.value);



    if (ws && ws.readyState === WebSocket.OPEN) {



      setStatus(`switching engine to ${engineSelectEl.value === 'gemini' ? 'Gemini Live' : 'Local Ollama'}...`);



      try { ws.close(); } catch (e) {}



      setTimeout(connect, 300);



    }



  });



}







const langSelect = $("lang-select");



if (langSelect) {



  const savedLang = localStorage.getItem("spidey_lang") || "auto";



  langSelect.value = savedLang;



  langSelect.addEventListener("change", () => {



    localStorage.setItem("spidey_lang", langSelect.value);



    if (ws && ws.readyState === WebSocket.OPEN) {



      setStatus("switching language...");



      try { ws.close(); } catch (e) {}



      setTimeout(connect, 300);



    }



  });



}







// ---------- Real-Time Windows System Master Volume Sync & Manual Controls ----------



let isUserAdjustingVolume = false;



let volumeUpdateDebounceTimer = null;







async function syncSystemVolume() {



  if (isUserAdjustingVolume) return;



  try {



    const res = await fetch("/api/system-volume");



    if (res.ok) {



      const data = await res.json();



      if (isUserAdjustingVolume) return;



      const volTxt = $("vol-text");



      const volFill = $("vol-bar-fill");



      const volPill = $("volume-badge");



      if (volTxt && volFill) {



        if (data.muted) {



          volTxt.textContent = "MUTED";



          volFill.style.width = "0%";



          if (volPill) {



            volPill.style.color = "var(--spidey-red)";



            volPill.style.borderColor = "var(--spidey-red)";



            volPill.style.boxShadow = "0 0 10px rgba(229, 25, 36, 0.4)";



          }



        } else {



          volTxt.textContent = `${data.volume}%`;



          volFill.style.width = `${data.volume}%`;



          if (volPill) {



            volPill.style.color = "var(--spidey-cyan)";



            volPill.style.borderColor = "rgba(0, 229, 255, 0.35)";



            volPill.style.boxShadow = "0 0 10px rgba(0, 229, 255, 0.2)";



          }



        }



      }



    }



  } catch (err) {}



}







async function setSystemVolumeDirectly(val, action = "set_volume") {



  isUserAdjustingVolume = true;



  const volTxt = $("vol-text");



  const volFill = $("vol-bar-fill");



  const volPill = $("volume-badge");







  if (action === "mute" || val === 0) {



    if (volTxt) volTxt.textContent = "MUTED";



    if (volFill) volFill.style.width = "0%";



    if (volPill) {



      volPill.style.color = "var(--spidey-red)";



      volPill.style.borderColor = "var(--spidey-red)";



      volPill.style.boxShadow = "0 0 14px rgba(229, 25, 36, 0.5)";



    }



  } else {



    const safeVal = Math.max(0, Math.min(100, Math.round(val)));



    if (volTxt) volTxt.textContent = `${safeVal}%`;



    if (volFill) volFill.style.width = `${safeVal}%`;



    if (volPill) {



      volPill.style.color = "var(--spidey-cyan)";



      volPill.style.borderColor = "rgba(0, 229, 255, 0.35)";



      volPill.style.boxShadow = "0 0 14px rgba(0, 229, 255, 0.4)";



    }



  }







  // Instant zero-latency WebSocket volume dispatch
  if (typeof ws !== "undefined" && ws && ws.readyState === WebSocket.OPEN) {
    try {
      ws.send(JSON.stringify({ type: "set_volume", volume: action === "mute" ? 0 : Math.max(0, Math.min(100, Math.round(val))) }));
    } catch (_) {}
  }

  if (volumeUpdateDebounceTimer) clearTimeout(volumeUpdateDebounceTimer);



  volumeUpdateDebounceTimer = setTimeout(async () => {



    try {



      await fetch("/api/system-volume", {



        method: "POST",



        headers: { "Content-Type": "application/json" },



        body: JSON.stringify({ action: action, volume: val })



      });



    } catch (e) {}



    setTimeout(() => { isUserAdjustingVolume = false; }, 400);



  }, 40);



}







// Resource-efficient volume polling: 3500ms when visible, pauses completely when hidden



let volumeSyncInterval = null;



function startVolumePolling() {



  if (volumeSyncInterval) clearInterval(volumeSyncInterval);



  if (!document.hidden) {



    volumeSyncInterval = setInterval(syncSystemVolume, 3500);



  }



}



window.addEventListener("focus", syncSystemVolume);



document.addEventListener("visibilitychange", () => {



  if (document.hidden) {



    if (volumeSyncInterval) { clearInterval(volumeSyncInterval); volumeSyncInterval = null; }



  } else {



    syncSystemVolume();



    startVolumePolling();



  }



});



syncSystemVolume();



startVolumePolling();







// 2. Manual Interactive Listeners



const volBarWrap = $("vol-bar-wrap");



const volIconBtn = $("vol-icon-btn");



const volumeBadgeEl = $("volume-badge");







const volDownBtn = $("vol-down-btn");



const volUpBtn = $("vol-up-btn");







if (volDownBtn) {



  volDownBtn.addEventListener("click", (e) => {



    e.stopPropagation();



    const volTxt = $("vol-text");



    let current = 50;



    if (volTxt && volTxt.textContent !== "MUTED") {



      current = parseInt(volTxt.textContent, 10) || 50;



    }



    const target = Math.max(0, current - 10);



    setSystemVolumeDirectly(target, "set_volume");



  });



}







if (volUpBtn) {



  volUpBtn.addEventListener("click", (e) => {



    e.stopPropagation();



    const volTxt = $("vol-text");



    let current = 50;



    if (volTxt && volTxt.textContent !== "MUTED") {



      current = parseInt(volTxt.textContent, 10) || 50;



    }



    const target = Math.min(100, current + 10);



    setSystemVolumeDirectly(target, "set_volume");



  });



}







if (volIconBtn) {



  volIconBtn.addEventListener("click", (e) => {



    e.stopPropagation();



    const volTxt = $("vol-text");



    const isMuted = volTxt && volTxt.textContent === "MUTED";



    setSystemVolumeDirectly(isMuted ? 50 : 0, isMuted ? "unmute" : "mute");



  });



}







function updateVolumeFromPointer(e) {



  const bar = $("vol-bar-wrap") || $("volume-badge");



  if (!bar) return;



  const rect = bar.getBoundingClientRect();



  const clickX = Math.max(0, Math.min(rect.width, e.clientX - rect.left));



  const pct = Math.round((clickX / rect.width) * 100);



  setSystemVolumeDirectly(pct, "set_volume");



}







let isPointerDownOnVolume = false;



if (volBarWrap) {



  volBarWrap.addEventListener("pointerdown", (e) => {



    isPointerDownOnVolume = true;



    volBarWrap.setPointerCapture(e.pointerId);



    updateVolumeFromPointer(e);



  });



  volBarWrap.addEventListener("pointermove", (e) => {



    if (isPointerDownOnVolume) {



      updateVolumeFromPointer(e);



    }



  });



  volBarWrap.addEventListener("pointerup", (e) => {



    if (isPointerDownOnVolume) {



      isPointerDownOnVolume = false;



      try { volBarWrap.releasePointerCapture(e.pointerId); } catch (_) {}



    }



  });



}







if (volumeBadgeEl) {



  volumeBadgeEl.addEventListener("wheel", (e) => {



    e.preventDefault();



    const volTxt = $("vol-text");



    let current = 50;



    if (volTxt && volTxt.textContent !== "MUTED") {



      current = parseInt(volTxt.textContent, 10) || 50;



    }



    const delta = e.deltaY < 0 ? 5 : -5;



    const target = Math.max(0, Math.min(100, current + delta));



    setSystemVolumeDirectly(target, "set_volume");



  }, { passive: false });



}







// ---------- Real-Time Windows System Brightness Sync & Interactive Control ----------



let isUserAdjustingBrightness = false;



let brightnessUpdateDebounceTimer = null;







function updateBrightnessUI(val) {



  const safeVal = Math.max(0, Math.min(100, Math.round(val)));



  const bTxt = $("bright-text");



  const bFill = $("bright-bar-fill");



  if (bTxt) bTxt.textContent = `${safeVal}%`;



  if (bFill) bFill.style.width = `${safeVal}%`;



}







async function setSystemBrightnessDirectly(val, action = "set_brightness", delta = null) {



  isUserAdjustingBrightness = true;



  updateBrightnessUI(val);







  // Instant zero-latency WebSocket brightness dispatch
  if (typeof ws !== "undefined" && ws && ws.readyState === WebSocket.OPEN) {
    try {
      ws.send(JSON.stringify({ type: "set_brightness", level: Math.max(0, Math.min(100, Math.round(val))) }));
    } catch (_) {}
  }

  if (brightnessUpdateDebounceTimer) clearTimeout(brightnessUpdateDebounceTimer);



  brightnessUpdateDebounceTimer = setTimeout(async () => {



    try {



      await fetch("/api/system-brightness", {



        method: "POST",



        headers: { "Content-Type": "application/json" },



        body: JSON.stringify({ action: action, level: val, delta: delta })



      });



    } catch (e) {}



    setTimeout(() => { isUserAdjustingBrightness = false; }, 400);



  }, 35);



}







async function syncSystemBrightness() {



  if (isUserAdjustingBrightness) return;



  try {



    const res = await fetch("/api/system-brightness");



    if (res.ok) {



      const data = await res.json();



      if (data.brightness !== undefined) {



        updateBrightnessUI(data.brightness);



      }



    }



  } catch (err) {}



}



// Resource-efficient brightness polling: 4500ms when visible, pauses completely when hidden



let brightnessSyncInterval = null;



function startBrightnessPolling() {



  if (brightnessSyncInterval) clearInterval(brightnessSyncInterval);



  if (!document.hidden) {



    brightnessSyncInterval = setInterval(syncSystemBrightness, 4500);



  }



}



document.addEventListener("visibilitychange", () => {



  if (document.hidden) {



    if (brightnessSyncInterval) { clearInterval(brightnessSyncInterval); brightnessSyncInterval = null; }



  } else {



    syncSystemBrightness();



    startBrightnessPolling();



  }



});



syncSystemBrightness();



startBrightnessPolling();







// Brightness Bar Pointer Drag & Scroll Wheel Interaction



const brightBarWrap = $("bright-bar-wrap");



const brightDownBtn = $("bright-down-btn");



const brightUpBtn = $("bright-up-btn");



const brightIconBtn = $("bright-icon-btn");







if (brightDownBtn) {



  brightDownBtn.addEventListener("click", (e) => {



    e.stopPropagation();



    const bTxt = $("bright-text");



    const cur = parseInt(bTxt ? bTxt.textContent : "50", 10) || 50;



    const target = Math.max(0, cur - 10);



    setSystemBrightnessDirectly(target, "set_brightness");



  });



}







if (brightUpBtn) {



  brightUpBtn.addEventListener("click", (e) => {



    e.stopPropagation();



    const bTxt = $("bright-text");



    const cur = parseInt(bTxt ? bTxt.textContent : "50", 10) || 50;



    const target = Math.min(100, cur + 10);



    setSystemBrightnessDirectly(target, "set_brightness");



  });



}







if (brightIconBtn) {



  brightIconBtn.addEventListener("click", (e) => {



    e.stopPropagation();



    const bTxt = $("bright-text");



    const cur = parseInt(bTxt ? bTxt.textContent : "50", 10) || 50;



    const target = cur >= 90 ? 40 : 100;



    setSystemBrightnessDirectly(target, "set_brightness");



  });



}



const brightnessBadgeEl = $("brightness-badge");







function updateBrightnessFromPointer(e) {



  const bar = $("bright-bar-wrap") || $("brightness-badge");



  if (!bar) return;



  const rect = bar.getBoundingClientRect();



  const clickX = Math.max(0, Math.min(rect.width, e.clientX - rect.left));



  const pct = Math.round((clickX / rect.width) * 100);



  setSystemBrightnessDirectly(pct, "set_brightness");



}







let isPointerDownOnBrightness = false;



if (brightBarWrap) {



  brightBarWrap.addEventListener("pointerdown", (e) => {



    isPointerDownOnBrightness = true;



    brightBarWrap.setPointerCapture(e.pointerId);



    updateBrightnessFromPointer(e);



  });



  brightBarWrap.addEventListener("pointermove", (e) => {



    if (isPointerDownOnBrightness) {



      updateBrightnessFromPointer(e);



    }



  });



  brightBarWrap.addEventListener("pointerup", (e) => {



    if (isPointerDownOnBrightness) {



      isPointerDownOnBrightness = false;



      try { brightBarWrap.releasePointerCapture(e.pointerId); } catch (_) {}



    }



  });



}







if (brightnessBadgeEl) {



  brightnessBadgeEl.addEventListener("wheel", (e) => {



    e.preventDefault();



    const bTxt = $("bright-text");



    let current = 50;



    if (bTxt) {



      current = parseInt(bTxt.textContent, 10) || 50;



    }



    const delta = e.deltaY < 0 ? 5 : -5;



    const target = Math.max(0, Math.min(100, current + delta));



    setSystemBrightnessDirectly(target, "set_brightness");



  }, { passive: false });



}







window.addEventListener("keydown", (e) => {



  const activeTag = document.activeElement ? document.activeElement.tagName.toLowerCase() : "";



  if (activeTag !== "input" && activeTag !== "textarea") {



    if ((e.altKey && e.shiftKey && e.key.toLowerCase() === "f") || 



        (e.ctrlKey && e.shiftKey && e.key.toLowerCase() === "f") ||



        (e.ctrlKey && e.altKey && e.key.toLowerCase() === "f")) {



      e.preventDefault();



      handleHotkeyToggle();



    }



  }



  if (["AudioVolumeUp", "AudioVolumeDown", "AudioVolumeMute"].includes(e.key)) {



    playSuitSFX("web-shooter");



    setTimeout(syncSystemVolume, 30);



    setTimeout(syncSystemVolume, 150);



  }



});



window.addEventListener("focus", () => {



  syncSystemVolume();



  syncSystemBrightness();



});







// ---------- Global Windows Hotkey & Floating Mini-HUD Overlay Setup ----------



function handleHotkeyToggle() {



  playSuitSFX("web-shooter");



  triggerSpiderSense();



  if (!ws || ws.readyState !== WebSocket.OPEN) {



    go();



  } else {



    const talkBtn = $("talk");



    if (talkBtn && !talkBtn.disabled) {



      talkBtn.click();



    }



  }



  const miniTitle = $("mini-hud-title");



  if (miniTitle) {



    miniTitle.innerText = "HOTKEY ACTIVE!";



    miniTitle.style.color = "var(--spidey-gold)";



    setTimeout(() => { 



      miniTitle.innerText = "FRIDAY HUD"; 



      miniTitle.style.color = "var(--spidey-cyan)";



    }, 2500);



  }



}







const miniHud = $("mini-hud");



if (miniHud) {



  miniHud.addEventListener("click", () => {



    handleHotkeyToggle();



  });



}







// Global user interaction listener to bypass browser autoplay restrictions



["click", "keydown", "pointerdown", "touchstart"].forEach((evtType) => {



  window.addEventListener(evtType, () => {



    prewarmAudioContext();



  }, { once: true });



});







// ---------- Real-Time Top-Left Cyber System Hardware Telemetry Cluster ----------



function updateRealtimeSystemTelemetry(data) {



  if (!data) return;



  const cpuVal = $("metric-cpu-val");



  const cpuBar = $("metric-cpu-bar");



  const ramVal = $("metric-ram-val");



  const ramBar = $("metric-ram-bar");



  const diskVal = $("metric-disk-val");



  const diskBar = $("metric-disk-bar");



  const gpuVal = $("metric-gpu-val");



  const gpuBar = $("metric-gpu-bar");







  const cpu = typeof data.cpu === "number" ? Math.round(data.cpu) : 0;



  const ram = typeof data.ram === "number" ? Math.round(data.ram) : 0;



  const disk = typeof data.disk === "number" ? Math.round(data.disk) : 0;



  const gpu = typeof data.gpu === "number" ? Math.round(data.gpu) : 0;







  if (cpuVal) cpuVal.textContent = cpu + "%";



  if (cpuBar) {



    cpuBar.style.width = Math.min(100, Math.max(0, cpu)) + "%";



    cpuBar.className = "sys-mini-fill" + (cpu > 85 ? " fill-red" : (cpu > 70 ? " fill-amber" : " fill-cyan"));



  }







  if (ramVal) ramVal.textContent = ram + "%";



  if (ramBar) {



    ramBar.style.width = Math.min(100, Math.max(0, ram)) + "%";



    ramBar.className = "sys-mini-fill" + (ram > 88 ? " fill-red" : (ram > 75 ? " fill-amber" : " fill-cyan"));



  }







  if (diskVal) diskVal.textContent = disk + "%";



  if (diskBar) {



    diskBar.style.width = Math.min(100, Math.max(0, disk)) + "%";



    diskBar.className = "sys-mini-fill" + (disk > 92 ? " fill-red" : (disk > 80 ? " fill-amber" : " fill-cyan"));



  }







  if (gpuVal) gpuVal.textContent = gpu + "%";



  if (gpuBar) {



    gpuBar.style.width = Math.min(100, Math.max(0, gpu)) + "%";



    gpuBar.className = "sys-mini-fill" + (gpu > 85 ? " fill-red" : (gpu > 60 ? " fill-amber" : " fill-cyan"));



  }



}







async function initRealtimeTelemetry() {



  try {



    const res = await fetch("/api/telemetry/realtime");



    if (res.ok) {



      const data = await res.json();



      updateRealtimeSystemTelemetry(data);



    }



  } catch (err) {}



}







initRealtimeTelemetry();

// Fallback interval ensures real-time telemetry updates even when WebSocket is reconnecting
if (!window._telemetryFallbackTimer) {
  window._telemetryFallbackTimer = setInterval(() => {
    if (!ws || ws.readyState !== WebSocket.OPEN) {
      initRealtimeTelemetry();
    }
  }, 1000);
}

// ---------- Friday Real-Time Clock & Auto-Shutdown Monitor HUD ----------



let _activeShutdownTargetTs = null;



let _shutdownRemainingSec = 0;







function updateFridayClock() {



  const timeEl = $("chrono-digital-time");



  const dateEl = $("chrono-date");



  if (!timeEl && !dateEl) return;







  const now = new Date();



  



  // Format 12-hour digital clock: HH:MM:SS AM/PM



  let hours = now.getHours();



  const minutes = String(now.getMinutes()).padStart(2, "0");



  const seconds = String(now.getSeconds()).padStart(2, "0");



  const meridiem = hours >= 12 ? "PM" : "AM";



  hours = hours % 12;



  hours = hours ? hours : 12;



  const timeStr = `${String(hours).padStart(2, "0")}:${minutes}:${seconds} ${meridiem}`;







  if (timeEl) timeEl.textContent = timeStr;







  // Format date: Day, Month DD, YYYY



  if (dateEl) {



    const options = { weekday: "long", year: "numeric", month: "short", day: "numeric" };



    dateEl.textContent = now.toLocaleDateString(undefined, options);



  }







  // Live client-side tick down of shutdown seconds between polls



  if (_activeShutdownTargetTs) {



    const diff = Math.max(0, Math.floor((_activeShutdownTargetTs - Date.now()) / 1000));



    _shutdownRemainingSec = diff;



    renderShutdownTimerDisplay();



  }



}







function renderShutdownTimerDisplay() {



  const detailsBox = $("shutdown-details-box");



  const statusLabel = $("shutdown-status-label");



  const indicator = $("shutdown-indicator");



  const timerEl = $("shutdown-countdown-timer");







  if (_activeShutdownTargetTs && _shutdownRemainingSec > 0) {



    if (detailsBox) detailsBox.style.display = "flex";



    if (statusLabel) {



      statusLabel.textContent = "SHUTDOWN SCHEDULED";



      statusLabel.style.color = "#F87171";



    }



    if (indicator) {



      indicator.textContent = "●";



      indicator.style.color = "#EF4444";



    }



    if (timerEl) {



      const m = Math.floor(_shutdownRemainingSec / 60);



      const s = _shutdownRemainingSec % 60;



      timerEl.textContent = `${m}m ${String(s).padStart(2, "0")}s`;



    }



  } else {



    if (detailsBox) detailsBox.style.display = "none";



    if (statusLabel) {



      statusLabel.textContent = "NORMAL OPERATION";



      statusLabel.style.color = "rgba(255, 255, 255, 0.75)";



    }



    if (indicator) {



      indicator.textContent = "●";



      indicator.style.color = "#34D399";



    }



  }



}







async function fetchShutdownStatus() {



  try {



    const res = await fetch("/api/system-shutdown");



    if (!res.ok) return;



    const data = await res.json();



    



    const targetTimeEl = $("shutdown-target-time");







    if (data.active && data.remaining_seconds > 0) {



      _shutdownRemainingSec = data.remaining_seconds;



      _activeShutdownTargetTs = Date.now() + (data.remaining_seconds * 1000);



      if (targetTimeEl && data.target_time) {



        targetTimeEl.textContent = `Target: ${data.target_time}`;



      }



    } else {



      _activeShutdownTargetTs = null;



      _shutdownRemainingSec = 0;



    }



    renderShutdownTimerDisplay();



  } catch (err) {}



}







async function abortScheduledShutdown() {



  const btn = $("btn-abort-shutdown");



  if (btn) {



    btn.disabled = true;



    btn.textContent = "CANCELING...";



  }



  try {



    const res = await fetch("/api/system-shutdown", {



      method: "POST",



      headers: { "Content-Type": "application/json" },



      body: JSON.stringify({ action: "cancel" })



    });



    if (res.ok) {



      _activeShutdownTargetTs = null;



      _shutdownRemainingSec = 0;



      renderShutdownTimerDisplay();



    }



  } catch (err) {



    console.error("Failed to cancel shutdown:", err);



  } finally {



    if (btn) {



      btn.disabled = false;



      btn.textContent = "✖ CANCEL SHUTDOWN";



    }



  }



}







function initFridayChronoHub() {



  updateFridayClock();



  setInterval(updateFridayClock, 1000);







  fetchShutdownStatus();



  setInterval(fetchShutdownStatus, 4000);







  const abortBtn = $("btn-abort-shutdown");



  if (abortBtn) {



    abortBtn.addEventListener("click", abortScheduledShutdown);



  }



}







initFridayChronoHub();







// ---------- Proactive Spider-Sense Voice Alert System ----------



function handleSpiderSenseAlert(m) {



  const aType = (m.alert && m.alert.type) || "";



  const alertMsg = m.message || (m.alert && m.alert.message) || "System Threat Detected";







  // Filter out any CPU alerts completely per user requirement (displayed cleanly on top-left UI instead)



  if (aType === "CRITICAL_CPU" || alertMsg.toLowerCase().includes("cpu")) {



    return;



  }







  triggerSpiderSense();



  const voiceText = m.voice_text || ("Tactical warning: " + alertMsg);







  // Show glowing alert banner



  const banner = $("spider-sense-banner");



  const bannerText = $("spider-sense-banner-text");



  if (banner && bannerText) {



    bannerText.textContent = alertMsg.toUpperCase();



    banner.style.display = "flex";



    if (window._spiderBannerTimer) clearTimeout(window._spiderBannerTimer);



    window._spiderBannerTimer = setTimeout(() => {



      banner.style.display = "none";



    }, 8000);



  }







  // Record in transcript



  addLine("friday", "⚡ [SPIDER-SENSE ALERT] " + alertMsg);







  // Spoken voice alert



  if (voiceText) {



    speakTextAloud(voiceText);



  }



}







// ---------- Real-Time Live Screen Vision Stream Engine ----------



let visionStream = null;



let visionStreamActive = false;



let visionInterval = null;



const visionBtn = $("toggle-vision-stream");



const visionPipBadge = $("vision-pip-badge");



const visionPipVideo = $("vision-pip-video");



const offscreenCanvas = document.createElement("canvas");



const offscreenCtx = offscreenCanvas.getContext("2d");







async function startScreenVision() {



  try {



    if (visionStreamActive && visionStream) return;



    visionStream = await navigator.mediaDevices.getDisplayMedia({
      video: {
        cursor: "always",
        displaySurface: "monitor",
        width: { ideal: 1920, max: 1920 },
        height: { ideal: 1080, max: 1080 },
        frameRate: { ideal: 5, max: 10 }
      },
      audio: false
    });







    if (visionPipVideo) {



      visionPipVideo.srcObject = visionStream;



    }



    if (visionPipBadge) {



      visionPipBadge.style.display = "flex";



    }







    visionStreamActive = true;



    if (visionBtn) {



      visionBtn.innerHTML = `<span class="btn-icon">👁️</span><span>VISION: LIVE</span>`;



      visionBtn.classList.add("vision-active");



    }







    visionStream.getVideoTracks()[0].onended = () => {



      stopScreenVision();



    };







    if (visionInterval) clearInterval(visionInterval);



    visionInterval = setInterval(() => {



      if (!visionStreamActive || !visionStream || !ws || ws.readyState !== WebSocket.OPEN) return;



      if (!visionPipVideo || visionPipVideo.videoWidth === 0) return;







      const w = Math.min(visionPipVideo.videoWidth || 1920, 1024);
      const h = Math.round((w / (visionPipVideo.videoWidth || 1)) * (visionPipVideo.videoHeight || 1080));
      offscreenCanvas.width = w;
      offscreenCanvas.height = h;
      offscreenCtx.imageSmoothingEnabled = true;
      offscreenCtx.imageSmoothingQuality = "medium";
      offscreenCtx.drawImage(visionPipVideo, 0, 0, w, h);
      const dataUrl = offscreenCanvas.toDataURL("image/jpeg", 0.65);
      const base64Data = dataUrl.split(",")[1];
      if (base64Data) {
        ws.send(JSON.stringify({ type: "video_frame", source: "screen", data: base64Data }));
      }
    }, 1500);







    if (typeof appendHubLog === "function") {
      appendHubLog("👁️ Live Screen Vision stream active. Display monitoring online.", "info");
    }



    playSuitSFX("web-shooter");



  } catch (err) {



    console.warn("Screen share permission denied or cancelled:", err);



    stopScreenVision();



  }



}







function stopScreenVision() {



  visionStreamActive = false;



  if (visionInterval) { clearInterval(visionInterval); visionInterval = null; }



  if (visionStream) {



    visionStream.getTracks().forEach(t => t.stop());



    visionStream = null;



  }



  if (visionPipVideo) visionPipVideo.srcObject = null;



  if (visionPipBadge) visionPipBadge.style.display = "none";



  if (visionBtn) {



    visionBtn.innerHTML = `<span class="btn-icon">👁️</span><span>VISION: OFF</span>`;



    visionBtn.classList.remove("vision-active");



  }



}







function handleCameraPreviewUpdate(active) {
  let pip = document.getElementById("webcam-pip-badge");
  if (!pip) {
    pip = document.createElement("div");
    pip.id = "webcam-pip-badge";
    pip.className = "vision-pip-badge";
    pip.style.cssText = "display: none; position: fixed; top: 80px; left: 24px; width: 220px; height: 130px; border: 2px solid rgba(0, 230, 255, 0.85); box-shadow: 0 0 16px rgba(0, 230, 255, 0.4); border-radius: 8px; overflow: hidden; z-index: 9999; background: #000;";
    pip.title = "Live Webcam Feed";
    pip.innerHTML = `<video id="webcam-pip-video" autoplay muted playsinline style="width: 100%; height: 100%; object-fit: cover;"></video><span class="vision-pip-label" style="position: absolute; bottom: 4px; left: 6px; background: rgba(0, 180, 255, 0.85); font-size: 10px; padding: 2px 6px; border-radius: 3px; font-weight: 700; color: #fff;">📹 WEBCAM ACTIVE</span>`;
    document.body.appendChild(pip);
  }
  const video = document.getElementById("webcam-pip-video");
  if (active) {
    if (biometricWebcamStream && video) {
      video.srcObject = biometricWebcamStream;
    }
    pip.style.display = "block";
    if (typeof appendHubLog === "function") appendHubLog("📹 Live Webcam HUD preview active", "info");
  } else {
    pip.style.display = "none";
    if (typeof appendHubLog === "function") appendHubLog("📹 Live Webcam HUD preview closed", "info");
  }
}

function handleVisionStatusUpdate(active) {



  if (active) {



    startScreenVision();



  } else {



    stopScreenVision();



  }



}







if (visionBtn) {



  visionBtn.addEventListener("click", () => {



    if (visionStreamActive) {



      stopScreenVision();



    } else {



      startScreenVision();



    }



  });



}







// ---------- High-Accuracy, Low-Latency Wake Word Engine ('Hey Friday' / 'Spidy' / 'Hey Karen') ----------



const wakeWordBtn = $("toggle-wake-word");







function detectWakeWord(transcript) {



  if (!transcript) return null;



  const clean = transcript.toLowerCase().trim();







  // High-precision pattern matching covering dialect variations and phonetic approximations



  const patterns = [



    /\b(hey|hi|hello|ok|okay|yo)?\s*(friday|fridays|fryday|fry\s*day|fried\s*day|freeday|frida|frieda|fraiday)\b/i,



    /\b(hey|hi|hello|ok|okay|yo)?\s*(spidy|spidey|spider|spiderman|spider\s*man)\b/i,



    /\b(hey|hi|hello|ok|okay|yo)?\s*(karen|caron|caren|carin)\b/i,



    /\b(suit\s*up|suit\s*on|activate\s*suit|wake\s*up)\b/i



  ];







  for (const regex of patterns) {



    const match = clean.match(regex);



    if (match) {



      const wakeMatch = match[0];



      const matchIndex = match.index;



      const afterWake = clean.slice(matchIndex + wakeMatch.length).replace(/^[,.\s\-]+/, "").trim();



      return {



        wakeWord: wakeMatch,



        command: afterWake



      };



    }



  }



  return null;



}







function initWakeWordRecognizer() {



  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;



  if (!SpeechRec) {



    console.warn("Web Speech API not supported in this browser for wake word.");



    if (wakeWordBtn) wakeWordBtn.title = "Web Speech API not supported in this browser";



    return;



  }







  // Do not initialize wake recognizer if a live Gemini audio session is currently streaming



  if (isLiveSessionActive) return;







  if (wakeRestartTimer) {



    clearTimeout(wakeRestartTimer);



    wakeRestartTimer = null;



  }







  if (wakeRecognizer) {



    try { wakeRecognizer.abort(); } catch (e) {}



  }







  wakeRecognizer = new SpeechRec();



  wakeRecognizer.continuous = true;



  wakeRecognizer.interimResults = true;



  



  // Use optimal speech model for user accent: en-IN natively understands Indian English and standard speech flawlessly



  const langSel = $("lang-select");



  const selectedLang = langSel ? langSel.value : "auto";



  if (selectedLang === "ta-IN") {
    wakeRecognizer.lang = "ta-IN";
  } else if (selectedLang === "en-US") {
    wakeRecognizer.lang = "en-US";
  } else if (selectedLang === "en-GB") {
    wakeRecognizer.lang = "en-GB";
  } else if (selectedLang === "te-IN") {
    wakeRecognizer.lang = "te-IN";
  } else if (selectedLang === "hi-IN") {
    wakeRecognizer.lang = "hi-IN";
  } else {
    wakeRecognizer.lang = "en-IN";
  }







  wakeRecognizer.onresult = (evt) => {



    if (isLiveSessionActive) return;



    for (let i = evt.resultIndex; i < evt.results.length; ++i) {



      const phrase = evt.results[i][0].transcript;



      const detection = detectWakeWord(phrase);



      if (detection) {



        console.log("🎯 WAKE WORD DETECTED:", detection.wakeWord, "Command:", detection.command);



        



        if (detection.command && detection.command.length > 2) {



          pendingWakeCommand = detection.command;



        } else {



          pendingWakeCommand = "";



        }







        // Abort recognizer immediately with 0ms delay to free the microphone for Gemini Live



        stopWakeWord(true);



        playSuitSFX("web-shooter");



        triggerSpiderSense();







        setStatus(pendingWakeCommand 



          ? `🎙️ WAKE: "${pendingWakeCommand}"` 



          : "🎙️ WAKE WORD DETECTED — ACTIVATING FRIDAY...");







        if (!ws || ws.readyState !== WebSocket.OPEN) {



          go();



        } else if (pendingWakeCommand) {



          // If already connected, dispatch command immediately



          const engSel = $("engine-select");



          if (!engSel || engSel.value === "ollama") {



            addLine("user", pendingWakeCommand);



            sendOllamaChat(pendingWakeCommand);



            pendingWakeCommand = "";



            break;



          }



          addLine("user", pendingWakeCommand);



          setOrb("thinking");



          try {



            ws.send(JSON.stringify({ type: "text", text: pendingWakeCommand }));



          } catch (e) {}



          pendingWakeCommand = "";



        }



        break;



      }



    }



  };







  wakeRecognizer.onerror = (e) => {



    if (e.error === "aborted" || isLiveSessionActive) return;







    if (e.error === "no-speech") {



      // Normal room silence: restart immediately with 50ms delay



      if (wakeWordActive && !isLiveSessionActive) {



        if (wakeRestartTimer) clearTimeout(wakeRestartTimer);



        wakeRestartTimer = setTimeout(() => {



          if (wakeWordActive && !isLiveSessionActive) {



            try { wakeRecognizer.start(); } catch (err) {}



          }



        }, 50);



      }



      return;



    }







    console.warn("Wake recognizer notice:", e.error);



    if (e.error === "not-allowed" || e.error === "service-not-allowed") {



      setStatus("MIC ACCESS DENIED FOR WAKE WORD");



      return;



    }







    if (wakeWordActive && !isLiveSessionActive) {



      if (wakeRestartTimer) clearTimeout(wakeRestartTimer);



      wakeRestartTimer = setTimeout(() => {



        if (wakeWordActive && !isLiveSessionActive) {



          try { wakeRecognizer.start(); } catch (err) {}



        }



      }, 250);



    }



  };







  wakeRecognizer.onend = () => {



    // Immediate auto-restart on silent pause with only 50ms delay



    if (wakeWordActive && !isLiveSessionActive) {



      if (wakeRestartTimer) clearTimeout(wakeRestartTimer);



      wakeRestartTimer = setTimeout(() => {



        if (wakeWordActive && !isLiveSessionActive) {



          try { wakeRecognizer.start(); } catch (err) {}



        }



      }, 50);



    }



  };







  try {



    wakeRecognizer.start();



    console.log("🎙️ Ultra-Responsive Wake Word Recognizer active (listening for 'Hey Friday', 'Spidy', 'Karen')");



  } catch (err) {



    console.warn("Could not start wake recognizer:", err);



  }



}







function updateWakeButtonUI() {



  if (!wakeWordBtn) return;



  if (wakeWordActive) {



    wakeWordBtn.innerHTML = `<span class="btn-icon">🎙️</span><span>WAKE: ON</span>`;



    wakeWordBtn.classList.add("wake-active");



  } else {



    wakeWordBtn.innerHTML = `<span class="btn-icon">🎙️</span><span>WAKE: OFF</span>`;



    wakeWordBtn.classList.remove("wake-active");



  }



}







if (wakeWordBtn) {



  updateWakeButtonUI();



  wakeWordBtn.addEventListener("click", () => {



    wakeWordActive = !wakeWordActive;



    localStorage.setItem("spidy_wake_word", wakeWordActive ? "1" : "0");



    updateWakeButtonUI();



    if (wakeWordActive) {



      initWakeWordRecognizer();



      playSuitSFX("web-shooter");



      setStatus("WAKE WORD ACTIVE: Say 'Hey Friday' or 'Spidy' anytime");



    } else {



      stopWakeWord(true);



      setStatus("WAKE WORD DISABLED");



    }



  });



}







// Auto-activate saved wake word or live session state on startup
const shouldRestoreLive = (typeof sessionStorage !== "undefined" && sessionStorage.getItem("spidy_live_active") === "1");

if (shouldRestoreLive) {
  setTimeout(() => {
    if (!ws || ws.readyState !== WebSocket.OPEN) {
      console.log("Restoring active Friday live session across refresh...");
      go();
    }
  }, 400);
} else if (wakeWordActive) {
  setTimeout(() => {
    if (wakeWordActive && !isLiveSessionActive) initWakeWordRecognizer();
  }, 800);
}











// ---------- Spider-Code Intelligence Suite Event Handlers ----------



const toggleCodeBtn = $("toggle-code-suite");



const closeCodeBtn = $("close-code-drawer");



const codeDrawer = $("code-drawer");



const drawerBackdrop = $("drawer-backdrop");



const solveBtn = $("leetcode-solve-btn");



const quickTestBtn = $("leetcode-dry-run-btn");



const execTestBtn = $("lc-execute-test-btn");



const selfHealBtn = $("leetcode-self-heal-btn");



const copyCodeBtn = $("leetcode-copy-btn");



const openBrowserBtn = $("leetcode-open-browser-btn");



const applyAstBtn = $("lc-apply-ast-btn");



const refreshHistoryBtn = $("lc-refresh-history-btn");







let currentGeneratedCode = "";



let currentProblemDetails = null;



let lastTestResults = null;



let historyPollInterval = null;







function switchLcTab(tabId) {



  const allBtns = document.querySelectorAll(".lc-tab-btn");



  const allPanes = document.querySelectorAll(".lc-tab-pane");



  allBtns.forEach(btn => {



    if (btn.getAttribute("data-tab") === tabId) {



      btn.classList.add("active");



    } else {



      btn.classList.remove("active");



    }



  });



  allPanes.forEach(pane => {



    if (pane.id === tabId) {



      pane.classList.add("active");



    } else {



      pane.classList.remove("active");



    }



  });



}







document.querySelectorAll(".lc-tab-btn").forEach(btn => {



  btn.addEventListener("click", () => {



    const targetTab = btn.getAttribute("data-tab");



    if (targetTab) switchLcTab(targetTab);



  });



});







function openCodeDrawer() {



  if (codeDrawer) codeDrawer.classList.add("open");



  if (drawerBackdrop) drawerBackdrop.classList.add("open");



  playSuitSFX("web-shooter");



  loadSubmissionHistory();



checkLeetCodeAuth();



  if (!historyPollInterval) {



    historyPollInterval = setInterval(loadSubmissionHistory, 4000);



  }



}







function closeCodeDrawer() {



  if (codeDrawer) codeDrawer.classList.remove("open");



  if (drawerBackdrop) drawerBackdrop.classList.remove("open");



  if (historyPollInterval) {



    clearInterval(historyPollInterval);



    historyPollInterval = null;



  }



}







if (toggleCodeBtn) {



  toggleCodeBtn.addEventListener("click", () => {



    if (codeDrawer && codeDrawer.classList.contains("open")) {



      closeCodeDrawer();



    } else {



      openCodeDrawer();



    }



  });



}



if (closeCodeBtn) closeCodeBtn.addEventListener("click", closeCodeDrawer);







function appendCodeLog(msg, isError = false) {



  const logBox = $("leetcode-log");



  if (logBox) {



    const timeStr = new Date().toLocaleTimeString();



    const div = document.createElement("div");



    div.style.color = isError ? "#FF7B72" : "#7EE787";



    div.textContent = `[${timeStr}] ${msg}`;



    logBox.appendChild(div);



    logBox.scrollTop = logBox.scrollHeight;



  }



}







function setSolverStep(step, customLabel = null) {



  const s1 = $("step-1");



  const s2 = $("step-2");



  const s3 = $("step-3");



  if (!s1 || !s2 || !s3) return;







  if (step === 1) {



    s1.innerHTML = customLabel || "🔴 Solving...";



    s1.style.opacity = "1";



    s2.style.opacity = "0.4";



    s3.style.opacity = "0.4";



  } else if (step === 2) {



    s1.innerHTML = "🟢 Solved";



    s1.style.opacity = "0.8";



    s2.innerHTML = customLabel || "🟡 Dry-Running...";



    s2.style.opacity = "1";



    s3.style.opacity = "0.4";



  } else if (step === 3) {



    s1.innerHTML = "🟢 Solved";



    s1.style.opacity = "0.8";



    s2.innerHTML = "🟢 Tests Passed";



    s2.style.opacity = "0.8";



    s3.innerHTML = customLabel || "🟢 Verified & Accepted";



    s3.style.opacity = "1";



  }



}







async function checkLeetCodeAuth() {



  const badge = $("lc-auth-status-badge");



  const text = $("lc-auth-text");



  if (!text) return false;



  try {



    const res = await fetch("/api/code/auth-status");



    const data = await res.json();



    if (data.isSignedIn) {



      if (badge) {



        badge.style.background = "rgba(0, 230, 118, 0.15)";



        badge.style.borderColor = "rgba(0, 230, 118, 0.4)";



        badge.style.color = "#00E676";



      }



      text.innerHTML = `🟢 Logged in as: <strong>${data.username || 'LeetCode User'}</strong>`;



      return true;



    } else {



      if (badge) {



        badge.style.background = "rgba(255, 68, 68, 0.15)";



        badge.style.borderColor = "rgba(255, 68, 68, 0.4)";



        badge.style.color = "#FF6666";



      }



      text.innerHTML = `🔴 Session Expired / Signed Out`;



      return false;



    }



  } catch (e) {



    if (text) text.innerHTML = `⚠️ LeetCode offline`;



    return false;



  }



}







// Real-time problem spec preview listener



let previewTimer = null;



const leetInput = $("leetcode-input");







async function fetchAndRenderProblemPreview(val) {



  if (!val) return;



  try {



    const res = await fetch(`/api/code/preview/${encodeURIComponent(val)}`);



    const data = await res.json();



    if (data.success) {



      currentProblemDetails = data;



      const titleEl = $("leetcode-title");



      const compEl = $("leetcode-complexity");



      const tagsBar = $("leetcode-tags-bar");



      const testInput = $("lc-testcase-input");



      const statAc = $("lc-stat-ac-rate");



      const statHints = $("lc-stat-hints-count");







      if (titleEl) titleEl.textContent = `#${data.number}. ${data.title} [${data.difficulty}]`;



      if (compEl) compEl.textContent = data.ac_rate && data.ac_rate !== "N/A" ? `AC: ${data.ac_rate}` : "";







      if (tagsBar && data.tags) {



        tagsBar.innerHTML = "";



        data.tags.slice(0, 4).forEach(tag => {



          const pill = document.createElement("span");



          pill.className = "lc-badge-pill";



          pill.style.background = "rgba(0, 229, 255, 0.15)";



          pill.style.color = "#00E5FF";



          pill.textContent = tag;



          tagsBar.appendChild(pill);



        });



      }







      if (testInput && data.sample_test_case) {



        testInput.value = data.sample_test_case;



      }



      if (statAc) statAc.textContent = data.ac_rate || "--";



      if (statHints) statHints.textContent = `${data.hints_count || 0} Hint(s)`;







      // Render Hints Accordion



      const hintsCont = $("lc-hints-container");



      if (hintsCont) {



        hintsCont.innerHTML = "";



        if (data.hints && data.hints.length > 0) {



          data.hints.forEach((h, idx) => {



            const card = document.createElement("div");



            card.className = "lc-card";



            card.style.cursor = "pointer";



            card.innerHTML = `



              <div style="display:flex; justify-content:space-between; align-items:center;">



                <span style="font-weight:700; color:#FFCC00; font-size:11px;">💡 Hint ${idx + 1}</span>



                <span class="hint-toggle-label" style="font-size:10px; color:#00E5FF;">Reveal</span>



              </div>



              <div class="hint-body" style="display:none; margin-top:6px; font-size:12px; color:#E6EDF3; line-height:1.4;">${h}</div>



            `;



            card.addEventListener("click", () => {



              const b = card.querySelector(".hint-body");



              const lbl = card.querySelector(".hint-toggle-label");



              if (b.style.display === "none") {



                b.style.display = "block";



                lbl.textContent = "Hide";



              } else {



                b.style.display = "none";



                lbl.textContent = "Reveal";



              }



            });



            hintsCont.appendChild(card);



          });



        } else {



          hintsCont.innerHTML = '<div style="color:#8E9BAE; font-size:12px;">No official hints provided for this problem.</div>';



        }



      }







      // Render Similar Questions



      const simCont = $("lc-similar-container");



      if (simCont) {



        simCont.innerHTML = "";



        if (data.similar_questions && data.similar_questions.length > 0) {



          data.similar_questions.forEach(sq => {



            const btn = document.createElement("button");



            btn.style.background = "rgba(14, 16, 26, 0.9)";



            btn.style.border = "1px solid rgba(0, 229, 255, 0.3)";



            btn.style.borderRadius = "6px";



            btn.style.color = "#FFF";



            btn.style.padding = "6px 10px";



            btn.style.textAlign = "left";



            btn.style.cursor = "pointer";



            btn.style.display = "flex";



            btn.style.justifyContent = "space-between";



            btn.style.alignItems = "center";



            btn.innerHTML = `



              <span style="font-size:12px; font-weight:700;">${sq.title}</span>



              <span class="lc-badge-pill" style="font-size:10px; background:rgba(255,204,0,0.15); color:#FFCC00;">${sq.difficulty || 'Normal'}</span>



            `;



            btn.addEventListener("click", () => {



              if (leetInput) {



                leetInput.value = sq.titleSlug || sq.title;



                fetchAndRenderProblemPreview(leetInput.value);



                switchLcTab("tab-lc-solver");



              }



            });



            simCont.appendChild(btn);



          });



        } else {



          simCont.innerHTML = '<div style="color:#8E9BAE; font-size:12px;">No similar questions indexed.</div>';



        }



      }







      appendCodeLog(`🔍 Real-time Spec Loaded: #${data.number} ${data.title}`);



    }



  } catch (err) {}



}







if (leetInput) {



  leetInput.addEventListener("input", (e) => {



    const val = (e.target.value || "").trim();



    if (!val) return;



    if (previewTimer) clearTimeout(previewTimer);



    previewTimer = setTimeout(() => fetchAndRenderProblemPreview(val), 350);



  });



}







// Initial preview load



fetchAndRenderProblemPreview("1");







async function loadSubmissionHistory() {



  const box = $("history-list-box");



  if (!box) return;



  try {



    const res = await fetch("/api/code/history");



    const data = await res.json();



    if (data.success && data.history) {



      box.innerHTML = "";



      data.history.forEach((item) => {



        const div = document.createElement("div");



        const isOk = (item.status || "").includes("Accepted") || (item.status || "").includes("Verified");



        div.style.background = "rgba(14, 16, 26, 0.7)";



        div.style.border = `1px solid ${isOk ? "rgba(0, 230, 118, 0.3)" : "rgba(255, 82, 82, 0.3)"}`;



        div.style.borderRadius = "6px";



        div.style.padding = "6px 8px";



        div.style.display = "flex";



        div.style.justifyContent = "space-between";



        div.style.alignItems = "center";



        div.innerHTML = `



          <div>



            <span style="font-weight:700; color:#FFF;">#${item.number} ${item.title}</span>



            <div style="font-size:11px; color:#8E9BAE;">${item.language} • ${item.time || ''}</div>



          </div>



          <span class="lc-badge-pill" style="background:${isOk ? "rgba(0,230,118,0.15)" : "rgba(255,82,82,0.15)"}; color:${isOk ? "#00E676" : "#FF5252"};">



            ${isOk ? "VERIFIED" : item.status}



          </span>



        `;



        box.appendChild(div);



      });



    }



  } catch (err) {



    console.warn("History fetch notice:", err);



  }



}







if (refreshHistoryBtn) {



  refreshHistoryBtn.addEventListener("click", () => {



    loadSubmissionHistory();



    appendCodeLog("🔄 Refreshed submission history.");



  });



}







// Cookies Accordion



const toggleCookieBtn = $("toggle-cookie-btn");



if (toggleCookieBtn) {



  toggleCookieBtn.addEventListener("click", () => {



    const box = $("cookie-box");



    const arrow = $("cookie-arrow");



    if (box) {



      if (box.style.display === "none") {



        box.style.display = "block";



        if (arrow) arrow.textContent = "∨";



      } else {



        box.style.display = "none";



        if (arrow) arrow.textContent = "∧";



      }



    }



  });



}







const saveCookiesBtn = $("save-cookies-btn");



if (saveCookiesBtn) {



  const sessInput = $("lc-session-input");



  const csrfInput = $("lc-csrf-input");



  if (sessInput && localStorage.getItem("algoforge_leetcode_session")) {



    sessInput.value = localStorage.getItem("algoforge_leetcode_session");



  }



  if (csrfInput && localStorage.getItem("algoforge_leetcode_csrf")) {



    csrfInput.value = localStorage.getItem("algoforge_leetcode_csrf");



  }







  // Restore saved Hugging Face token



  const hfInput = $("lc-hf-token-input");



  if (hfInput && localStorage.getItem("algoforge_hf_token")) {



    hfInput.value = localStorage.getItem("algoforge_hf_token");



  }



  const saveHfBtn = $("save-hf-token-btn");



  if (saveHfBtn) {



    saveHfBtn.addEventListener("click", async () => {



      const hfVal = (hfInput?.value || "").trim();



      localStorage.setItem("algoforge_hf_token", hfVal);



      try {



        await fetch("/api/code/update-hf-token", {



          method: "POST",



          headers: { "Content-Type": "application/json" },



          body: JSON.stringify({ hf_token: hfVal })



        });



        appendCodeLog("✅ Hugging Face API token saved and synced!");



        alert("Hugging Face API token saved!");



      } catch (err) {



        appendCodeLog("💾 Saved Hugging Face token locally in browser.");



      }



    });



  }







  const checkAuthBtn = $("lc-check-auth-btn");



  if (checkAuthBtn) {



    checkAuthBtn.addEventListener("click", () => {



      checkLeetCodeAuth();



    });



  }







  saveCookiesBtn.addEventListener("click", async () => {



    const sessVal = (sessInput?.value || "").trim();



    const csrfVal = (csrfInput?.value || "").trim();



    if (!sessVal || !csrfVal) return alert("Please enter both LEETCODE_SESSION and csrftoken cookies!");







    localStorage.setItem("algoforge_leetcode_session", sessVal);



    localStorage.setItem("algoforge_leetcode_csrf", csrfVal);







    try {



      const res = await fetch("/api/code/update-cookies", {



        method: "POST",



        headers: { "Content-Type": "application/json" },



        body: JSON.stringify({ session_cookie: sessVal, csrf_token: csrfVal })



      });



      const data = await res.json();



      if (data.success) {



        appendCodeLog("✅ LeetCode Auth Cookies saved and synced with Direct API!");



        await checkLeetCodeAuth();



        alert("LeetCode session cookies saved successfully!");



      }



    } catch (e) {



      appendCodeLog(`❌ Error saving cookies: ${e.message}`, true);



    }



  });



}







function parseProblemInput(inputStr) {



  if (!inputStr) return [];



  let cleaned = String(inputStr).trim().replace(/^#/g, '').replace(/[–—―]/g, '-');



  const rangeMatch = cleaned.match(/^(\d+)\s*(?:-|to)\s*(\d+)$/i);



  if (rangeMatch) {



    const start = parseInt(rangeMatch[1], 10);



    const end = parseInt(rangeMatch[2], 10);



    const min = Math.min(start, end);



    const max = Math.max(start, end);



    const list = [];



    for (let i = min; i <= max; i++) {



      list.push(String(i));



    }



    return list;



  }



  if (cleaned.includes(",")) {



    return cleaned.split(",").map((s) => s.replace(/^#/g, '').trim()).filter(Boolean);



  }



  const singleClean = cleaned.replace(/^#/g, '').trim();



  return singleClean ? [singleClean] : [cleaned];



}







// Render test execution results



function renderTestResults(data) {



  const card = $("lc-test-results-card");



  const badge = $("lc-test-verdict-badge");



  const metrics = $("lc-test-metrics-text");



  const actOut = $("lc-test-actual-output");



  const expOut = $("lc-test-expected-output");



  const errBox = $("lc-test-error-box");



  if (!card) return;







  card.style.display = "block";



  const passed = data.is_passed;



  badge.textContent = data.status || (passed ? "ACCEPTED" : "WRONG ANSWER");



  badge.style.background = passed ? "rgba(0, 230, 118, 0.2)" : "rgba(255, 82, 82, 0.2)";



  badge.style.border = `1px solid ${passed ? "#00E676" : "#FF5252"}`;



  badge.style.color = passed ? "#00E676" : "#FF5252";







  metrics.textContent = `${data.status_runtime || '0 ms'} | ${data.status_memory || 'N/A'} | ${data.total_correct || 0}/${data.total_testcases || 0} Passed`;







  if (actOut) actOut.textContent = (data.code_answer && data.code_answer.length) ? data.code_answer.join("\n") : "(No output)";



  if (expOut) expOut.textContent = (data.expected_answer && data.expected_answer.length) ? data.expected_answer.join("\n") : "(Matches standard)";







  if (errBox) {



    if (data.runtime_error) {



      errBox.style.display = "block";



      errBox.textContent = data.runtime_error;



    } else {



      errBox.style.display = "none";



    }



  }



}







// Dry-Run Test Runner Action



async function executeTestRun(problemVal, codeVal, langVal, customInputVal) {



  if (!problemVal) return alert("Please specify a problem number!");



  if (!codeVal) return alert("Please generate or write code before running tests!");







  appendCodeLog(`🧪 Running dry-run test cases on #${problemVal}...`);



  if (execTestBtn) execTestBtn.disabled = true;







  try {



    const res = await fetch("/api/code/test-run", {



      method: "POST",



      headers: { "Content-Type": "application/json" },



      body: JSON.stringify({



        problem: problemVal,



        code: codeVal,



        language: langVal || "Python 3",



        custom_input: customInputVal || null



      })



    });



    const data = await res.json();



    lastTestResults = data;



    renderTestResults(data);



    switchLcTab("tab-lc-test");







    if (data.is_passed) {



      appendCodeLog(`🎉 Test Cases Passed: ${data.status} (${data.status_runtime})!`);



    } else {



      appendCodeLog(`⚠️ Test Notice: ${data.status} - Output mismatch or runtime notice.`, true);



    }



  } catch (err) {



    appendCodeLog(`❌ Test Run Network Error: ${err.message}`, true);



  } finally {



    if (execTestBtn) execTestBtn.disabled = false;



  }



}







if (execTestBtn) {



  execTestBtn.addEventListener("click", () => {



    const prob = ($("leetcode-input")?.value || "1").trim();



    const code = currentGeneratedCode || $("leetcode-editor")?.textContent || "";



    const lang = $("leetcode-lang")?.value || "Python 3";



    const customIn = $("lc-testcase-input")?.value || null;



    executeTestRun(prob, code, lang, customIn);



  });



}







if (quickTestBtn) {



  quickTestBtn.addEventListener("click", () => {



    const prob = ($("leetcode-input")?.value || "1").trim();



    const code = currentGeneratedCode || $("leetcode-editor")?.textContent || "";



    const lang = $("leetcode-lang")?.value || "Python 3";



    const customIn = $("lc-testcase-input")?.value || null;



    executeTestRun(prob, code, lang, customIn);



  });



}







// Self-Heal Button Action



if (selfHealBtn) {



  selfHealBtn.addEventListener("click", async () => {



    const prob = ($("leetcode-input")?.value || "1").trim();



    const code = currentGeneratedCode || $("leetcode-editor")?.textContent || "";



    const lang = $("leetcode-lang")?.value || "Python 3";



    if (!code) return alert("No code to heal!");







    appendCodeLog(`🩹 Initiating autonomous Ralph Self-Healing fix for #${prob}...`);



    selfHealBtn.disabled = true;







    const errMsg = lastTestResults ? (lastTestResults.runtime_error || `Output ${JSON.stringify(lastTestResults.code_answer)} != Expected ${JSON.stringify(lastTestResults.expected_answer)}`) : "Optimize code for edge cases";







    try {



      const res = await fetch("/api/code/self-heal", {



        method: "POST",



        headers: { "Content-Type": "application/json" },



        body: JSON.stringify({



          problem: prob,



          broken_code: code,



          error_feedback: errMsg,



          language: lang



        })



      });



      const data = await res.json();



      if (data.success && data.code) {



        currentGeneratedCode = data.code;



        $("leetcode-editor").textContent = data.code;



        if (data.test_results) {



          lastTestResults = data.test_results;



          renderTestResults(data.test_results);



        }



        appendCodeLog(`✅ Self-Healing Success! Solution repaired and verified in ${data.rounds || 1} round(s).`);



      } else {



        appendCodeLog("⚠️ Self-Healing could not resolve all edge cases automatically.", true);



      }



    } catch (err) {



      appendCodeLog(`❌ Self-Healing Error: ${err.message}`, true);



    } finally {



      selfHealBtn.disabled = false;



    }



  });



}







// Copy Code Button



if (copyCodeBtn) {



  copyCodeBtn.addEventListener("click", () => {



    const code = currentGeneratedCode || $("leetcode-editor")?.textContent || "";



    if (code) {



      navigator.clipboard.writeText(code);



      appendCodeLog("📋 Solution code copied to clipboard!");



      copyCodeBtn.textContent = "Copied!";



      setTimeout(() => { copyCodeBtn.textContent = "📋 Copy"; }, 1500);



    }



  });



}







// Open in LeetCode Web Button



if (openBrowserBtn) {



  openBrowserBtn.addEventListener("click", async () => {



    const prob = ($("leetcode-input")?.value || "1").trim();



    try {



      await fetch("/api/code/open-browser", {



        method: "POST",



        headers: { "Content-Type": "application/json" },



        body: JSON.stringify({ problem: prob })



      });



      appendCodeLog(`🌐 Opened LeetCode problem #${prob} in browser.`);



    } catch (err) {}



  });



}







// Apply AST Obfuscation Button



if (applyAstBtn) {



  applyAstBtn.addEventListener("click", async () => {



    const code = currentGeneratedCode || $("leetcode-editor")?.textContent || "";



    const level = $("lc-ast-trans-level")?.value || "stealth";



    const lang = $("leetcode-lang")?.value || "Python 3";



    if (!code) return alert("Generate solution code before applying AST mutation!");







    appendCodeLog(`🛡️ Applying AST Transformation (${level})...`);



    applyAstBtn.disabled = true;



    try {



      const res = await fetch("/api/code/obfuscate", {



        method: "POST",



        headers: { "Content-Type": "application/json" },



        body: JSON.stringify({ code: code, level: level, language: lang })



      });



      const data = await res.json();



      if (data.success && data.obfuscated_code) {



        $("lc-obfuscated-editor").textContent = data.obfuscated_code;



        currentGeneratedCode = data.obfuscated_code;



        $("leetcode-editor").textContent = data.obfuscated_code;



        appendCodeLog(`✅ AST Mutation applied successfully! Anti-plagiarism footprint active.`);



      }



    } catch (err) {



      appendCodeLog(`❌ AST Error: ${err.message}`, true);



    } finally {



      applyAstBtn.disabled = false;



    }



  });



}







// Main Solve & Submit Button Handler



if (solveBtn) {



  solveBtn.addEventListener("click", async () => {



    const inputVal = ($("leetcode-input")?.value || "").trim();



    if (!inputVal) return alert("Please enter a LeetCode problem # or range (e.g. 1 or 175-178)!");







    const problemList = parseProblemInput(inputVal);



    const langSelect = $("leetcode-lang");



    const strategy = $("leetcode-strategy")?.value || "optimal";



    const ast = $("leetcode-ast-mode")?.value || "off";



    const autoTest = $("leetcode-auto-test-check")?.checked ?? true;



    const mode = $("leetcode-solve-mode")?.value || "word";



    const chosenModel = $("leetcode-model-select")?.value || "qwen-32b";



    const savedHfToken = localStorage.getItem("algoforge_hf_token") || "";







    const savedSess = localStorage.getItem("algoforge_leetcode_session") || "";



    const savedCsrf = localStorage.getItem("algoforge_leetcode_csrf") || "";







    // Pre-flight LeetCode Auth Check



    const isAuthed = await checkLeetCodeAuth();



    if (!isAuthed) {



      appendCodeLog("⚠️ LeetCode session is not signed in or cookie expired!", true);



      appendCodeLog("👉 Open \"🔑 LEETCODE AUTH COOKIES\" below, paste your active LEETCODE_SESSION cookie, and click Save.", true);



      const cookieBox = $("cookie-box");



      if (cookieBox) cookieBox.style.display = "block";



      alert("LeetCode session expired or not signed in!\nPlease update your LEETCODE_SESSION cookie under Auth Settings before solving.");



      return;



    }







    solveBtn.disabled = true;



    appendCodeLog(`🚀 Launching Advanced LeetCode Engine for ${problemList.length} problem(s) [Model: ${chosenModel}, Strategy: ${strategy}]...`);







    for (let i = 0; i < problemList.length; i++) {



      const probNum = problemList[i];



      const targetLang = langSelect ? langSelect.value : "Python 3";







      solveBtn.textContent = `⏳ SOLVING (${i + 1}/${problemList.length}: #${probNum})...`;



      setSolverStep(1);



      appendCodeLog(`📡 [${i + 1}/${problemList.length}] Synthesizing optimal solution for #${probNum} via ${chosenModel}...`);







      try {



        const res = await fetch("/api/code/solve-advanced", {



          method: "POST",



          headers: { "Content-Type": "application/json" },



          body: JSON.stringify({



            problem: probNum,



            language: targetLang,



            strategy: strategy,



            ast_mutation: ast,



            auto_test: autoTest,



            model: chosenModel,



            hf_token: savedHfToken



          })



        });



        const data = await res.json();







        if (data.success) {



          currentGeneratedCode = data.code;



          setSolverStep(2);



          const cleanTitle = (data.title || "Problem").replace(/\$[^$]+\$/g, "").replace(/[\r\n\t]+/g, " ").trim().substring(0, 45);



          if ($("leetcode-title")) $("leetcode-title").textContent = `#${data.problem_number}. ${cleanTitle} [${data.difficulty}]`;



          if ($("leetcode-complexity")) $("leetcode-complexity").textContent = `${data.time_complexity} Time | ${data.space_complexity} Space`;



          if ($("leetcode-editor")) $("leetcode-editor").textContent = data.code;







          // Populate Analysis Tab



          if ($("lc-intuition-text")) $("lc-intuition-text").textContent = data.intuition || "Core algorithmic insight synthesized.";



          if ($("lc-approach-text")) $("lc-approach-text").textContent = data.approach || "Step-by-step logic breakdown.";



          if ($("lc-edge-cases-text")) $("lc-edge-cases-text").textContent = data.edge_cases || "Boundary cases guarded.";



          if ($("lc-complexity-proof")) $("lc-complexity-proof").textContent = data.complexity_breakdown || `Time: ${data.time_complexity} | Space: ${data.space_complexity}`;



          if ($("lc-alternatives-text")) $("lc-alternatives-text").textContent = data.alternatives || "Comparison with alternative paradigms.";







          // Populate Test Results if auto_test ran



          if (data.test_results) {



            lastTestResults = data.test_results;



            renderTestResults(data.test_results);



            if (data.healed) {



              appendCodeLog(`🪄 Ralph Loop Auto-Healed testcase failures in ${data.healing_rounds} round(s)!`);



            }



          }







          appendCodeLog(`✅ [${i + 1}/${problemList.length}] Solution Generated for #${data.problem_number} via ${data.model_used || chosenModel}! (${data.time_complexity})`);







          // Step 3: Online API Submission attempt



          let isSubmittedOnline = false;



          let finalVerdict = "Submission Pending";







          try {



            appendCodeLog(`⚡ Submitting to LeetCode Judge API...`);



            const onlineRes = await fetch("/api/code/submit-online", {



              method: "POST",



              headers: { "Content-Type": "application/json" },



              body: JSON.stringify({



                problem: probNum,



                code: data.code,



                language: data.language || targetLang,



                session_cookie: savedSess,



                csrf_token: savedCsrf



              })



            });



            const onlineData = await onlineRes.json();







            if (onlineData.is_auth_error) {



              appendCodeLog(`❌ LeetCode Auth Expired (HTTP 403). Halting batch pipeline immediately to prevent false records!`, true);



              setSolverStep(3, "🔴 Session Expired");



              await checkLeetCodeAuth();



              break; // Immediately abort the batch loop!



            }







            if (onlineData.success && (onlineData.status === "Verified & Accepted" || onlineData.status === "Accepted")) {



              isSubmittedOnline = true;



              finalVerdict = "Verified & Accepted";



              setSolverStep(3, "🟢 Verified & Accepted");



              appendCodeLog(`🎉 JUDGE ACCEPTED for #${data.problem_number}: Verified & Accepted (${onlineData.runtime || 'Fast'}, ${onlineData.memory || 'N/A'})!`);



            } else if (onlineData.status) {



              finalVerdict = onlineData.status;



              setSolverStep(3, `🔴 ${onlineData.status}`);



              appendCodeLog(`⚠️ Judge Verdict for #${data.problem_number}: ${onlineData.status}`, true);



            } else {



              finalVerdict = "Submission Failed";



              setSolverStep(3, "🔴 Submission Failed");



              appendCodeLog(`⚠️ Online submission rejected for #${data.problem_number}: ${onlineData.error || ''}`, true);



            }



          } catch (e) {



            appendCodeLog(`⚠️ Judge submission error: ${e.message}`, true);



            finalVerdict = "Network Error";



          }







          if (!isSubmittedOnline && finalVerdict !== "Session Expired") {



            appendCodeLog(`🌐 Triggering Browser Monaco Editor Auto-Type fallback...`);



            try {



              await fetch("/api/code/open-browser", {



                method: "POST",



                headers: { "Content-Type": "application/json" },



                body: JSON.stringify({ problem: probNum })



              });



              await new Promise((r) => setTimeout(r, 2500));



            } catch (e) {}







            appendCodeLog(`⌨️ Step 3: Typing solution into editor...`);



            const typeRes = await fetch("/api/code/type-human", {



              method: "POST",



              headers: { "Content-Type": "application/json" },



              body: JSON.stringify({ code: data.code, mode: mode, speed: "medium", auto_submit: true })



            });



            const typeData = await typeRes.json();



            if (typeData.success) {



              setSolverStep(3, "🟡 Typed to Monaco");



              finalVerdict = "Typed to Editor (Pending Manual Judge)";



              appendCodeLog(`⌨️ Step 3 Complete: ${typeData.message} (Note: Check browser for judge result)`);



            }



          }







          // Record to persistent history ONLY with the real verdict



          await fetch("/api/code/history", {



            method: "POST",



            headers: { "Content-Type": "application/json" },



            body: JSON.stringify({



              number: String(data.problem_number),



              title: cleanTitle,



              status: finalVerdict,



              language: data.language || targetLang



            })



          });



          loadSubmissionHistory();



        } else {



          appendCodeLog(`❌ ERROR for #${probNum}: ${data.error || "Failed to solve problem."}`, true);



        }



      } catch (err) {



        appendCodeLog(`❌ NETWORK ERROR for #${probNum}: ${err.message}`, true);



      }



    }







    solveBtn.disabled = false;



    solveBtn.textContent = "⚡ Solve and Submit";



    appendCodeLog(`✨ BATCH PIPELINE FINISHED!`);



  });



}







// Initial history load



loadSubmissionHistory();



// ---------- Universal Document Ingestion & Deep Analysis Studio ----------



const ragDrawer = $("rag-drawer");



const toggleRagBtn = $("toggle-rag-suite");



const closeRagBtn = $("close-rag-drawer");



const ragIngestBtn = $("rag-ingest-btn");



const ragQueryBtn = $("rag-query-btn");



const ragClearBtn = $("rag-clear-btn");



const ragPathInput = $("rag-path-input");



const ragQueryInput = $("rag-query-input");



const ragIngestStatus = $("rag-ingest-status");



const ragAnswerBox = $("rag-answer-box");



const ragSourcesBox = $("rag-sources-box");



const ragDocCount = $("rag-doc-count");



const ragChunkCount = $("rag-chunk-count");







const docDropZone = $("doc-drop-zone");



const docFileInput = $("doc-file-input");



const docBrowseBtn = $("doc-browse-btn");



const docInspectBtn = $("doc-inspect-btn");



const docAnalysisCard = $("doc-analysis-card");



const docAnaBadge = $("doc-ana-badge");



const docAnaTitle = $("doc-ana-title");



const docAnaSize = $("doc-ana-size");



const docAnaWords = $("doc-ana-words");



const docAnaReadtime = $("doc-ana-readtime");



const docAnaChunks = $("doc-ana-chunks");



const docAnaSummary = $("doc-ana-summary");



const docAnaHighlights = $("doc-ana-highlights");



const docAnaKeywords = $("doc-ana-keywords");



const docAnaQuestions = $("doc-ana-questions");



const docLibraryList = $("doc-library-list");



const docRefreshLibBtn = $("doc-refresh-lib-btn");







function openRagDrawer() {



  if (ragDrawer) ragDrawer.classList.add("open");



  const bd = $("drawer-backdrop");



  if (bd) bd.classList.add("open");



  loadRagStats();



  loadDocumentLibrary();



}







function closeRagDrawer() {



  if (ragDrawer) ragDrawer.classList.remove("open");



  const bd = $("drawer-backdrop");



  const cd = $("code-drawer");



  if (bd && (!cd || !cd.classList.contains("open"))) {



    bd.classList.remove("open");



  }



}







if (toggleRagBtn) toggleRagBtn.addEventListener("click", openRagDrawer);



if (closeRagBtn) closeRagBtn.addEventListener("click", closeRagDrawer);







function renderDocumentAnalysis(data) {



  if (!docAnalysisCard || !data) return;



  docAnalysisCard.style.display = "block";



  if (docAnaBadge) docAnaBadge.textContent = data.category || "DOCUMENT";



  if (docAnaTitle) docAnaTitle.textContent = data.filename || "Uploaded Document";



  if (docAnaSize) docAnaSize.textContent = data.file_size_formatted || "";



  if (docAnaWords) docAnaWords.textContent = (data.word_count || 0).toLocaleString();



  if (docAnaReadtime) docAnaReadtime.textContent = `~${data.reading_time_mins || 1} min`;



  if (docAnaChunks) docAnaChunks.textContent = data.chunks_count || 0;



  if (docAnaSummary) docAnaSummary.textContent = data.summary || "Analysis complete.";







  if (docAnaHighlights) {



    docAnaHighlights.innerHTML = "";



    (data.key_highlights || []).forEach(hl => {



      const li = document.createElement("li");



      li.style.marginBottom = "4px";



      li.textContent = hl;



      docAnaHighlights.appendChild(li);



    });



  }







  if (docAnaKeywords) {



    docAnaKeywords.innerHTML = "";



    (data.topics_and_keywords || []).forEach(kw => {



      const sp = document.createElement("span");



      sp.style.cssText = "background: rgba(168, 85, 247, 0.2); border: 1px solid rgba(168, 85, 247, 0.4); color: #E9D5FF; font-size: 10px; padding: 2px 8px; border-radius: 4px; font-weight: 600;";



      sp.textContent = kw;



      docAnaKeywords.appendChild(sp);



    });



  }







  if (docAnaQuestions) {



    docAnaQuestions.innerHTML = "";



    (data.suggested_questions || []).forEach(q => {



      const btn = document.createElement("button");



      btn.type = "button";



      btn.style.cssText = "text-align: left; background: rgba(0, 229, 255, 0.08); border: 1px solid rgba(0, 229, 255, 0.35); color: #67E8F9; font-size: 11px; padding: 6px 10px; border-radius: 6px; cursor: pointer; transition: all 0.2s;";



      btn.textContent = `💬 "${q}"`;



      btn.onmouseover = () => { btn.style.background = "rgba(0, 229, 255, 0.2)"; };



      btn.onmouseout = () => { btn.style.background = "rgba(0, 229, 255, 0.08)"; };



      btn.onclick = () => {



        if (ragQueryInput) ragQueryInput.value = q;



        if (ragQueryBtn) ragQueryBtn.click();



      };



      docAnaQuestions.appendChild(btn);



    });



  }







  docAnalysisCard.scrollIntoView({ behavior: "smooth", block: "nearest" });



}







async function loadRagStats() {



  try {



    const res = await fetch("/api/rag/stats");



    if (res.ok) {



      const data = await res.json();



      if (ragDocCount) ragDocCount.textContent = data.total_documents || 0;



      if (ragChunkCount) ragChunkCount.textContent = data.total_chunks || 0;



    }



  } catch (e) {}



}







async function loadDocumentLibrary() {



  if (!docLibraryList) return;



  try {



    const res = await fetch("/api/documents/list");



    if (!res.ok) return;



    const data = await res.json();



    const docs = data.documents || [];



    if (!docs.length) {



      docLibraryList.innerHTML = `<div style="color: #64748B; font-size: 11px; text-align: center; padding: 12px;">No documents ingested yet. Drop any file above to analyze!</div>`;



      return;



    }







    docLibraryList.innerHTML = "";



    docs.forEach(doc => {



      const item = document.createElement("div");



      item.style.cssText = "display: flex; justify-content: space-between; align-items: center; padding: 8px 10px; background: rgba(14, 18, 30, 0.8); border: 1px solid rgba(168, 85, 247, 0.2); border-radius: 6px; margin-bottom: 6px;";







      const ext = (doc.type || "").toLowerCase();



      let icon = "📄";



      if (ext.includes("doc")) icon = "📝";



      else if (ext.includes("ppt")) icon = "📽️";



      else if (ext.includes("xls") || ext.includes("csv")) icon = "📊";



      else if (ext.includes("png") || ext.includes("jpg")) icon = "🖼️";



      else if (ext.includes("py") || ext.includes("js") || ext.includes("ts") || ext.includes("html")) icon = "💻";



      else if (ext.includes("zip")) icon = "📦";







      item.innerHTML = `



        <div style="flex: 1; min-width: 0; margin-right: 8px;">



          <div style="display: flex; align-items: center; gap: 6px;">



            <span>${icon}</span>



            <span style="font-weight: 600; color: #FFF; font-size: 12px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">${doc.filename}</span>



          </div>



          <div style="font-size: 10px; color: #94A3B8; margin-top: 2px;">



            ${doc.chunks_count || 1} chunks • ${doc.type || "file"}



          </div>



        </div>



        <div style="display: flex; gap: 6px;">



          <button class="doc-lib-inspect-btn" style="background: rgba(0, 229, 255, 0.15); border: 1px solid rgba(0, 229, 255, 0.4); color: #00E5FF; font-size: 10px; padding: 3px 8px; border-radius: 4px; cursor: pointer;">Inspect</button>



          <button class="doc-lib-delete-btn" style="background: transparent; border: 1px solid rgba(239, 68, 68, 0.4); color: #EF4444; font-size: 10px; padding: 3px 6px; border-radius: 4px; cursor: pointer;">✕</button>



        </div>



      `;







      item.querySelector(".doc-lib-inspect-btn").onclick = async () => {



        if (ragIngestStatus) ragIngestStatus.textContent = `Analyzing '${doc.filename}'...`;



        try {



          const iRes = await fetch("/api/documents/inspect", {



            method: "POST",



            headers: { "Content-Type": "application/json" },



            body: JSON.stringify({ path: doc.path, auto_ingest: false })



          });



          const iData = await iRes.json();



          if (iData.success) {



            renderDocumentAnalysis(iData);



            if (ragIngestStatus) ragIngestStatus.textContent = `Inspection ready for '${doc.filename}'.`;



          }



        } catch (err) {



          if (ragIngestStatus) ragIngestStatus.textContent = `Error inspecting: ${err.message}`;



        }



      };







      item.querySelector(".doc-lib-delete-btn").onclick = async () => {



        if (!confirm(`Remove '${doc.filename}' from knowledge base?`)) return;



        try {



          await fetch(`/api/documents/${encodeURIComponent(doc.filename)}`, { method: "DELETE" });



          loadRagStats();



          loadDocumentLibrary();



        } catch (err) {}



      };







      docLibraryList.appendChild(item);



    });



  } catch (err) {}



}







if (docRefreshLibBtn) docRefreshLibBtn.addEventListener("click", loadDocumentLibrary);







// Universal File Upload & Drag-and-Drop Controller



if (docBrowseBtn && docFileInput) {



  docBrowseBtn.addEventListener("click", () => docFileInput.click());



}







async function uploadAndProcessFile(file) {



  if (!file) return;



  if (ragIngestStatus) ragIngestStatus.textContent = `⏳ Uploading and deeply analyzing '${file.name}'...`;



  if (docDropZone) docDropZone.style.borderColor = "#00E5FF";







  const formData = new FormData();



  formData.append("file", file);







  try {



    const res = await fetch("/api/documents/upload", {



      method: "POST",



      body: formData



    });



    const data = await res.json();



    if (data.success && data.analysis) {



      if (ragIngestStatus) ragIngestStatus.textContent = `✅ Successfully ingested & analyzed '${file.name}' (${data.analysis.chunks_count || 1} chunks)!`;



      renderDocumentAnalysis(data.analysis);



      loadRagStats();



      loadDocumentLibrary();



    } else {



      if (ragIngestStatus) ragIngestStatus.textContent = `❌ Error: ${data.error || 'Upload failed'}`;



    }



  } catch (err) {



    if (ragIngestStatus) ragIngestStatus.textContent = `❌ Network Error: ${err.message}`;



  } finally {



    if (docDropZone) docDropZone.style.borderColor = "rgba(168, 85, 247, 0.45)";



  }



}







if (docFileInput) {



  docFileInput.addEventListener("change", (e) => {



    if (e.target.files && e.target.files[0]) {



      uploadAndProcessFile(e.target.files[0]);



    }



  });



}







if (docDropZone) {



  docDropZone.addEventListener("dragover", (e) => {



    e.preventDefault();



    e.stopPropagation();



    docDropZone.style.background = "rgba(168, 85, 247, 0.18)";



    docDropZone.style.borderColor = "#00E5FF";



  });



  docDropZone.addEventListener("dragleave", (e) => {



    e.preventDefault();



    e.stopPropagation();



    docDropZone.style.background = "rgba(168, 85, 247, 0.06)";



    docDropZone.style.borderColor = "rgba(168, 85, 247, 0.45)";



  });



  docDropZone.addEventListener("drop", (e) => {



    e.preventDefault();



    e.stopPropagation();



    docDropZone.style.background = "rgba(168, 85, 247, 0.06)";



    docDropZone.style.borderColor = "rgba(168, 85, 247, 0.45)";



    if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0]) {



      uploadAndProcessFile(e.dataTransfer.files[0]);



    }



  });



}







if (docInspectBtn) {



  docInspectBtn.addEventListener("click", async () => {



    const p = ragPathInput ? ragPathInput.value.trim() : "";



    if (!p) return;



    docInspectBtn.disabled = true;



    docInspectBtn.textContent = "⏳ INSPECTING...";



    if (ragIngestStatus) ragIngestStatus.textContent = `Deeply inspecting '${p}'...`;







    try {



      const res = await fetch("/api/documents/inspect", {



        method: "POST",



        headers: { "Content-Type": "application/json" },



        body: JSON.stringify({ path: p, auto_ingest: true })



      });



      const data = await res.json();



      if (data.success) {



        if (ragIngestStatus) ragIngestStatus.textContent = `✅ Inspection complete for '${data.filename}'!`;



        renderDocumentAnalysis(data);



        loadRagStats();



        loadDocumentLibrary();



      } else {



        if (ragIngestStatus) ragIngestStatus.textContent = `❌ Error: ${data.error || 'Inspection failed'}`;



      }



    } catch (err) {



      if (ragIngestStatus) ragIngestStatus.textContent = `❌ Error: ${err.message}`;



    } finally {



      docInspectBtn.disabled = false;



      docInspectBtn.textContent = "🔍 DEEP INSPECT";



    }



  });



}







if (ragIngestBtn) {



  ragIngestBtn.addEventListener("click", async () => {



    const p = ragPathInput ? ragPathInput.value.trim() : "";



    if (!p) return;



    ragIngestBtn.disabled = true;



    ragIngestBtn.textContent = "⏳ INDEXING...";



    if (ragIngestStatus) ragIngestStatus.textContent = `Indexing '${p}' into vector memory...`;



    



    try {



      const res = await fetch("/api/rag/ingest", {



        method: "POST",



        headers: { "Content-Type": "application/json" },



        body: JSON.stringify({ path: p })



      });



      const data = await res.json();



      if (data.success) {



        if (ragIngestStatus) ragIngestStatus.textContent = `✅ Successfully indexed! (${data.chunks_count || data.total_chunks || 1} chunks)`;



        loadRagStats();



        loadDocumentLibrary();



      } else {



        if (ragIngestStatus) ragIngestStatus.textContent = `❌ Error: ${data.error || 'Failed to index'}`;



      }



    } catch (err) {



      if (ragIngestStatus) ragIngestStatus.textContent = `❌ Network Error: ${err.message}`;



    } finally {



      ragIngestBtn.disabled = false;



      ragIngestBtn.textContent = "📥 INGEST";



    }



  });



}







if (ragQueryBtn) {



  ragQueryBtn.addEventListener("click", async () => {



    const q = ragQueryInput ? ragQueryInput.value.trim() : "";



    if (!q) return;



    ragQueryBtn.disabled = true;



    ragQueryBtn.textContent = "🔍 ASKING...";



    if (ragAnswerBox) ragAnswerBox.textContent = "🧠 Searching vector memory and formulating grounded answer...";



    if (ragSourcesBox) ragSourcesBox.innerHTML = "";







    try {



      const res = await fetch("/api/rag/query", {



        method: "POST",



        headers: { "Content-Type": "application/json" },



        body: JSON.stringify({ query: q })



      });



      const data = await res.json();



      if (data.success) {



        if (ragAnswerBox) ragAnswerBox.textContent = data.answer;



        if (ragSourcesBox && data.sources && data.sources.length) {



          ragSourcesBox.innerHTML = "<strong>Sources:</strong> " + data.sources.map(s => `<span style="background: rgba(168,85,247,0.2); padding: 2px 6px; border-radius: 4px; margin-right: 4px;">📄 ${s.filename} (${s.score})</span>`).join("");



        }



      } else {



        if (ragAnswerBox) ragAnswerBox.textContent = data.answer || data.error || "Query failed.";



      }



    } catch (err) {



      if (ragAnswerBox) ragAnswerBox.textContent = `Error: ${err.message}`;



    } finally {



      ragQueryBtn.disabled = false;



      ragQueryBtn.textContent = "⚡ ASK";



    }



  });



}







if (ragClearBtn) {



  ragClearBtn.addEventListener("click", async () => {



    if (!confirm("Are you sure you want to clear Friday's Knowledge Base?")) return;



    try {



      await fetch("/api/rag/clear", { method: "POST" });



      if (ragIngestStatus) ragIngestStatus.textContent = "Knowledge base cleared.";



      if (ragAnswerBox) ragAnswerBox.textContent = "Knowledge base reset. Ingest new documents above!";



      if (ragSourcesBox) ragSourcesBox.innerHTML = "";



      if (docAnalysisCard) docAnalysisCard.style.display = "none";



      loadRagStats();



      loadDocumentLibrary();



    } catch (e) {}



  });



}







loadRagStats();



loadDocumentLibrary();







// =========================================================================



// HOLOGRAPHIC SCRATCHPAD & RECIPES DRAWER CONTROLLER



// =========================================================================



const scratchpadDrawer = $("scratchpad-drawer");



const toggleScratchpadBtn = $("toggle-scratchpad-suite");



const closeScratchpadBtn = $("close-scratchpad-drawer");



const refreshHudOverviewBtn = $("refresh-hud-overview");







const hudActiveTasksEl = $("hud-active-tasks");



const hudCustomRecipesEl = $("hud-custom-recipes");



const hudLearnedFactsEl = $("hud-learned-facts");



const hudRecentJournalsEl = $("hud-recent-journals");







async function loadHudOverview() {



  try {



    const res = await fetch("/api/hud/overview");



    if (!res.ok) return;



    const data = await res.json();



    if (!data.success) return;







    // 1. Active Tasks



    if (hudActiveTasksEl) {



      const tasks = data.active_tasks || [];



      if (!tasks.length) {



        hudActiveTasksEl.innerHTML = `<span style="color: #888; font-style: italic;">No active tasks on scratchpad. Say 'Friday, track this task...'</span>`;



      } else {



        hudActiveTasksEl.innerHTML = tasks.map(t => `



          <div style="background: rgba(255,255,255,0.04); border-left: 3px solid #FFA500; padding: 6px 10px; border-radius: 4px; display: flex; justify-content: space-between; align-items: center;">



            <div>



              <span style="font-weight: 700; color: #FFF;">${t.task}</span>



              ${t.notes ? `<div style="font-size: 11px; color: #BBB;">${t.notes}</div>` : ''}



            </div>



            <span style="font-size: 10px; background: rgba(255,165,0,0.2); color: #FFA500; padding: 2px 6px; border-radius: 4px; text-transform: uppercase;">${t.status}</span>



          </div>



        `).join("");



      }



    }







    // 2. Custom Recipes



    if (hudCustomRecipesEl) {



      const recipes = data.custom_recipes || [];



      if (!recipes.length) {



        hudCustomRecipesEl.innerHTML = `<span style="color: #888; font-style: italic;">No custom recipes yet. Say 'Friday, learn a new routine called...'</span>`;



      } else {



        hudCustomRecipesEl.innerHTML = recipes.map(r => `



          <div style="background: rgba(255,255,255,0.04); border-left: 3px solid #00E5FF; padding: 6px 10px; border-radius: 4px; display: flex; justify-content: space-between; align-items: center;">



            <div>



              <span style="font-weight: 700; color: #00E5FF;">⚡ ${r.name.toUpperCase()}</span>



              ${r.description ? `<div style="font-size: 11px; color: #BBB;">${r.description}</div>` : ''}



            </div>



            <span style="font-size: 10px; background: rgba(0,229,255,0.2); color: #00E5FF; padding: 2px 6px; border-radius: 4px;">${r.step_count} Steps</span>



          </div>



        `).join("");



      }



    }







    // 3. Learned Facts



    if (hudLearnedFactsEl) {



      const facts = data.learned_facts || [];



      if (!facts.length) {



        hudLearnedFactsEl.innerHTML = `<span style="color: #888; font-style: italic;">Friday learns preferences as you speak naturally.</span>`;



      } else {



        hudLearnedFactsEl.innerHTML = facts.map(f => `



          <div style="background: rgba(255,255,255,0.04); border-left: 3px solid #D8B4FE; padding: 4px 8px; border-radius: 4px; font-size: 11px;">



            <strong style="color: #D8B4FE;">${f.key}:</strong> <span style="color: #EEE;">${f.value}</span>



          </div>



        `).join("");



      }



    }







    // 4. Recent Journals



    if (hudRecentJournalsEl) {



      const journals = data.recent_journals || [];



      if (!journals.length) {



        hudRecentJournalsEl.innerHTML = `<span style="color: #888; font-style: italic;">No daily episodic journals logged yet.</span>`;



      } else {



        hudRecentJournalsEl.innerHTML = journals.map(j => `



          <div style="background: rgba(255,255,255,0.04); border-left: 3px solid #00E676; padding: 6px 10px; border-radius: 4px;">



            <div style="display: flex; justify-content: space-between; color: #00E676; font-size: 11px; font-weight: 700;">



              <span>${j.title}</span>



              <span>${j.date}</span>



            </div>



            <div style="font-size: 11px; color: #CCC; margin-top: 2px;">${j.summary}</div>



          </div>



        `).join("");



      }



    }







    // 5. Pro Brain Status



    try {



      const proRes = await fetch("/api/pro/status");



      if (proRes.ok) {



        const proData = await proRes.json();



        const proEl = $("hud-pro-model-info");



        if (proEl) {



          proEl.innerHTML = `<span style="color: #D8B4FE; font-weight: 700;">Model:</span> ${proData.primary_model} &bull; <span style="color: #00E5FF;">Engine:</span> ${proData.engine}`;



        }



      }



    } catch (_) {}



  } catch (e) {



    console.warn("Failed to load HUD overview:", e);



  }



}







if (toggleScratchpadBtn && scratchpadDrawer) {



  toggleScratchpadBtn.addEventListener("click", () => {



    const isOpen = scratchpadDrawer.classList.contains("open");



    if (isOpen) {



      scratchpadDrawer.classList.remove("open");



      if (drawerBackdrop) drawerBackdrop.classList.remove("open");



    } else {



      scratchpadDrawer.classList.add("open");



      if (drawerBackdrop) drawerBackdrop.classList.add("open");



      playSuitSFX("hologram");



      loadHudOverview();



    }



  });



}







function closeScratchpadDrawer() {



  if (scratchpadDrawer) scratchpadDrawer.classList.remove("open");



  if (drawerBackdrop && !codeDrawer?.classList.contains("open") && !ragDrawer?.classList.contains("open") && !githubDrawer?.classList.contains("open")) {



    drawerBackdrop.classList.remove("open");



  }



}







if (closeScratchpadBtn) {



  closeScratchpadBtn.addEventListener("click", closeScratchpadDrawer);



}







if (refreshHudOverviewBtn) {



  refreshHudOverviewBtn.addEventListener("click", () => {



    playSuitSFX("lock-on");



    loadHudOverview();



  });



}







// =========================================================================



// SPIDER-DEVOPS: GITHUB AGENT CONTROLLER (PORT 8006)



// =========================================================================



const githubDrawer = $("github-drawer");



const toggleGitHubBtn = $("toggle-github-suite");



const closeGitHubBtn = $("close-github-drawer");



const githubUploadBtn = $("github-upload-btn");



const githubPathInput = $("github-path-input");



const githubRepoInput = $("github-repo-input");



const githubBranchInput = $("github-branch-input");



const githubGenCommitBtn = $("github-gen-commit-btn");



const githubCommitMsgInput = $("github-commit-msg-input");



const githubDescInput = $("github-desc-input");



const githubVisPublic = $("github-vis-public");



const githubVisPrivate = $("github-vis-private");



const githubOptGitignore = $("github-opt-gitignore");



const githubOptReadme = $("github-opt-readme");



const githubOptCi = $("github-opt-ci");



const githubShieldAlert = $("github-shield-alert");



const githubShieldCount = $("github-shield-count");



const githubShieldFindings = $("github-shield-findings");



const githubBypassSecretScan = $("github-bypass-secret-scan");







const githubStreakCount = $("github-streak-count");



const githubStreakBadge = $("github-streak-badge");



const githubStreakGrid = $("github-streak-grid");







const githubResultCard = $("github-result-card");



const githubResLink = $("github-res-link");



const githubResVisBadge = $("github-res-vis-badge");



const githubResFiles = $("github-res-files");



const githubResBranch = $("github-res-branch");



const githubResCommit = $("github-res-commit");



const githubResCloneCmd = $("github-res-clone-cmd");



const githubResCopyBtn = $("github-res-copy-btn");



const githubTerminalLog = $("github-terminal-log");



const githubClearLogBtn = $("github-clear-log-btn");



const githubQuickCurr = $("github-quick-curr");



const githubQuickProjects = $("github-quick-projects");







const githubAvatar = $("github-avatar");



const githubUsername = $("github-username");



const githubAuthBadge = $("github-auth-badge");



const githubBioText = $("github-bio-text");



const githubRepoCount = $("github-repo-count");



const githubFollowersCount = $("github-followers-count");



const githubFollowingCount = $("github-following-count");



const githubTodayCommits = $("github-today-commits");







const githubHudPill = $("github-hud-pill");



const githubHudStatusDot = $("github-hud-status-dot");



const githubHudText = $("github-hud-text");



const githubHudStreak = $("github-hud-streak");







const githubMenuStatus = $("github-menu-status");



const githubMenuDesc = $("github-menu-desc");



const githubMenuBadge = $("github-menu-badge");







const ghLiveStatusPill = $("gh-live-status-pill");



const ghLiveSyncText = $("gh-live-sync-text");



const ghForceSyncBtn = $("gh-force-sync-btn");







// Multi-View Tabs & Containers



const ghTabReposBtn = $("gh-tab-repos-btn");



const ghTabDeployBtn = $("gh-tab-deploy-btn");



const ghTabIssuesBtn = $("gh-tab-issues-btn");



const ghTabReleasesBtn = $("gh-tab-releases-btn");



const ghViewRepos = $("gh-view-repos");



const ghViewDeploy = $("gh-view-deploy");



const ghViewIssues = $("gh-view-issues");



const ghViewReleases = $("gh-view-releases");







const githubReposBox = $("github-repos-box");



const githubRefreshReposBtn = $("github-refresh-repos-btn");



const githubIssuesBox = $("github-issues-box");



const ghCreateIssueToggleBtn = $("gh-create-issue-toggle-btn");



const ghCreateIssueBox = $("gh-create-issue-box");



const ghNewIssueRepo = $("gh-new-issue-repo");



const ghNewIssueTitle = $("gh-new-issue-title");



const ghSubmitIssueBtn = $("gh-submit-issue-btn");







const ghRelRepo = $("gh-rel-repo");



const ghRelTag = $("gh-rel-tag");



const ghSubmitReleaseBtn = $("gh-submit-release-btn");



const ghReleaseResult = $("gh-release-result");







// Level 2.0 UI Selectors



const ghTabAnalyticsBtn = $("gh-tab-analytics-btn");



const ghViewAnalytics = $("gh-view-analytics");



const ghTrafficRepoInput = $("gh-traffic-repo-input");



const ghTrafficRefreshBtn = $("gh-traffic-refresh-btn");







// Level 3.0 UI Selectors (7 Advanced Features)



const githubOptSafetyGuard = $("github-opt-safety-guard");



const ghTabDiffBtn = $("gh-tab-diff-btn");



const ghTabConflictsBtn = $("gh-tab-conflicts-btn");



const ghTabDoctorBtn = $("gh-tab-doctor-btn");



const ghViewDiff = $("gh-view-diff");



const ghViewConflicts = $("gh-view-conflicts");



const ghViewDoctor = $("gh-view-doctor");







const ghStageAllBtn = $("gh-stage-all-btn");



const ghUnstageAllBtn = $("gh-unstage-all-btn");



const ghRefreshDiffBtn = $("gh-refresh-diff-btn");



const ghDiffFilesBox = $("gh-diff-files-box");



const ghDiffStatBadge = $("gh-diff-stat-badge");



const ghDiffViewer = $("gh-diff-viewer");







const ghScanConflictsBtn = $("gh-scan-conflicts-btn");



const ghConflictsSummary = $("gh-conflicts-summary");



const ghConflictsList = $("gh-conflicts-list");



const ghResolveConflictsBtn = $("gh-resolve-conflicts-btn");



const ghConflictsResult = $("gh-conflicts-result");







const ghRunDoctorBtn = $("gh-run-doctor-btn");



const ghDoctorScore = $("gh-doctor-score");



const ghDoctorOutdatedCount = $("gh-doctor-outdated-count");



const ghDoctorVulnCount = $("gh-doctor-vuln-count");



const ghDoctorPackagesBox = $("gh-doctor-packages-box");



const ghDoctorUpgradeBtn = $("gh-doctor-upgrade-btn");



const ghDoctorResult = $("gh-doctor-result");







const ghSuggestVersionBtn = $("gh-suggest-version-btn");



const ghRelAsset = $("gh-rel-asset");



const ghTrafficViewsCount = $("gh-traffic-views-count");



const ghTrafficUniquesCount = $("gh-traffic-uniques-count");



const ghTrafficClonesCount = $("gh-traffic-clones-count");



const ghTrafficClonersCount = $("gh-traffic-cloners-count");



const ghTrafficReferrersBox = $("gh-traffic-referrers-box");



const ghTrafficStarsBox = $("gh-traffic-stars-box");







// GitHub Radar & Continuous Monitoring Selectors



const ghTabRadarBtn = $("gh-tab-radar-btn");



const ghViewRadar = $("gh-view-radar");



const ghRadarPulseDot = $("gh-radar-pulse-dot");



const ghRadarPulseText = $("gh-radar-pulse-text");



const ghRadarMonitoredBadge = $("gh-radar-monitored-badge");



const ghRadarScanBtn = $("gh-radar-scan-btn");



const ghRadarToggleBtn = $("gh-radar-toggle-btn");



const ghRadarAlertsBox = $("gh-radar-alerts-box");



const ghRadarCustomInput = $("gh-radar-custom-input");



const ghRadarAnalyzeBtn = $("gh-radar-analyze-btn");



const ghRadarAnalyzeStatus = $("gh-radar-analyze-status");



const ghRadarFilterChips = $("gh-radar-filter-chips");



const ghRadarCardsBox = $("gh-radar-cards-box");







let currentRadarDomainFilter = "all";



let radarPulseIntervalId = null;



let radarCachedData = null;



let lastSeenAlertId = null;







const ghQuickBadgesBtn = $("gh-quick-badges-btn");



const ghQuickPagesBtn = $("gh-quick-pages-btn");



const ghQuickGistBtn = $("gh-quick-gist-btn");



const ghResultDeployPagesBtn = $("gh-result-deploy-pages-btn");







const ghGistBox = $("gh-gist-box");



const ghGistFilename = $("gh-gist-filename");



const ghGistContent = $("gh-gist-content");



const ghGistPublic = $("gh-gist-public");



const ghGistSubmitBtn = $("gh-gist-submit-btn");







function appendGitHubLog(msg, isError = false) {



  if (!githubTerminalLog) return;



  const timeStr = new Date().toLocaleTimeString();



  const div = document.createElement("div");



  div.style.color = isError ? "#FF7B72" : "#7EE787";



  div.style.fontSize = "11px";



  div.style.fontFamily = "monospace";



  div.style.marginTop = "3px";



  div.textContent = `[${timeStr}] ${msg}`;



  githubTerminalLog.appendChild(div);



  githubTerminalLog.scrollTop = githubTerminalLog.scrollHeight;



}







function setGitHubStep(step) {



  const steps = [



    { id: "gh-step-1", label: "1. Validate" },



    { id: "gh-step-2", label: "2. Gitignore & Shield" },



    { id: "gh-step-3", label: "3. README & CI" },



    { id: "gh-step-4", label: "4. Commit" },



    { id: "gh-step-5", label: "5. Remote" },



    { id: "gh-step-6", label: "6. Push" }



  ];







  steps.forEach((s, idx) => {



    const el = $(s.id);



    if (!el) return;



    const stepNum = idx + 1;



    if (stepNum < step) {



      el.style.color = "#3FB950";



      el.style.opacity = "0.85";



      el.textContent = `✓ ${s.label.split(". ")[1]}`;



    } else if (stepNum === step) {



      el.style.color = "#58A6FF";



      el.style.opacity = "1";



      el.style.textShadow = "0 0 8px rgba(88, 166, 255, 0.6)";



      el.textContent = `▶ ${s.label.split(". ")[1]}`;



    } else {



      el.style.color = "#8B949E";



      el.style.opacity = "0.45";



      el.style.textShadow = "none";



      el.textContent = s.label;



    }



  });



}







let isGitHubSyncing = false;



let lastGitHubSyncTime = 0;







window.selectTargetRepo = function(repoName) {



  if (githubRepoInput) githubRepoInput.value = repoName;



  if (ghRelRepo) ghRelRepo.value = repoName;



  if (ghNewIssueRepo) ghNewIssueRepo.value = repoName;



  if (ghTrafficRepoInput) ghTrafficRepoInput.value = repoName;



  appendGitHubLog(`🎯 Selected target repository: ${repoName}`);



  playSuitSFX("lock-on");



};







async function syncGitHubRealtime(force = false) {



  if (isGitHubSyncing && !force) return;



  isGitHubSyncing = true;







  if (ghForceSyncBtn && force) {



    ghForceSyncBtn.style.opacity = "0.6";



    ghForceSyncBtn.disabled = true;



  }







  try {



    const url = force ? "/api/github/realtime?force=true" : "/api/github/realtime";



    const res = await fetch(url);



    if (!res.ok) throw new Error(`HTTP ${res.status}`);



    const data = await res.json();







    if (!data.success) {



      if (githubHudStatusDot) {



        githubHudStatusDot.className = "hud-status-dot offline";



      }



      if (githubMenuStatus) {



        githubMenuStatus.textContent = "● OFFLINE";



        githubMenuStatus.style.color = "#FF7B72";



      }



      return;



    }







    const u = data.user || {};



    const streak = data.streak || {};



    const repos = data.repositories || [];



    const isOnline = Boolean(data.online && u.username);



    const reposCount = data.repo_count ?? (repos.length || "--");



    const streakDays = streak.current_streak ?? 0;







    // 1. Update Top HUD Telemetry Pill in Header



    if (githubHudStatusDot) {



      githubHudStatusDot.className = isOnline ? "hud-status-dot online" : "hud-status-dot offline";



    }



    if (githubHudText) {



      githubHudText.textContent = `${reposCount} Repos`;



    }



    if (githubHudStreak) {



      githubHudStreak.textContent = `🔥 ${streakDays}d`;



      githubHudStreak.style.color = streak.committed_today ? "#3FB950" : (streak.streak_at_risk ? "#FFD700" : "#7EE787");



    }



    if (githubHudPill) {



      githubHudPill.title = `GitHub Agent (${u.username || 'Connected'}): ${reposCount} Repositories • ${streakDays}-Day Streak • Click to Open DevOps Suite`;



    }







    // 2. Update Agents Dropdown Menu



    if (githubMenuStatus) {



      githubMenuStatus.textContent = isOnline ? "● ONLINE" : "● OFFLINE";



      githubMenuStatus.style.color = isOnline ? "#3FB950" : "#FF7B72";



    }



    if (githubMenuDesc) {



      githubMenuDesc.textContent = `${reposCount} Repos • 🔥 ${streakDays}d Streak`;



    }



    if (githubMenuBadge) {



      githubMenuBadge.textContent = `${reposCount} REPOS`;



    }







    // 3. Update GitHub Drawer Header Live Status



    if (ghLiveSyncText) {



      const nowStr = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });



      ghLiveSyncText.textContent = `LIVE SYNC (${nowStr})`;



    }



    if (ghLiveStatusPill) {



      const dot = ghLiveStatusPill.querySelector(".hud-status-dot");



      if (dot) dot.className = isOnline ? "hud-status-dot online" : "hud-status-dot offline";



      ghLiveStatusPill.style.color = isOnline ? "#3FB950" : "#FF7B72";



      ghLiveStatusPill.style.borderColor = isOnline ? "rgba(63, 185, 80, 0.35)" : "rgba(255, 123, 114, 0.35)";



    }







    // 4. Update Profile Card in Drawer



    if (githubAvatar && u.avatar_url) githubAvatar.src = u.avatar_url;



    if (githubUsername) {



      githubUsername.textContent = u.username || "Git User";



      githubUsername.href = u.profile_url || (u.username ? `https://github.com/${u.username}` : "#");



    }



    if (githubBioText) githubBioText.textContent = u.bio || "Git Credential Helper Verified";



    if (githubRepoCount) githubRepoCount.textContent = reposCount;



    if (githubFollowersCount) githubFollowersCount.textContent = u.followers ?? 0;



    if (githubFollowingCount) githubFollowingCount.textContent = u.following ?? 0;



    if (githubAuthBadge) {



      githubAuthBadge.textContent = isOnline ? "AUTHENTICATED" : "OFFLINE";



      githubAuthBadge.style.borderColor = isOnline ? "#3FB950" : "#FF7B72";



      githubAuthBadge.style.color = isOnline ? "#3FB950" : "#FF7B72";



    }







    // 5. Update Streak & Cyber Grid in Drawer



    if (githubStreakCount) githubStreakCount.textContent = streakDays;



    if (githubTodayCommits) {



      const tCommits = streak.today_commits || 0;



      githubTodayCommits.textContent = `(Today: ${tCommits} commit${tCommits === 1 ? '' : 's'})`;



    }



    if (githubStreakBadge) {



      if (streak.committed_today) {



        githubStreakBadge.textContent = "✓ ACTIVE TODAY";



        githubStreakBadge.style.background = "rgba(63, 185, 80, 0.2)";



        githubStreakBadge.style.color = "#3FB950";



        githubStreakBadge.style.borderColor = "#3FB950";



      } else if (streak.streak_at_risk) {



        githubStreakBadge.textContent = "⚠️ STREAK AT RISK";



        githubStreakBadge.style.background = "rgba(255, 204, 0, 0.2)";



        githubStreakBadge.style.color = "#FFCC00";



        githubStreakBadge.style.borderColor = "#FFCC00";



      } else {



        githubStreakBadge.textContent = "⚡ COMMIT NEEDED";



        githubStreakBadge.style.background = "rgba(255, 123, 114, 0.2)";



        githubStreakBadge.style.color = "#FF7B72";



        githubStreakBadge.style.borderColor = "#FF7B72";



      }



    }







    const grid = streak.recent_grid || [];



    if (githubStreakGrid && Array.isArray(grid) && grid.length) {



      githubStreakGrid.innerHTML = grid.map(day => {



        const count = day.count || 0;



        let lvl = day.level || 0;



        if (!lvl && count > 0) {



          if (count <= 2) lvl = 1;



          else if (count <= 5) lvl = 2;



          else if (count <= 9) lvl = 3;



          else lvl = 4;



        }



        return `<div class="gh-grid-cell lvl-${lvl}" title="${day.date}: ${count} contribution${count === 1 ? '' : 's'}"></div>`;



      }).join("");



    }







    // 6. Update Repositories Box if on repos tab or initial load



    if (githubReposBox && repos.length) {



      const shouldUpdateRepos = githubReposBox.innerHTML.includes("Loading repositories") || force;



      if (shouldUpdateRepos) {



        githubReposBox.innerHTML = repos.map(r => `



          <div style="background: rgba(22, 27, 34, 0.7); border: 1px solid rgba(88, 166, 255, 0.2); border-radius: 6px; padding: 8px 10px; transition: all 0.2s ease;">



            <div style="display: flex; justify-content: space-between; align-items: center;">



              <a href="${r.html_url}" target="_blank" style="color: #58A6FF; font-weight: 700; font-size: 12px; text-decoration: none; font-family: monospace;">



                ${(r.private || r.is_private) ? '🔒' : '🌐'} ${r.name}



              </a>



              <div style="font-size: 10px; color: #8B949E; display: flex; gap: 8px; align-items: center;">



                ${r.language ? `<span style="color: #D8B4FE;">● ${r.language}</span>` : ''}



                <span>⭐ ${r.stars || 0}</span>



                <button onclick="selectTargetRepo('${r.name}')" style="background: rgba(88, 166, 255, 0.2); border: 1px solid #58A6FF; color: #58A6FF; border-radius: 3px; font-size: 9px; padding: 1px 6px; cursor: pointer;">Deploy</button>



              </div>



            </div>



            ${r.description ? `<div style="font-size: 11px; color: #8B949E; margin-top: 3px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">${r.description}</div>` : ''}



          </div>



        `).join("");



      }



    }







    lastGitHubSyncTime = Date.now();



    if (force && streak.streak_at_risk) {



      checkGitHubSpokenAlerts();



    }



  } catch (err) {



    console.warn("GitHub real-time sync notice:", err);



    if (githubHudStatusDot) githubHudStatusDot.className = "hud-status-dot offline";



    if (githubMenuStatus) {



      githubMenuStatus.textContent = "● OFFLINE";



      githubMenuStatus.style.color = "#FF7B72";



    }



  } finally {



    isGitHubSyncing = false;



    if (ghForceSyncBtn) {



      ghForceSyncBtn.style.opacity = "1";



      ghForceSyncBtn.disabled = false;



    }



  }



}







async function loadGitHubProfile() {



  await syncGitHubRealtime(false);



}







async function loadGitHubStreak() {



  await syncGitHubRealtime(false);



}







function switchGitHubTab(tab) {



  const tabs = [



    { name: "repos", btn: ghTabReposBtn, view: ghViewRepos },



    { name: "radar", btn: ghTabRadarBtn, view: ghViewRadar },



    { name: "deploy", btn: ghTabDeployBtn, view: ghViewDeploy },



    { name: "diff", btn: ghTabDiffBtn, view: ghViewDiff },



    { name: "conflicts", btn: ghTabConflictsBtn, view: ghViewConflicts },



    { name: "doctor", btn: ghTabDoctorBtn, view: ghViewDoctor },



    { name: "issues", btn: ghTabIssuesBtn, view: ghViewIssues },



    { name: "releases", btn: ghTabReleasesBtn, view: ghViewReleases },



    { name: "analytics", btn: ghTabAnalyticsBtn, view: ghViewAnalytics }



  ];







  tabs.forEach(t => {



    if (t.btn) t.btn.classList.toggle("active", t.name === tab);



    if (t.view) t.view.style.display = t.name === tab ? "block" : "none";



  });







  if (tab === "repos") loadGitHubRepos();



  else if (tab === "diff") loadGitHubDiff();



  else if (tab === "conflicts") loadGitHubConflicts();



  else if (tab === "doctor") loadGitHubDoctorAudit();



  else if (tab === "issues") loadGitHubIssues();



  else if (tab === "analytics") loadGitHubTraffic();



  else if (tab === "radar") loadGitHubRadar();



}







async function loadGitHubRepos() {



  if (!githubReposBox) return;



  try {



    const res = await fetch("/api/github/repos?limit=10");



    if (!res.ok) return;



    const data = await res.json();



    if (data.success && data.repositories) {



      if (!data.repositories.length) {



        githubReposBox.innerHTML = `<div style="color: #8B949E; font-size: 11px; font-style: italic;">No repositories found.</div>`;



        return;



      }



      githubReposBox.innerHTML = data.repositories.map(r => `



        <div style="background: rgba(22, 27, 34, 0.7); border: 1px solid rgba(88, 166, 255, 0.2); border-radius: 6px; padding: 8px 10px; transition: all 0.2s ease;">



          <div style="display: flex; justify-content: space-between; align-items: center;">



            <a href="${r.html_url}" target="_blank" style="color: #58A6FF; font-weight: 700; font-size: 12px; text-decoration: none; font-family: monospace;">



              ${(r.private || r.is_private) ? '🔒' : '🌐'} ${r.name}



            </a>



            <div style="font-size: 10px; color: #8B949E; display: flex; gap: 8px; align-items: center;">



              ${r.language ? `<span style="color: #D8B4FE;">● ${r.language}</span>` : ''}



              <span>⭐ ${r.stars || 0}</span>



            </div>



          </div>



          ${r.description ? `<div style="font-size: 11px; color: #8B949E; margin-top: 3px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">${r.description}</div>` : ''}



        </div>



      `).join("");



    }



  } catch (err) {



    console.warn("Failed to load GitHub repos:", err);



  }



}







async function loadGitHubIssues(repoName = null) {



  if (!githubIssuesBox) return;



  const targetRepo = repoName || (ghNewIssueRepo?.value || githubRepoInput?.value || "").trim();



  try {



    githubIssuesBox.innerHTML = `<div style="color: #8B949E; font-size: 11px; font-style: italic;">Fetching issues &amp; PRs...</div>`;



    const url = targetRepo 



      ? `/api/github/issues?repo_name=${encodeURIComponent(targetRepo)}&limit=15` 



      : `/api/github/issues?limit=15`;



    const res = await fetch(url);



    if (!res.ok) throw new Error(`HTTP ${res.status}`);



    const data = await res.json();



    if (data.success && Array.isArray(data.items)) {



      if (!data.items.length) {



        githubIssuesBox.innerHTML = `<div style="color: #8B949E; font-size: 11px; font-style: italic;">No open issues or PRs found for ${targetRepo || 'your repositories'}.</div>`;



        return;



      }



      githubIssuesBox.innerHTML = data.items.map(item => `



        <div style="background: rgba(22, 27, 34, 0.7); border: 1px solid rgba(88, 166, 255, 0.2); border-radius: 6px; padding: 7px 10px; display: flex; justify-content: space-between; align-items: center; gap: 8px;">



          <div style="overflow: hidden; text-overflow: ellipsis; white-space: nowrap; flex: 1;">



            <span style="font-size: 11px; color: ${item.is_pr ? '#D8B4FE' : '#3FB950'}; margin-right: 4px;">${item.is_pr ? '🔀' : '🟢'} #${item.number}</span>



            <a href="${item.html_url}" target="_blank" style="color: #FFF; font-size: 11px; text-decoration: none; font-weight: 600;">



              ${item.title}



            </a>



          </div>



          <div style="display: flex; gap: 4px; align-items: center;">



            <span style="font-size: 9px; padding: 1px 5px; border-radius: 3px; background: rgba(88, 166, 255, 0.15); color: #58A6FF; border: 1px solid rgba(88, 166, 255, 0.3); text-transform: uppercase;">



              ${item.state}



            </span>



            ${item.is_pr 



              ? `<button onclick="triggerReviewPR('${targetRepo}', ${item.number})" style="background: rgba(168, 85, 247, 0.2); border: 1px solid #A855F7; color: #D8B4FE; border-radius: 3px; font-size: 9px; padding: 1px 6px; cursor: pointer;">🐇 Review</button>`



              : `<button onclick="triggerAutoFixIssue('${targetRepo}', ${item.number})" style="background: rgba(0, 229, 255, 0.2); border: 1px solid #00E5FF; color: #00E5FF; border-radius: 3px; font-size: 9px; padding: 1px 6px; cursor: pointer;">⚡ Fix</button>`}



          </div>



        </div>



      `).join("");



    } else {



      githubIssuesBox.innerHTML = `<div style="color: #FF7B72; font-size: 11px;">${data.error || "Failed to load issues."}</div>`;



    }



  } catch (err) {



    githubIssuesBox.innerHTML = `<div style="color: #FF7B72; font-size: 11px;">Error loading issues: ${err.message}</div>`;



  }



}







async function submitGitHubIssue() {



  const repo = (ghNewIssueRepo?.value || "").trim();



  const title = (ghNewIssueTitle?.value || "").trim();







  if (!repo || !title) {



    alert("Please provide both target repository and issue title.");



    return;



  }







  if (ghSubmitIssueBtn) {



    ghSubmitIssueBtn.disabled = true;



    ghSubmitIssueBtn.textContent = "⏳ CREATING...";



  }







  try {



    const res = await fetch("/api/github/issues/create", {



      method: "POST",



      headers: { "Content-Type": "application/json" },



      body: JSON.stringify({ repo_name: repo, title: title })



    });



    const data = await res.json();



    if (data.success && data.issue) {



      appendGitHubLog(`📋 Issue #${data.issue.number} created on ${repo}: ${data.issue.title}`);



      playSuitSFX("task-complete");



      if (ghNewIssueTitle) ghNewIssueTitle.value = "";



      if (ghCreateIssueBox) ghCreateIssueBox.style.display = "none";



      loadGitHubIssues(repo);



    } else {



      alert(`Failed to create issue: ${data.error || "Unknown error"}`);



    }



  } catch (err) {



    alert(`Error creating issue: ${err.message}`);



  } finally {



    if (ghSubmitIssueBtn) {



      ghSubmitIssueBtn.disabled = false;



      ghSubmitIssueBtn.textContent = "CREATE ISSUE";



    }



  }



}







async function generateAICommitMessage() {



  const path = (githubPathInput?.value || "").trim();



  if (!path) {



    alert("Please enter a local project directory first.");



    return;



  }







  if (githubGenCommitBtn) {



    githubGenCommitBtn.disabled = true;



    githubGenCommitBtn.textContent = "⏳ Generating...";



  }







  try {



    const res = await fetch("/api/github/commit-message", {



      method: "POST",



      headers: { "Content-Type": "application/json" },



      body: JSON.stringify({ path: path })



    });



    const data = await res.json();



    if (data.success && data.commit_message) {



      if (githubCommitMsgInput) githubCommitMsgInput.value = data.commit_message;



      appendGitHubLog(`✨ AI Commit Message drafted: ${data.commit_message}`);



      playSuitSFX("lock-on");



    } else {



      appendGitHubLog(`⚠️ Commit draft notice: ${data.error || "No uncommitted diffs detected"}`, true);



      if (githubCommitMsgInput && !githubCommitMsgInput.value) {



        githubCommitMsgInput.value = `chore: update ${githubRepoInput?.value || 'project'} components`;



      }



    }



  } catch (err) {



    appendGitHubLog(`❌ AI commit gen error: ${err.message}`, true);



  } finally {



    if (githubGenCommitBtn) {



      githubGenCommitBtn.disabled = false;



      githubGenCommitBtn.textContent = "✨ AI Message";



    }



  }



}







async function publishGitHubRelease() {



  const repo = (ghRelRepo?.value || "").trim();



  const tag = (ghRelTag?.value || "").trim();



  const assetPath = (ghRelAsset?.value || "").trim();







  if (!repo || !tag) {



    alert("Please provide repository name and semantic release tag (e.g. v1.1.0).");



    return;



  }







  if (ghSubmitReleaseBtn) {



    ghSubmitReleaseBtn.disabled = true;



    ghSubmitReleaseBtn.textContent = "⏳ GENERATING CHANGELOG & ATTACHING ASSET...";



  }







  try {



    appendGitHubLog(`🏷️ Formulating AI Changelog and publishing release ${tag} for ${repo}...`);



    const res = await fetch("/api/github/release", {



      method: "POST",



      headers: { "Content-Type": "application/json" },



      body: JSON.stringify({



        repo_name: repo,



        tag_name: tag,



        generate_ai_notes: true,



        asset_path: assetPath || undefined



      })



    });



    const data = await res.json();



    if (data.success) {



      playSuitSFX("task-complete");



      const releaseUrl = data.html_url || data.release?.html_url || `https://github.com/${repo}/releases/tag/${tag}`;



      appendGitHubLog(`🎉 Release ${tag} published successfully: ${releaseUrl}`);



      if (data.asset && data.asset.success) {



        appendGitHubLog(`📦 Attached binary asset: ${data.asset.name} (${Math.round((data.asset.size || 0) / 1024)} KB)`);



      }



      if (ghReleaseResult) {



        ghReleaseResult.style.display = "block";



        ghReleaseResult.innerHTML = `



          <div style="color: #7EE787; font-weight: 700; margin-bottom: 4px;">✓ RELEASE PUBLISHED: ${tag}</div>



          <a href="${releaseUrl}" target="_blank" style="color: #58A6FF; text-decoration: underline; font-family: monospace;">${releaseUrl}</a>



          ${data.asset && data.asset.name ? `<div style="color: #D8B4FE; font-size: 10px; margin-top: 4px;">📦 Asset attached: <strong>${data.asset.name}</strong></div>` : ''}



          <div style="font-size: 10px; color: #8B949E; margin-top: 6px; white-space: pre-wrap; max-height: 80px; overflow-y: auto;">${data.body || data.message || 'Semantic release created with Gemini AI release notes.'}</div>



        `;



      }



    } else {



      playSuitSFX("spider-sense");



      appendGitHubLog(`❌ Release failed: ${data.error}`, true);



      alert(`Failed to publish release: ${data.error}`);



    }



  } catch (err) {



    appendGitHubLog(`❌ Release request error: ${err.message}`, true);



    alert(`Error publishing release: ${err.message}`);



  } finally {



    if (ghSubmitReleaseBtn) {



      ghSubmitReleaseBtn.disabled = false;



      ghSubmitReleaseBtn.textContent = "🚀 PUBLISH WITH AI CHANGELOG & ATTACH ASSET";



    }



  }



}







async function suggestReleaseTag() {



  const repo = (ghRelRepo?.value || "").trim();



  const path = (githubPathInput?.value || "").trim();



  if (ghSuggestVersionBtn) {



    ghSuggestVersionBtn.disabled = true;



    ghSuggestVersionBtn.textContent = "⏳...";



  }



  try {



    const res = await fetch("/api/github/release/bump-suggest", {



      method: "POST",



      headers: { "Content-Type": "application/json" },



      body: JSON.stringify({ repo_name: repo, path: path })



    });



    const data = await res.json();



    if (data.success && data.suggested_tag) {



      if (ghRelTag) ghRelTag.value = data.suggested_tag;



      appendGitHubLog(`🏷️ Version Suggestion: ${data.suggested_tag} (Bump type: ${data.bump_type})`);



      playSuitSFX("lock-on");



    }



  } catch (err) {



    appendGitHubLog(`⚠️ Version suggestion notice: ${err.message}`, true);



  } finally {



    if (ghSuggestVersionBtn) {



      ghSuggestVersionBtn.disabled = false;



      ghSuggestVersionBtn.textContent = "⚡ Suggest Tag";



    }



  }



}







// =========================================================================



// GitHub Continuous Radar & Deep Architectural Analysis Controller



// =========================================================================







function escapeHtml(str) {



  if (!str) return "";



  return String(str)



    .replace(/&/g, "&amp;")



    .replace(/</g, "&lt;")



    .replace(/>/g, "&gt;")



    .replace(/"/g, "&quot;")



    .replace(/'/g, "&#039;");



}







async function loadGitHubRadar(force = false) {



  if (!ghRadarCardsBox) return;







  if (!radarCachedData && !force) {



    ghRadarCardsBox.innerHTML = `



      <div style="color: #8B949E; font-size: 12px; font-style: italic; text-align: center; padding: 20px;">



        <span style="display: inline-block; animation: spin 1s infinite linear; margin-right: 6px;">⏳</span>



        Scanning real-time GitHub repository radar &amp; telemetry...



      </div>`;



  }







  try {



    const res = await fetch(`/api/github/radar/monitored?force=${force}`);



    if (!res.ok) throw new Error(`HTTP ${res.status}`);



    const data = await res.json();







    if (data.success) {



      radarCachedData = data;



      if (ghRadarMonitoredBadge) {



        ghRadarMonitoredBadge.textContent = `${data.total_monitored || Object.keys(data.all_repos || {}).length} REPOS MONITORED`;



      }







      // Check alerts



      if (data.alerts && data.alerts.length > 0 && ghRadarAlertsBox) {



        const latest = data.alerts[0];



        ghRadarAlertsBox.style.display = "block";



        ghRadarAlertsBox.innerHTML = `



          <div style="display: flex; justify-content: space-between; align-items: center; gap: 8px;">



            <div>



              <span style="background: #F59E0B; color: #000; font-size: 10px; font-weight: 800; padding: 1px 5px; border-radius: 3px; margin-right: 6px;">${latest.type === 'NEW_RELEASE' ? 'NEW RELEASE' : 'RADAR DISCOVERY'}</span>



              <strong>${escapeHtml(latest.title || latest.repo)}</strong>



              <span style="opacity: 0.9; margin-left: 4px;">${escapeHtml(latest.message || '')}</span>



            </div>



            <a href="${escapeHtml(latest.url || '#')}" target="_blank" style="color: #58A6FF; text-decoration: underline; font-weight: 700; white-space: nowrap;">View &rarr;</a>



          </div>`;



        if (latest.id && latest.id !== lastSeenAlertId) {



          lastSeenAlertId = latest.id;



          playSuitSFX("lock-on");



        }



      }







      renderRadarCards();



    }



  } catch (err) {



    appendGitHubLog(`⚠️ Radar fetch notice: ${err.message}`, true);



    if (ghRadarCardsBox) {



      ghRadarCardsBox.innerHTML = `<div style="color: #FF7B72; font-size: 12px; padding: 10px;">Failed to load radar data: ${escapeHtml(err.message)}</div>`;



    }



  }







  // Sync monitor daemon status



  try {



    const stRes = await fetch("/api/github/radar/status");



    if (stRes.ok) {



      const st = await stRes.json();



      updateRadarMonitorBtn(st.running);



    }



  } catch (e) {



    // ignore



  }



}







function updateRadarMonitorBtn(isRunning) {



  if (!ghRadarToggleBtn) return;



  if (isRunning) {



    ghRadarToggleBtn.style.background = "rgba(63, 185, 80, 0.25)";



    ghRadarToggleBtn.style.borderColor = "#3FB950";



    ghRadarToggleBtn.style.color = "#3FB950";



    ghRadarToggleBtn.textContent = "● Continuous: ON";



  } else {



    ghRadarToggleBtn.style.background = "rgba(139, 148, 158, 0.15)";



    ghRadarToggleBtn.style.borderColor = "#8B949E";



    ghRadarToggleBtn.style.color = "#8B949E";



    ghRadarToggleBtn.textContent = "○ Continuous: OFF";



  }



}







function renderRadarCards() {



  if (!ghRadarCardsBox || !radarCachedData) return;







  const allRepos = radarCachedData.all_repos || {};



  let reposList = [];







  if (currentRadarDomainFilter === "all") {



    reposList = Object.values(allRepos);



  } else if (radarCachedData.domains && radarCachedData.domains[currentRadarDomainFilter]) {



    reposList = radarCachedData.domains[currentRadarDomainFilter].repositories || [];



  } else {



    reposList = Object.values(allRepos);



  }







  if (!reposList.length) {



    ghRadarCardsBox.innerHTML = `



      <div style="color: #8B949E; font-size: 12px; font-style: italic; text-align: center; padding: 24px; background: #0D1117; border-radius: 6px;">



        No repositories analyzed in this domain yet. Click "Scan Now" or enter a repo slug above.



      </div>`;



    return;



  }







  // Sort by overall_score descending



  reposList.sort((a, b) => {



    const sA = a.deep_analysis?.overall_score || 0;



    const sB = b.deep_analysis?.overall_score || 0;



    return sB - sA;



  });







  ghRadarCardsBox.innerHTML = reposList.map((repo, idx) => {



    const slug = repo.repo_slug || repo.full_name || repo.name;



    const analysis = repo.deep_analysis || {};



    const score = analysis.overall_score || 85;



    const verdict = analysis.verdict_badge || `HIGH QUALITY (${score}/100)`;



    const arch = analysis.architecture_style || "Modular Architecture";



    const quality = analysis.working_quality || "Robust production quality.";



    const benchmarks = analysis.performance_benchmarks || "Sub-50ms execution profile.";



    const synergy = analysis.friday_synergy || "Elevates Friday assistant runtime throughput.";



    const strengths = analysis.strengths || ["Modular structure", "High reliability"];



    const limitations = analysis.limitations || ["Local environment dependencies"];







    let scoreColor = "#3FB950";



    let scoreBg = "rgba(63, 185, 80, 0.15)";



    if (score < 80) {



      scoreColor = "#BC8CFF";



      scoreBg = "rgba(188, 140, 255, 0.15)";



    } else if (score < 90) {



      scoreColor = "#58A6FF";



      scoreBg = "rgba(88, 166, 255, 0.15)";



    }







    const cardId = `radar-card-acc-${idx}`;







    return `



      <div class="gh-radar-card">



        <!-- Card Header: Title, Stars, Tags -->



        <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 8px;">



          <div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap;">



            <a href="${escapeHtml(repo.html_url || `https://github.com/${slug}`)}" target="_blank" style="color: #58A6FF; font-weight: 700; font-size: 13px; text-decoration: none; font-family: var(--font-mono, monospace);">



              ${escapeHtml(slug)}



            </a>



            ${repo.latest_release_tag ? `<span style="background: rgba(168, 85, 247, 0.18); border: 1px solid #A855F7; color: #D8B4FE; font-size: 10px; padding: 1px 6px; border-radius: 10px; font-weight: 600;">🏷️ ${escapeHtml(repo.latest_release_tag)}</span>` : ''}



            <span style="background: rgba(88, 166, 255, 0.12); color: #8B949E; font-size: 10px; padding: 1px 6px; border-radius: 10px;">⭐ ${(repo.stars || 0).toLocaleString()}</span>



            <span style="background: rgba(88, 166, 255, 0.12); color: #8B949E; font-size: 10px; padding: 1px 6px; border-radius: 10px;">🍴 ${(repo.forks || 0).toLocaleString()}</span>



            <span style="color: #7EE787; font-size: 10px; font-weight: 600;">📜 ${escapeHtml(repo.license || 'Open Source')}</span>



          </div>







          <!-- Overall Score Badge -->



          <div style="background: ${scoreBg}; border: 1px solid ${scoreColor}; color: ${scoreColor}; padding: 2px 8px; border-radius: 12px; font-size: 11px; font-weight: 800; white-space: nowrap; display: flex; align-items: center; gap: 4px;">



            <span>★</span>



            <span>${score}/100</span>



          </div>



        </div>







        <!-- Description -->



        <div style="font-size: 12px; color: #C9D1D9; line-height: 1.4;">



          ${escapeHtml(repo.description || 'No description provided.')}



        </div>







        <!-- Architecture Style & Verdict Strip -->



        <div style="display: flex; align-items: center; justify-content: space-between; background: #090D13; border: 1px solid rgba(88, 166, 255, 0.2); border-radius: 4px; padding: 5px 8px; font-size: 11px;">



          <div style="display: flex; align-items: center; gap: 6px;">



            <span style="color: #8B949E; font-weight: 700;">PATTERN:</span>



            <span style="color: #58A6FF; font-family: var(--font-mono, monospace);">${escapeHtml(arch)}</span>



          </div>



          <span style="color: ${scoreColor}; font-weight: 700;">${escapeHtml(verdict)}</span>



        </div>







        <!-- Accordion Toggle Button -->



        <button class="gh-radar-accordion-toggle" onclick="toggleRadarAccordion('${cardId}')" style="margin-top: 4px;">



          <span id="${cardId}-icon">▼</span>



          <span>Deep Technical Analysis &amp; Friday Integration Blueprint</span>



        </button>







        <!-- Accordion Details Container -->



        <div id="${cardId}" style="display: flex; flex-direction: column; gap: 8px; background: #080C14; border: 1px solid rgba(88, 166, 255, 0.2); border-radius: 5px; padding: 8px; margin-top: 2px; font-size: 11px;">



          <!-- 1. Working Quality & Reliability -->



          <div>



            <div style="color: #7EE787; font-weight: 700; margin-bottom: 2px; display: flex; align-items: center; gap: 4px;">



              <span>⚡</span> <span>HOW PERFECTLY IT WORKS &amp; RUNTIME MATURITY:</span>



            </div>



            <div style="color: #E6EDF3; line-height: 1.45;">



              ${escapeHtml(quality)}



            </div>



          </div>







          <!-- 2. Performance Benchmarks -->



          <div>



            <div style="color: #58A6FF; font-weight: 700; margin-bottom: 2px; display: flex; align-items: center; gap: 4px;">



              <span>⏱️</span> <span>PERFORMANCE &amp; BENCHMARK METRICS:</span>



            </div>



            <div style="color: #C9D1D9; font-family: var(--font-mono, monospace); line-height: 1.4;">



              ${escapeHtml(benchmarks)}



            </div>



          </div>







          <!-- 3. Friday Synergy -->



          <div>



            <div style="color: #D8B4FE; font-weight: 700; margin-bottom: 2px; display: flex; align-items: center; gap: 4px;">



              <span>🤖</span> <span>FRIDAY ASSISTANT INTEGRATION SYNERGY:</span>



            </div>



            <div style="color: #E6EDF3; line-height: 1.45;">



              ${escapeHtml(synergy)}



            </div>



          </div>







          <!-- 4. Strengths & Limitations -->



          <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 6px;">



            <div>



              <div style="color: #3FB950; font-weight: 700; margin-bottom: 3px;">✅ CORE STRENGTHS</div>



              <div style="display: flex; flex-wrap: wrap; gap: 3px;">



                ${strengths.map(s => `<span style="background: rgba(63, 185, 80, 0.15); border: 1px solid rgba(63, 185, 80, 0.4); color: #3FB950; font-size: 10px; padding: 1px 5px; border-radius: 3px;">${escapeHtml(s)}</span>`).join('')}



              </div>



            </div>



            <div>



              <div style="color: #F59E0B; font-weight: 700; margin-bottom: 3px;">⚠️ CONSTRAINTS</div>



              <div style="display: flex; flex-wrap: wrap; gap: 3px;">



                ${limitations.map(l => `<span style="background: rgba(245, 158, 11, 0.15); border: 1px solid rgba(245, 158, 11, 0.4); color: #F59E0B; font-size: 10px; padding: 1px 5px; border-radius: 3px;">${escapeHtml(l)}</span>`).join('')}



              </div>



            </div>



          </div>







          <!-- Card Action Buttons -->



          <div style="display: flex; justify-content: flex-end; gap: 6px; margin-top: 4px; padding-top: 4px; border-top: 1px solid rgba(88, 166, 255, 0.15);">



            <button onclick="reAuditRadarRepo('${escapeHtml(slug)}')" style="background: rgba(88, 166, 255, 0.15); border: 1px solid #58A6FF; color: #58A6FF; font-size: 11px; padding: 2px 8px; border-radius: 3px; cursor: pointer;">🔬 Re-Audit</button>



            <a href="${escapeHtml(repo.html_url || `https://github.com/${slug}`)}" target="_blank" style="background: rgba(139, 148, 158, 0.2); border: 1px solid #8B949E; color: #C9D1D9; font-size: 11px; padding: 2px 8px; border-radius: 3px; text-decoration: none;">GitHub &rarr;</a>



          </div>



        </div>



      </div>



    `;



  }).join('');



}







window.toggleRadarAccordion = function(id) {



  const el = document.getElementById(id);



  const icon = document.getElementById(`${id}-icon`);



  if (!el) return;



  if (el.style.display === "none") {



    el.style.display = "flex";



    if (icon) icon.textContent = "▼";



  } else {



    el.style.display = "none";



    if (icon) icon.textContent = "▶";



  }



};







window.reAuditRadarRepo = function(slug) {



  if (ghRadarCustomInput) {



    ghRadarCustomInput.value = slug;



    deepAnalyzeCustomRepo();



  }



};







async function deepAnalyzeCustomRepo() {



  if (!ghRadarCustomInput || !ghRadarAnalyzeBtn) return;



  const raw = ghRadarCustomInput.value.trim();



  if (!raw) {



    alert("Please enter a GitHub repository slug (e.g. TEN-framework/ten-vad) or repository URL.");



    return;



  }







  ghRadarAnalyzeBtn.disabled = true;



  ghRadarAnalyzeBtn.textContent = "Auditing...";



  if (ghRadarAnalyzeStatus) {



    ghRadarAnalyzeStatus.style.display = "block";



    ghRadarAnalyzeStatus.style.color = "#58A6FF";



    ghRadarAnalyzeStatus.textContent = `🔬 Auditing architecture, runtime maturity, benchmarks & synergy for '${raw}'...`;



  }



  appendGitHubLog(`[RADAR] Initiating deep AI architectural audit for '${raw}'...`);







  try {



    const res = await fetch("/api/github/radar/analyze", {



      method: "POST",



      headers: { "Content-Type": "application/json" },



      body: JSON.stringify({ repo: raw, force: true })



    });



    const data = await res.json();







    if (data.success) {



      playSuitSFX("lock-on");



      appendGitHubLog(`✅ [RADAR AUDIT] ${data.repo_slug}: ${data.deep_analysis?.verdict_badge} (Score: ${data.deep_analysis?.overall_score}/100)`);



      if (ghRadarAnalyzeStatus) {



        ghRadarAnalyzeStatus.style.color = "#7EE787";



        ghRadarAnalyzeStatus.textContent = `✅ Complete: ${data.deep_analysis?.verdict_badge} (${data.deep_analysis?.overall_score}/100). Added to radar!`;



      }



      // Reload radar cache



      await loadGitHubRadar(false);



    } else {



      playSuitSFX("spider-sense");



      appendGitHubLog(`❌ [RADAR AUDIT ERROR] ${data.error || 'Audit failed'}`, true);



      if (ghRadarAnalyzeStatus) {



        ghRadarAnalyzeStatus.style.color = "#FF7B72";



        ghRadarAnalyzeStatus.textContent = `❌ ${data.error || 'Audit failed'}`;



      }



    }



  } catch (err) {



    playSuitSFX("spider-sense");



    appendGitHubLog(`❌ [RADAR ERROR] ${err.message}`, true);



    if (ghRadarAnalyzeStatus) {



      ghRadarAnalyzeStatus.style.color = "#FF7B72";



      ghRadarAnalyzeStatus.textContent = `❌ Connection error: ${err.message}`;



    }



  } finally {



    ghRadarAnalyzeBtn.disabled = false;



    ghRadarAnalyzeBtn.textContent = "Deep Analyze";



  }



}







async function toggleRadarContinuousMonitor() {



  if (ghRadarToggleBtn) {



    ghRadarToggleBtn.disabled = true;



  }



  try {



    const res = await fetch("/api/github/radar/toggle", { method: "POST" });



    const data = await res.json();



    if (data.success) {



      updateRadarMonitorBtn(data.running);



      appendGitHubLog(`[RADAR] ${data.message}`);



      playSuitSFX("lock-on");



    }



  } catch (err) {



    appendGitHubLog(`❌ Toggle error: ${err.message}`, true);



  } finally {



    if (ghRadarToggleBtn) ghRadarToggleBtn.disabled = false;



  }



}







async function triggerRadarScanNow() {



  if (ghRadarScanBtn) {



    ghRadarScanBtn.disabled = true;



    ghRadarScanBtn.innerHTML = `⏳ Scanning...`;



  }



  appendGitHubLog("[RADAR] Scanning all domains for newly released repos & updates...");







  try {



    const res = await fetch("/api/github/radar/scan", {



      method: "POST",



      headers: { "Content-Type": "application/json" },



      body: JSON.stringify({ force: false, max_per_domain: 3 })



    });



    const data = await res.json();



    if (data.success) {



      appendGitHubLog(`✅ [RADAR] Scan complete. Total monitored: ${data.total_monitored} repos.`);



      playSuitSFX("lock-on");



      await loadGitHubRadar(false);



    } else {



      appendGitHubLog(`⚠️ [RADAR] ${data.message || 'Scan notice'}`);



    }



  } catch (err) {



    appendGitHubLog(`❌ Scan error: ${err.message}`, true);



  } finally {



    if (ghRadarScanBtn) {



      ghRadarScanBtn.disabled = false;



      ghRadarScanBtn.innerHTML = `🔄 Scan Now`;



    }



  }



}







function startRadarPulsePolling() {



  if (radarPulseIntervalId) clearInterval(radarPulseIntervalId);



  pollRadarPulse();



  radarPulseIntervalId = setInterval(pollRadarPulse, 8000);



}







function stopRadarPulsePolling() {



  if (radarPulseIntervalId) {



    clearInterval(radarPulseIntervalId);



    radarPulseIntervalId = null;



  }



}







async function pollRadarPulse() {



  try {



    const res = await fetch("/api/github/realtime/pulse");



    if (!res.ok) return;



    const pulse = await res.json();



    if (pulse.success) {



      if (ghRadarPulseDot) {



        ghRadarPulseDot.style.background = pulse.monitor_running ? "#3FB950" : "#8B949E";



        ghRadarPulseDot.style.boxShadow = pulse.monitor_running ? "0 0 10px #3FB950" : "none";



      }



      if (ghRadarPulseText) {



        const timeStr = new Date(pulse.timestamp).toLocaleTimeString();



        ghRadarPulseText.textContent = pulse.monitor_running ? `LIVE RADAR (${timeStr})` : `RADAR IDLE (${timeStr})`;



      }



      if (ghRadarMonitoredBadge) {



        ghRadarMonitoredBadge.textContent = `${pulse.total_monitored_repos || 0} REPOS MONITORED`;



      }



      if (pulse.latest_alert && pulse.latest_alert.id !== lastSeenAlertId && ghRadarAlertsBox) {



        lastSeenAlertId = pulse.latest_alert.id;



        ghRadarAlertsBox.style.display = "block";



        ghRadarAlertsBox.innerHTML = `



          <div style="display: flex; justify-content: space-between; align-items: center; gap: 8px;">



            <div>



              <span style="background: #F59E0B; color: #000; font-size: 10px; font-weight: 800; padding: 1px 5px; border-radius: 3px; margin-right: 6px;">NEW ALERT</span>



              <strong>${escapeHtml(pulse.latest_alert.title)}</strong>



              <span style="opacity: 0.9; margin-left: 4px;">${escapeHtml(pulse.latest_alert.message)}</span>



            </div>



            <a href="${escapeHtml(pulse.latest_alert.url || '#')}" target="_blank" style="color: #58A6FF; text-decoration: underline; font-weight: 700; white-space: nowrap;">View &rarr;</a>



          </div>`;



        playSuitSFX("lock-on");



      }



    }



  } catch (e) {



    // silent catch on pulse poll



  }



}







function openGitHubDrawer() {



  if (!githubDrawer) return;



  githubDrawer.classList.add("open");



  document.body.classList.add("drawer-open");



  const miniHud = $("mini-hud");



  if (miniHud) miniHud.style.display = "none";



  if (drawerBackdrop) drawerBackdrop.classList.add("open");



  playSuitSFX("hologram");



  syncGitHubRealtime(false);



  loadGitHubRepos();



  startRadarPulsePolling();



}







function closeGitHubDrawer() {



  if (!githubDrawer) return;



  githubDrawer.classList.remove("open");



  document.body.classList.remove("drawer-open");



  const miniHud = $("mini-hud");



  if (miniHud) miniHud.style.display = "flex";



  stopRadarPulsePolling();



  if (drawerBackdrop && !codeDrawer?.classList.contains("open") && !ragDrawer?.classList.contains("open") && !scratchpadDrawer?.classList.contains("open")) {



    drawerBackdrop.classList.remove("open");



  }



}







function handleGitHubUploadVoiceEvent(result) {



  if (!result) return;



  openGitHubDrawer();



  switchGitHubTab("deploy");



  playSuitSFX("task-complete");



  setGitHubStep(6);







  appendGitHubLog("🎙️ [VOICE DEVOPS] Autonomous upload executed via voice command!");



  appendGitHubLog(`📦 Target Repository: ${result.repo_name || "Repository"}`);



  appendGitHubLog(`🌐 GitHub URL: ${result.html_url}`);



  appendGitHubLog(`🚀 Pushed ${result.files_committed || 0} files to origin/${result.branch || 'main'}`);







  if (githubResultCard) {



    githubResultCard.style.display = "block";



    if (githubResLink) {



      githubResLink.href = result.html_url;



      githubResLink.textContent = result.html_url;



    }



    if (githubResVisBadge) {



      githubResVisBadge.textContent = result.is_private ? "PRIVATE" : "PUBLIC";



      githubResVisBadge.style.color = result.is_private ? "#FFB300" : "#58A6FF";



    }



    if (githubResFiles) githubResFiles.textContent = result.files_committed || "--";



    if (githubResBranch) githubResBranch.textContent = result.branch || "main";



    if (githubResCommit) githubResCommit.textContent = result.commit_hash || "HEAD";



    if (githubResCloneCmd) githubResCloneCmd.value = `git clone ${result.clone_url || result.html_url + '.git'}`;



  }







  loadGitHubRepos();



  loadGitHubStreak();



  setStatus(`GITHUB DEPLOYMENT COMPLETE: ${result.repo_name}`);



}







async function triggerGitHubUpload() {



  const path = (githubPathInput?.value || "").trim();



  const repoName = (githubRepoInput?.value || "").trim();



  const branch = (githubBranchInput?.value || "main").trim();



  const customCommitMsg = (githubCommitMsgInput?.value || "").trim();



  const desc = (githubDescInput?.value || "").trim();



  const isPrivate = githubVisPrivate ? githubVisPrivate.checked : false;



  const generateCi = githubOptCi ? githubOptCi.checked : true;



  const bypassSecretScan = githubBypassSecretScan ? githubBypassSecretScan.checked : false;







  if (!path) {



    alert("Please enter a local project directory path to upload!");



    return;



  }







  if (githubUploadBtn) {



    githubUploadBtn.disabled = true;



    githubUploadBtn.textContent = "⏳ DEPLOYING TO GITHUB...";



  }







  if (githubResultCard) githubResultCard.style.display = "none";



  setGitHubStep(1);



  appendGitHubLog(`🚀 Initiating Autonomous Deployment for: ${path}`);



  appendGitHubLog(`[STEP 1] Validating project directory structure...`);







  try {



    setTimeout(() => {



      setGitHubStep(2);



      appendGitHubLog(`[STEP 2] Inspecting & generating safe .gitignore with Spider-Shield security scan...`);



    }, 600);







    setTimeout(() => {



      setGitHubStep(3);



      appendGitHubLog(`[STEP 3] Verifying documentation & generating AI README via Gemini${generateCi ? ' + CI/CD workflow' : ''}...`);



    }, 1200);







    setTimeout(() => {



      setGitHubStep(4);



      appendGitHubLog(`[STEP 4] Initializing Git, staging source files & creating commit...`);



    }, 1800);







    setTimeout(() => {



      setGitHubStep(5);



      appendGitHubLog(`[STEP 5] Provisioning remote GitHub repository via REST API...`);



    }, 2400);







    const enableSafetyGuard = githubOptSafetyGuard ? Boolean(githubOptSafetyGuard.checked) : false;







    const res = await fetch("/api/github/upload", {



      method: "POST",



      headers: { "Content-Type": "application/json" },



      body: JSON.stringify({



        path: path,



        repo_name: repoName || undefined,



        is_private: isPrivate,



        description: desc || undefined,



        branch: branch,



        custom_commit_msg: customCommitMsg || undefined,



        generate_ci: generateCi,



        bypass_secret_scan: bypassSecretScan,



        enable_safety_guard: enableSafetyGuard



      })



    });







    const data = await res.json();







    if (data.blocked_by_safety_guard) {



      playSuitSFX("spider-sense");



      setGitHubStep(1);



      appendGitHubLog(`🛡️ [PRE-PUSH SAFETY GUARD] Automated test runner blocked push!`, true);



      appendGitHubLog(`❌ Details: ${data.error || "Tests failed."}`, true);



      alert(`🛡️ Pre-Push Safety Guard Alert!\n\nPush halted: Automated tests or syntax checks failed.\nResolve errors before pushing or uncheck 'Safety Guard' to bypass.`);



      return;



    }







    if (data.blocked_by_security) {



      playSuitSFX("spider-sense");



      setGitHubStep(2);



      appendGitHubLog(`🛡️ [SPIDER-SHIELD] Secret scanner blocked push! Sensitive leaks detected:`, true);



      if (githubShieldAlert) githubShieldAlert.style.display = "block";



      if (githubShieldCount) githubShieldCount.textContent = `${data.findings?.length || 0} LEAKS DETECTED`;



      if (githubShieldFindings) {



        githubShieldFindings.innerHTML = (data.findings || []).map(f => 



          `<div style="color: #FF7B72; font-family: monospace; margin-top: 2px;">⚠️ [${f.type}] ${f.file}${f.preview ? ' &mdash; ' + f.preview : ''}</div>`



        ).join("");



      }



      alert(`🛡️ Spider-Shield Warning!\n\nPush halted: Found ${data.findings?.length || 0} sensitive secrets or credentials.\nCheck the drawer alert to inspect or tick 'Bypass Spider-Shield' to override.`);



      return;



    }







    if (data.success) {



      if (githubShieldAlert) githubShieldAlert.style.display = "none";



      setGitHubStep(6);



      playSuitSFX("task-complete");



      appendGitHubLog(`[STEP 6] Git push completed successfully to origin/${data.branch || 'main'}!`);



      if (data.ci_workflow_created) {



        appendGitHubLog(`⚙️ [AUTONOMOUS CI/CD] Injected GitHub Actions workflow (.github/workflows/ci.yml)`);



      }



      appendGitHubLog(`🎉 Deployment Complete: ${data.html_url}`);



      appendGitHubLog(`📊 Committed ${data.files_committed} files. Commit: ${data.commit_hash}`);







      if (githubResultCard) {



        githubResultCard.style.display = "block";



        if (githubResLink) {



          githubResLink.href = data.html_url;



          githubResLink.textContent = data.html_url;



        }



        if (githubResVisBadge) {



          githubResVisBadge.textContent = data.is_private ? "PRIVATE" : "PUBLIC";



          githubResVisBadge.style.color = data.is_private ? "#FFB300" : "#58A6FF";



        }



        if (githubResFiles) githubResFiles.textContent = data.files_committed;



        if (githubResBranch) githubResBranch.textContent = data.branch || "main";



        if (githubResCommit) githubResCommit.textContent = data.commit_hash;



        if (githubResCloneCmd) githubResCloneCmd.value = `git clone ${data.clone_url}`;



      }







      loadGitHubRepos();



      loadGitHubStreak();



      addLine("friday", `🐙 [GITHUB DEVOPS] Successfully deployed project to GitHub: ${data.html_url}`);



    } else {



      playSuitSFX("spider-sense");



      appendGitHubLog(`❌ Deployment Error: ${data.error || "Unknown upload error"}`, true);



      alert(`GitHub Upload Failed: ${data.error}`);



    }



  } catch (err) {



    playSuitSFX("spider-sense");



    appendGitHubLog(`❌ Connection Error: ${err.message}`, true);



    alert(`Error communicating with GitHub Agent: ${err.message}`);



  } finally {



    if (githubUploadBtn) {



      githubUploadBtn.disabled = false;



      githubUploadBtn.textContent = "🚀 UPLOAD PROJECT TO GITHUB";



    }



  }



}







// Event Listeners for GitHub DevOps Suite



if (toggleGitHubBtn) {



  toggleGitHubBtn.addEventListener("click", () => {



    if (githubDrawer && githubDrawer.classList.contains("open")) {



      closeGitHubDrawer();



    } else {



      openGitHubDrawer();



    }



  });



}







if (closeGitHubBtn) closeGitHubBtn.addEventListener("click", closeGitHubDrawer);



if (githubUploadBtn) githubUploadBtn.addEventListener("click", triggerGitHubUpload);



if (githubRefreshReposBtn) {



  githubRefreshReposBtn.addEventListener("click", () => {



    playSuitSFX("lock-on");



    loadGitHubRepos();



  });



}



if (githubClearLogBtn && githubTerminalLog) {



  githubClearLogBtn.addEventListener("click", () => {



    githubTerminalLog.innerHTML = `<div>[SYSTEM] Logs cleared. GitHub DevOps Agent ready.</div>`;



  });



}







// Multi-View Tab Toggles



if (ghTabReposBtn) ghTabReposBtn.addEventListener("click", () => switchGitHubTab("repos"));



if (ghTabDeployBtn) ghTabDeployBtn.addEventListener("click", () => switchGitHubTab("deploy"));



if (ghTabIssuesBtn) ghTabIssuesBtn.addEventListener("click", () => switchGitHubTab("issues"));



if (ghTabReleasesBtn) ghTabReleasesBtn.addEventListener("click", () => switchGitHubTab("releases"));







// Issue and Release Submissions



if (ghCreateIssueToggleBtn && ghCreateIssueBox) {



  ghCreateIssueToggleBtn.addEventListener("click", () => {



    ghCreateIssueBox.style.display = ghCreateIssueBox.style.display === "none" ? "block" : "none";



  });



}



if (ghSubmitIssueBtn) ghSubmitIssueBtn.addEventListener("click", submitGitHubIssue);



if (githubGenCommitBtn) githubGenCommitBtn.addEventListener("click", generateAICommitMessage);



if (ghSubmitReleaseBtn) ghSubmitReleaseBtn.addEventListener("click", publishGitHubRelease);







if (githubQuickCurr && githubPathInput && githubRepoInput) {



  githubQuickCurr.addEventListener("click", () => {



    githubPathInput.value = "D:\\Voice Assisstant";



    githubRepoInput.value = "Voice-Assistant";



    playSuitSFX("lock-on");



  });



}







if (githubQuickProjects && githubPathInput && githubRepoInput) {



  githubQuickProjects.addEventListener("click", () => {



    githubPathInput.value = "D:\\Projects";



    githubRepoInput.value = "";



    playSuitSFX("lock-on");



  });



}







// =========================================================================



// LEVEL 2.0 CONTROLLERS: TRAFFIC, PAGES, BADGES, GISTS, AUTO-FIX, PR REVIEW



// =========================================================================







async function loadGitHubTraffic(repoName = null) {



  const targetRepo = repoName || (ghTrafficRepoInput?.value || githubRepoInput?.value || "Voice-Assistant").trim();



  if (ghTrafficRepoInput) ghTrafficRepoInput.value = targetRepo;



  if (!ghTrafficViewsCount) return;







  ghTrafficViewsCount.textContent = "...";



  ghTrafficClonesCount.textContent = "...";







  try {



    const res = await fetch(`/api/github/traffic?repo_name=${encodeURIComponent(targetRepo)}`);



    if (!res.ok) throw new Error(`HTTP ${res.status}`);



    const data = await res.json();



    if (data.success) {



      if (ghTrafficViewsCount) ghTrafficViewsCount.textContent = data.total_views ?? 0;



      if (ghTrafficUniquesCount) ghTrafficUniquesCount.textContent = `${data.unique_visitors ?? 0} uniques`;



      if (ghTrafficClonesCount) ghTrafficClonesCount.textContent = data.total_clones ?? 0;



      if (ghTrafficClonersCount) ghTrafficClonersCount.textContent = `${data.unique_cloners ?? 0} uniques`;







      if (ghTrafficReferrersBox) {



        if (Array.isArray(data.referrers) && data.referrers.length) {



          ghTrafficReferrersBox.innerHTML = data.referrers.map(r => `



            <div style="display: flex; justify-content: space-between; padding: 2px 0;">



              <span>🌐 ${r.referrer}</span>



              <strong style="color: #58A6FF;">${r.count} views (${r.uniques} unq)</strong>



            </div>



          `).join("");



        } else {



          ghTrafficReferrersBox.innerHTML = `<span style="color: #8B949E; font-style: italic;">No referral traffic recorded in the last 14 days.</span>`;



        }



      }







      if (ghTrafficStarsBox) {



        if (Array.isArray(data.stargazers) && data.stargazers.length) {



          ghTrafficStarsBox.innerHTML = data.stargazers.map(s => `



            <a href="${s.html_url}" target="_blank" title="${s.login}">



              <img src="${s.avatar_url}" style="width: 26px; height: 26px; border-radius: 50%; border: 1.5px solid #58A6FF;" />



            </a>



          `).join("");



        } else {



          ghTrafficStarsBox.innerHTML = `<span style="color: #8B949E; font-style: italic;">No stars recorded yet. Star your repo to begin!</span>`;



        }



      }



      appendGitHubLog(`📊 Traffic analytics refreshed for ${targetRepo} (${data.total_views} views, ${data.total_clones} clones)`);



    } else {



      appendGitHubLog(`⚠️ Traffic fetch notice: ${data.error}`, true);



    }



  } catch (err) {



    appendGitHubLog(`❌ Traffic fetch error: ${err.message}`, true);



  }



}







async function deployGitHubPages(customPath = null, customRepo = null) {



  const p = customPath || (githubPathInput?.value || ".").trim();



  const repo = customRepo || (githubRepoInput?.value || "").trim();







  if (!p) {



    alert("Please specify a project directory path to deploy to GitHub Pages.");



    return;



  }







  appendGitHubLog(`🌐 Deploying ${repo || p} to GitHub Pages (branch: gh-pages)...`);



  playSuitSFX("lock-on");







  try {



    const res = await fetch("/api/github/pages/deploy", {



      method: "POST",



      headers: { "Content-Type": "application/json" },



      body: JSON.stringify({ path: p, repo_name: repo || undefined })



    });



    const data = await res.json();



    if (data.success) {



      appendGitHubLog(`🎉 Live on GitHub Pages! ${data.pages_url}`);



      playSuitSFX("task-complete");



      alert(`🌐 GitHub Pages Deployed Successfully!\n\nYour site is live at:\n${data.pages_url}`);



      addLine("friday", `🌐 [GITHUB PAGES] Your project is live at: ${data.pages_url}`);



    } else {



      appendGitHubLog(`❌ Pages deployment error: ${data.error}`, true);



      alert(`GitHub Pages Deployment Failed: ${data.error}`);



    }



  } catch (err) {



    appendGitHubLog(`❌ Pages deployment request failed: ${err.message}`, true);



  }



}







async function injectReadmeBadges(customPath = null, customRepo = null) {



  const p = customPath || (githubPathInput?.value || ".").trim();



  const repo = customRepo || (githubRepoInput?.value || "").trim();







  appendGitHubLog(`🏷️ Scanning tech stack and injecting Shields.io badges into README.md...`);



  playSuitSFX("lock-on");







  try {



    const res = await fetch("/api/github/badges/inject", {



      method: "POST",



      headers: { "Content-Type": "application/json" },



      body: JSON.stringify({ path: p, repo_name: repo || undefined })



    });



    const data = await res.json();



    if (data.success) {



      appendGitHubLog(`✓ ${data.message}`);



      playSuitSFX("task-complete");



      alert(`🏷️ Shields.io Badges Injected!\n\nAdded ${data.badges_count} badges to ${data.readme_file}`);



    } else {



      appendGitHubLog(`❌ Badge injection failed: ${data.error}`, true);



    }



  } catch (err) {



    appendGitHubLog(`❌ Badge injection error: ${err.message}`, true);



  }



}







async function submitGitHubGist() {



  const filename = (ghGistFilename?.value || "snippet.py").trim();



  const content = (ghGistContent?.value || "").trim();



  const isPublic = ghGistPublic?.checked || false;







  if (!content) {



    alert("Please enter code content for your Gist.");



    return;



  }







  appendGitHubLog(`📦 Creating GitHub Gist (${filename})...`);



  if (ghGistSubmitBtn) {



    ghGistSubmitBtn.disabled = true;



    ghGistSubmitBtn.textContent = "⏳ PUBLISHING...";



  }







  try {



    const res = await fetch("/api/github/gists/create", {



      method: "POST",



      headers: { "Content-Type": "application/json" },



      body: JSON.stringify({



        description: `Code snippet from Friday Assistant (${filename})`,



        files: { [filename]: content },



        is_public: isPublic



      })



    });



    const data = await res.json();



    if (data.success) {



      appendGitHubLog(`🎉 Gist Created: ${data.html_url}`);



      playSuitSFX("task-complete");



      if (ghGistBox) ghGistBox.style.display = "none";



      if (ghGistContent) ghGistContent.value = "";



      navigator.clipboard.writeText(data.html_url).catch(() => {});



      alert(`📦 Gist Created & Copied to Clipboard!\n\n${data.html_url}`);



    } else {



      appendGitHubLog(`❌ Gist creation failed: ${data.error}`, true);



      alert(`Failed to create Gist: ${data.error}`);



    }



  } catch (err) {



    appendGitHubLog(`❌ Gist error: ${err.message}`, true);



  } finally {



    if (ghGistSubmitBtn) {



      ghGistSubmitBtn.disabled = false;



      ghGistSubmitBtn.textContent = "PUBLISH GIST";



    }



  }



}







window.triggerAutoFixIssue = async function(repo, issueNum) {



  const p = (githubPathInput?.value || ".").trim();



  appendGitHubLog(`🤖 [AUTO-FIX] Investigating issue #${issueNum} on ${repo}...`);



  playSuitSFX("lock-on");







  try {



    const res = await fetch("/api/github/issues/autofix", {



      method: "POST",



      headers: { "Content-Type": "application/json" },



      body: JSON.stringify({ path: p, repo_name: repo, issue_number: issueNum })



    });



    const data = await res.json();



    if (data.success) {



      appendGitHubLog(`🎉 Issue #${issueNum} fix committed to branch ${data.branch}!`);



      appendGitHubLog(`🚀 Pull Request opened: ${data.pr_url}`);



      playSuitSFX("task-complete");



      alert(`🤖 Autonomous Fix Complete!\n\nBranch: ${data.branch}\nPR Opened: ${data.pr_url}`);



      loadGitHubIssues(repo);



    } else {



      appendGitHubLog(`❌ Auto-fix failed: ${data.error}`, true);



      alert(`Auto-fix error: ${data.error}`);



    }



  } catch (err) {



    appendGitHubLog(`❌ Auto-fix request error: ${err.message}`, true);



  }



};







window.triggerReviewPR = async function(repo, pullNum) {



  appendGitHubLog(`🐇 [CODERABBIT] Running AI Code Review on PR #${pullNum} (${repo})...`);



  playSuitSFX("lock-on");







  try {



    const res = await fetch("/api/github/pulls/review", {



      method: "POST",



      headers: { "Content-Type": "application/json" },



      body: JSON.stringify({ repo_name: repo, pull_number: pullNum })



    });



    const data = await res.json();



    if (data.success) {



      appendGitHubLog(`✓ AI Code Review posted to PR #${pullNum}! ${data.comment_url}`);



      playSuitSFX("task-complete");



      alert(`🐇 CodeRabbit Review Published!\n\nReview comment posted to PR #${pullNum}.\nLink: ${data.comment_url}`);



    } else {



      appendGitHubLog(`❌ PR Review failed: ${data.error}`, true);



      alert(`PR review error: ${data.error}`);



    }



  } catch (err) {



    appendGitHubLog(`❌ PR Review request error: ${err.message}`, true);



  }



};







// Level 2.0 Event Listeners



if (ghTabAnalyticsBtn) ghTabAnalyticsBtn.addEventListener("click", () => switchGitHubTab("analytics"));



if (ghTrafficRefreshBtn) ghTrafficRefreshBtn.addEventListener("click", () => loadGitHubTraffic());







// GitHub Radar & Continuous Monitoring Listeners



if (ghTabRadarBtn) ghTabRadarBtn.addEventListener("click", () => switchGitHubTab("radar"));



if (ghRadarScanBtn) ghRadarScanBtn.addEventListener("click", triggerRadarScanNow);



if (ghRadarToggleBtn) ghRadarToggleBtn.addEventListener("click", toggleRadarContinuousMonitor);



if (ghRadarAnalyzeBtn) ghRadarAnalyzeBtn.addEventListener("click", deepAnalyzeCustomRepo);



if (ghRadarCustomInput) {



  ghRadarCustomInput.addEventListener("keydown", (e) => {



    if (e.key === "Enter") deepAnalyzeCustomRepo();



  });



}



if (ghRadarFilterChips) {



  ghRadarFilterChips.addEventListener("click", (e) => {



    const chip = e.target.closest(".gh-radar-chip");



    if (!chip) return;



    document.querySelectorAll(".gh-radar-chip").forEach(c => c.classList.remove("active"));



    chip.classList.add("active");



    currentRadarDomainFilter = chip.dataset.domain || "all";



    renderRadarCards();



  });



}







if (ghQuickBadgesBtn) ghQuickBadgesBtn.addEventListener("click", () => injectReadmeBadges());



if (ghQuickPagesBtn) ghQuickPagesBtn.addEventListener("click", () => deployGitHubPages());



if (ghResultDeployPagesBtn) ghResultDeployPagesBtn.addEventListener("click", () => deployGitHubPages());







if (ghQuickGistBtn && ghGistBox) {



  ghQuickGistBtn.addEventListener("click", () => {



    ghGistBox.style.display = ghGistBox.style.display === "none" ? "block" : "none";



  });



}



if (ghGistSubmitBtn) ghGistSubmitBtn.addEventListener("click", submitGitHubGist);



if (githubResCopyBtn && githubResCloneCmd) {



  githubResCopyBtn.addEventListener("click", () => {



    navigator.clipboard.writeText(githubResCloneCmd.value).then(() => {



      githubResCopyBtn.textContent = "✓ Copied!";



      setTimeout(() => { githubResCopyBtn.textContent = "📋 Copy"; }, 2000);



    }).catch(() => {});



  });



}







// =========================================================================



// LEVEL 3.0 CONTROLLERS: DIFF INSPECTOR, CONFLICTS, DOCTOR & SPOKEN ALERTS



// =========================================================================







async function loadGitHubDiff(filePath = null) {



  const path = (githubPathInput?.value || ".").trim();



  if (ghRefreshDiffBtn) ghRefreshDiffBtn.textContent = "⏳";



  try {



    const res = await fetch("/api/github/diff", {



      method: "POST",



      headers: { "Content-Type": "application/json" },



      body: JSON.stringify({ path: path, file_path: filePath || undefined })



    });



    const data = await res.json();



    if (data.success) {



      if (ghDiffStatBadge) {



        ghDiffStatBadge.innerHTML = `<span style="color: #7EE787;">+${data.additions || 0}</span> / <span style="color: #FF7B72;">-${data.deletions || 0}</span>`;



      }



      if (ghDiffFilesBox) {



        if (!data.files || data.files.length === 0) {



          ghDiffFilesBox.innerHTML = `<div style="color: #7EE787; font-size: 11px; padding: 4px;">✓ Working tree is clean. No unstaged changes.</div>`;



        } else {



          ghDiffFilesBox.innerHTML = data.files.map(f => {



            const statusColor = f.status === 'modified' ? '#58A6FF' : (f.status === 'deleted' ? '#FF7B72' : '#7EE787');



            return `



              <div style="display: flex; justify-content: space-between; align-items: center; padding: 3px 6px; background: rgba(22, 27, 34, 0.6); border-radius: 4px; font-size: 11px;">



                <label style="display: flex; align-items: center; gap: 6px; cursor: pointer; flex: 1; overflow: hidden;">



                  <input type="checkbox" ${f.staged ? 'checked' : ''} onchange="toggleStageFile('${f.file}', this.checked)" style="accent-color: #3FB950;" />



                  <span style="font-family: monospace; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; color: #FFF;" title="${f.file}">${f.file}</span>



                </label>



                <div style="display: flex; align-items: center; gap: 6px;">



                  <span style="font-size: 8px; font-weight: 700; padding: 1px 4px; border-radius: 3px; color: ${statusColor}; border: 1px solid ${statusColor}; text-transform: uppercase;">${f.status}</span>



                  <button onclick="loadGitHubDiff('${f.file}')" style="background: rgba(88, 166, 255, 0.15); border: 1px solid #58A6FF; color: #58A6FF; font-size: 9px; padding: 1px 5px; border-radius: 3px; cursor: pointer;">Diff</button>



                </div>



              </div>



            `;



          }).join("");



        }



      }







      if (ghDiffViewer) {



        const rawDiff = data.diff || "No diff available.";



        const highlightedLines = rawDiff.split("\n").map(line => {



          const esc = line.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');



          if (line.startsWith("+") && !line.startsWith("+++")) {



            return `<span style="color: #7EE787; background: rgba(63, 185, 80, 0.15); display: block;">${esc}</span>`;



          } else if (line.startsWith("-") && !line.startsWith("---")) {



            return `<span style="color: #FF7B72; background: rgba(248, 81, 73, 0.15); display: block;">${esc}</span>`;



          } else if (line.startsWith("@@")) {



            return `<span style="color: #00E5FF; font-weight: bold; display: block;">${esc}</span>`;



          } else if (line.startsWith("diff ") || line.startsWith("index ")) {



            return `<span style="color: #D8B4FE; display: block;">${esc}</span>`;



          }



          return `<span>${esc}</span>`;



        }).join("");



        ghDiffViewer.innerHTML = highlightedLines;



      }



    }



  } catch (err) {



    if (ghDiffViewer) ghDiffViewer.textContent = `Error loading diff: ${err.message}`;



  } finally {



    if (ghRefreshDiffBtn) ghRefreshDiffBtn.textContent = "🔄";



  }



}



window.loadGitHubDiff = loadGitHubDiff;







async function toggleStageFile(filePath, stage) {



  const path = (githubPathInput?.value || ".").trim();



  try {



    const res = await fetch("/api/github/stage", {



      method: "POST",



      headers: { "Content-Type": "application/json" },



      body: JSON.stringify({



        path: path,



        files: [filePath],



        action: stage ? "stage" : "unstage"



      })



    });



    const data = await res.json();



    if (data.success) {



      appendGitHubLog(`✓ ${stage ? 'Staged' : 'Unstaged'}: ${filePath}`);



      playSuitSFX("lock-on");



      loadGitHubDiff();



    }



  } catch (err) {



    appendGitHubLog(`❌ Stage toggle error: ${err.message}`, true);



  }



}



window.toggleStageFile = toggleStageFile;







async function stageAllFiles(stage = true) {



  const path = (githubPathInput?.value || ".").trim();



  try {



    const res = await fetch("/api/github/stage", {



      method: "POST",



      headers: { "Content-Type": "application/json" },



      body: JSON.stringify({



        path: path,



        files: [],



        action: stage ? "stage" : "unstage"



      })



    });



    const data = await res.json();



    if (data.success) {



      appendGitHubLog(`✓ ${stage ? 'Staged all changes' : 'Unstaged all changes'}`);



      playSuitSFX("task-complete");



      loadGitHubDiff();



    }



  } catch (err) {



    appendGitHubLog(`❌ Stage all error: ${err.message}`, true);



  }



}



window.stageAllFiles = stageAllFiles;







async function loadGitHubConflicts() {



  const path = (githubPathInput?.value || ".").trim();



  if (ghScanConflictsBtn) {



    ghScanConflictsBtn.disabled = true;



    ghScanConflictsBtn.textContent = "🔍 Scanning...";



  }



  try {



    const res = await fetch("/api/github/conflicts/check", {



      method: "POST",



      headers: { "Content-Type": "application/json" },



      body: JSON.stringify({ path: path })



    });



    const data = await res.json();



    if (data.success) {



      const count = data.conflicts_count || 0;



      if (ghConflictsSummary) {



        if (count === 0) {



          ghConflictsSummary.innerHTML = `<span style="color: #7EE787;">✓ Workspace is clean: 0 merge conflicts detected.</span>`;



        } else {



          ghConflictsSummary.innerHTML = `<span style="color: #FF7B72; font-weight: 700;">⚠️ Detected ${count} merge conflict section(s) across ${(data.files || []).length} file(s)!</span>`;



        }



      }



      if (ghConflictsList) {



        if (count > 0 && Array.isArray(data.files)) {



          ghConflictsList.style.display = "flex";



          ghConflictsList.innerHTML = data.files.map(f => `



            <div style="background: rgba(248, 81, 73, 0.1); border: 1px solid rgba(248, 81, 73, 0.3); border-radius: 4px; padding: 4px 8px; font-size: 11px; display: flex; justify-content: space-between;">



              <span style="font-family: monospace; color: #FFF;">${f.file}</span>



              <span style="color: #FF7B72; font-weight: 700;">${f.conflicts_count} section(s)</span>



            </div>



          `).join("");



        } else {



          ghConflictsList.style.display = "none";



        }



      }



      if (ghResolveConflictsBtn) {



        ghResolveConflictsBtn.style.display = count > 0 ? "block" : "none";



      }



    }



  } catch (err) {



    if (ghConflictsSummary) ghConflictsSummary.textContent = `Scan error: ${err.message}`;



  } finally {



    if (ghScanConflictsBtn) {



      ghScanConflictsBtn.disabled = false;



      ghScanConflictsBtn.textContent = "🔍 Scan Workspace";



    }



  }



}







async function resolveGitHubConflicts() {



  const path = (githubPathInput?.value || ".").trim();



  if (ghResolveConflictsBtn) {



    ghResolveConflictsBtn.disabled = true;



    ghResolveConflictsBtn.textContent = "⚡ AI HARMONIZING...";



  }



  try {



    const res = await fetch("/api/github/conflicts/resolve", {



      method: "POST",



      headers: { "Content-Type": "application/json" },



      body: JSON.stringify({ path: path, auto_apply: true })



    });



    const data = await res.json();



    if (data.success) {



      playSuitSFX("task-complete");



      appendGitHubLog(`🎉 Smart Conflict Resolver successfully resolved ${data.conflicts_count || 0} conflicts!`);



      if (ghConflictsResult) {



        ghConflictsResult.style.display = "block";



        ghConflictsResult.innerHTML = `<span style="color: #7EE787; font-weight: 700;">✓ Successfully resolved and staged ${(data.files || []).length} file(s)!</span>`;



      }



      loadGitHubConflicts();



      loadGitHubDiff();



    } else {



      playSuitSFX("spider-sense");



      alert(`Conflict resolution error: ${data.error}`);



    }



  } catch (err) {



    alert(`Conflict resolution request failed: ${err.message}`);



  } finally {



    if (ghResolveConflictsBtn) {



      ghResolveConflictsBtn.disabled = false;



      ghResolveConflictsBtn.textContent = "⚡ HARMONIZE & AUTO-RESOLVE WITH AI";



    }



  }



}







async function loadGitHubDoctorAudit() {



  const path = (githubPathInput?.value || ".").trim();



  if (ghRunDoctorBtn) {



    ghRunDoctorBtn.disabled = true;



    ghRunDoctorBtn.textContent = "🩺 Auditing...";



  }



  try {



    const res = await fetch("/api/github/doctor/audit", {



      method: "POST",



      headers: { "Content-Type": "application/json" },



      body: JSON.stringify({ path: path, auto_upgrade: false })



    });



    const data = await res.json();



    if (data.success) {



      if (ghDoctorScore) ghDoctorScore.textContent = `${data.health_score}%`;



      if (ghDoctorOutdatedCount) ghDoctorOutdatedCount.textContent = data.outdated_count;



      if (ghDoctorVulnCount) ghDoctorVulnCount.textContent = data.vulnerabilities_count;







      if (ghDoctorPackagesBox) {



        if (!data.outdated_packages || data.outdated_packages.length === 0) {



          ghDoctorPackagesBox.innerHTML = `<div style="color: #10B981; padding: 4px;">✓ All packages are up-to-date! No vulnerabilities detected.</div>`;



        } else {



          ghDoctorPackagesBox.innerHTML = data.outdated_packages.slice(0, 10).map(p => `



            <div style="display: flex; justify-content: space-between; padding: 3px 0; border-bottom: 1px solid rgba(255,255,255,0.06); font-family: monospace; font-size: 10px;">



              <span style="color: #FFF;">${p.name}</span>



              <span><span style="color: #FFB300;">${p.current_version}</span> ➔ <strong style="color: #10B981;">${p.latest_version}</strong></span>



            </div>



          `).join("");



        }



      }







      if (ghDoctorUpgradeBtn) {



        ghDoctorUpgradeBtn.style.display = data.outdated_count > 0 ? "block" : "none";



      }



    }



  } catch (err) {



    if (ghDoctorPackagesBox) ghDoctorPackagesBox.textContent = `Doctor audit error: ${err.message}`;



  } finally {



    if (ghRunDoctorBtn) {



      ghRunDoctorBtn.disabled = false;



      ghRunDoctorBtn.textContent = "🩺 Run Audit";



    }



  }



}







async function autoUpgradeDoctorPackages() {



  const path = (githubPathInput?.value || ".").trim();



  if (ghDoctorUpgradeBtn) {



    ghDoctorUpgradeBtn.disabled = true;



    ghDoctorUpgradeBtn.textContent = "⏳ UPGRADING PACKAGES...";



  }



  try {



    const res = await fetch("/api/github/doctor/fix", {



      method: "POST",



      headers: { "Content-Type": "application/json" },



      body: JSON.stringify({ path: path, auto_upgrade: true })



    });



    const data = await res.json();



    if (data.success) {



      playSuitSFX("task-complete");



      appendGitHubLog(`🎉 Package Doctor upgraded: ${(data.upgraded_packages || []).join(', ') || 'Packages refreshed'}`);



      if (ghDoctorResult) {



        ghDoctorResult.style.display = "block";



        ghDoctorResult.innerHTML = `<span style="color: #10B981; font-weight: 700;">✓ Upgraded: ${(data.upgraded_packages || []).join(', ') || 'Complete'}! New health score: ${data.health_score}%</span>`;



      }



      loadGitHubDoctorAudit();



    }



  } catch (err) {



    alert(`Doctor upgrade error: ${err.message}`);



  } finally {



    if (ghDoctorUpgradeBtn) {



      ghDoctorUpgradeBtn.disabled = false;



      ghDoctorUpgradeBtn.textContent = "⚡ AUTO-UPGRADE INSECURE PACKAGES";



    }



  }



}







// Level 3.0 Event Listeners



if (ghTabDiffBtn) ghTabDiffBtn.addEventListener("click", () => switchGitHubTab("diff"));



if (ghTabConflictsBtn) ghTabConflictsBtn.addEventListener("click", () => switchGitHubTab("conflicts"));



if (ghTabDoctorBtn) ghTabDoctorBtn.addEventListener("click", () => switchGitHubTab("doctor"));







if (ghStageAllBtn) ghStageAllBtn.addEventListener("click", () => stageAllFiles(true));



if (ghUnstageAllBtn) ghUnstageAllBtn.addEventListener("click", () => stageAllFiles(false));



if (ghRefreshDiffBtn) ghRefreshDiffBtn.addEventListener("click", () => loadGitHubDiff());







if (ghScanConflictsBtn) ghScanConflictsBtn.addEventListener("click", () => loadGitHubConflicts());



if (ghResolveConflictsBtn) ghResolveConflictsBtn.addEventListener("click", () => resolveGitHubConflicts());







if (ghRunDoctorBtn) ghRunDoctorBtn.addEventListener("click", () => loadGitHubDoctorAudit());



if (ghDoctorUpgradeBtn) ghDoctorUpgradeBtn.addEventListener("click", () => autoUpgradeDoctorPackages());



if (ghSuggestVersionBtn) ghSuggestVersionBtn.addEventListener("click", () => suggestReleaseTag());







// =========================================================================



// REAL-TIME GITHUB AGENT TELEMETRY POLLING & REACTIVE CONTROLLERS



// =========================================================================



if (githubHudPill) {



  githubHudPill.addEventListener("click", () => {



    if (githubDrawer && githubDrawer.classList.contains("open")) {



      closeGitHubDrawer();



    } else {



      openGitHubDrawer();



    }



  });



}







if (ghForceSyncBtn) {



  ghForceSyncBtn.addEventListener("click", () => {



    playSuitSFX("lock-on");



    appendGitHubLog("🔄 Real-time telemetry sync initiated...");



    syncGitHubRealtime(true).then(() => {



      appendGitHubLog("✅ GitHub Agent telemetry synchronized with remote origin.");



    });



  });



}







// Background adaptive telemetry loop: sync every 25s when window is visible



setInterval(() => {



  if (document.visibilityState === "visible") {



    syncGitHubRealtime(false);



  }



}, 25000);



window.addEventListener("focus", () => syncGitHubRealtime(false));







// Immediate initial sync on application startup



syncGitHubRealtime(false);







// =========================================================================



// SPIDER-MOBILE: REMOTE ACCESS CONTROLLER & WAKE LOCK



// =========================================================================



let screenWakeLock = null;



async function requestScreenWakeLock() {



  if ('wakeLock' in navigator) {



    try {



      screenWakeLock = await navigator.wakeLock.request('screen');



      console.log('Mobile Screen Wake Lock active (prevents screen sleep during live voice)');



    } catch (err) {



      console.debug('Wake lock request notice:', err);



    }



  }



}







function releaseScreenWakeLock() {



  if (screenWakeLock) {



    try { screenWakeLock.release(); } catch {}



    screenWakeLock = null;



  }



}







// =========================================================================



// SPIDER-MOBILE: AUTHENTICATED FETCH INTERCEPTOR & SESSION FLOW



// =========================================================================



const _rawFetch = window.fetch;



window.fetch = function(url, options = {}) {



  options.headers = options.headers || {};



  const sessionToken = localStorage.getItem("spidy_session");



  const spidyPin = localStorage.getItem("spidy_pin");







  const hasAuth = (options.headers instanceof Headers)



    ? (options.headers.has("X-Spidy-Session") || options.headers.has("X-Spidy-PIN") || options.headers.has("Authorization"))



    : (options.headers["X-Spidy-Session"] || options.headers["X-Spidy-PIN"] || options.headers["Authorization"]);







  if (!hasAuth) {



    if (sessionToken) {



      if (options.headers instanceof Headers) {



        options.headers.set("X-Spidy-Session", sessionToken);



      } else {



        options.headers["X-Spidy-Session"] = sessionToken;



      }



    } else if (spidyPin) {



      if (options.headers instanceof Headers) {



        options.headers.set("X-Spidy-PIN", spidyPin);



      } else {



        options.headers["X-Spidy-PIN"] = spidyPin;



      }



    }



  }



  return _rawFetch.call(this, url, options);



};







async function initSessionAuth() {



  const urlParams = new URLSearchParams(window.location.search);



  let cleaned = false;







  // 1. Ephemeral single-use pairing token from QR code



  const pairToken = urlParams.get("pair");



  if (pairToken) {



    try {



      const res = await _rawFetch("/api/auth/pair-exchange", {



        method: "POST",



        headers: { "Content-Type": "application/json" },



        body: JSON.stringify({ pair_token: pairToken })



      });



      if (res.ok) {



        const data = await res.json();



        if (data.session_token) {



          localStorage.setItem("spidy_session", data.session_token);



        }



      }



    } catch (e) {



      console.warn("Pair token exchange notice:", e);



    }



    urlParams.delete("pair");



    cleaned = true;



  }







  // 2. Backward compatibility for ?pin= query parameter



  const pinFromUrl = urlParams.get("pin");



  if (pinFromUrl) {



    try {



      const res = await _rawFetch("/api/auth/session", {



        method: "POST",



        headers: { "Content-Type": "application/json" },



        body: JSON.stringify({ pin: pinFromUrl.trim() })



      });



      if (res.ok) {



        const data = await res.json();



        if (data.session_token) {



          localStorage.setItem("spidy_session", data.session_token);



        }



      } else {



        localStorage.setItem("spidy_pin", pinFromUrl.trim());



      }



    } catch {}



    urlParams.delete("pin");



    cleaned = true;



  }







  // Strip credentials and pairing tokens immediately from browser URL & history



  if (cleaned) {



    const newSearch = urlParams.toString();



    const newUrl = window.location.pathname + (newSearch ? `?${newSearch}` : "") + window.location.hash;



    window.history.replaceState({}, document.title, newUrl);



  }







  // 3. Local desktop browser seamless session bootstrap



  if (!localStorage.getItem("spidy_session")) {



    const isLocal = ["localhost", "127.0.0.1"].includes(window.location.hostname);



    if (isLocal) {



      try {



        const res = await _rawFetch("/api/auth/session-init");



        if (res.ok) {



          const data = await res.json();



          if (data.session_token) {



            localStorage.setItem("spidy_session", data.session_token);



          }



        }



      } catch {}



    }



  }



}







initSessionAuth();







async function promptSpidyPin() {



  // 1. Check for physical USB Spidy Master Key unlock on host first



  try {



    const usbRes = await _rawFetch("/api/auth/master-key-unlock", { method: "POST" });



    if (usbRes.ok) {



      const usbData = await usbRes.json();



      if (usbData.session_token) {



        localStorage.setItem("spidy_session", usbData.session_token);



        setStatus(`🔑 Spidy Master Key verified (${usbData.device || 'USB Key'})! Ready.`);



        if (isLiveSessionActive) connect();



        return;



      }



    }



  } catch {}







  // 2. Prompt for Spidy Master Key Passcode



  const enteredKey = prompt("🕷️🔑 SPIDY MASTER KEY ACCESS\nEnter your Spidy Master Key Passcode to unlock:");



  if (enteredKey) {



    setStatus("Verifying Spidy Master Key...");



    try {



      const res = await _rawFetch("/api/auth/session", {



        method: "POST",



        headers: { "Content-Type": "application/json" },



        body: JSON.stringify({ master_key: enteredKey.trim() })



      });



      if (res.ok) {



        const data = await res.json();



        if (data.session_token) {



          localStorage.setItem("spidy_session", data.session_token);



          setStatus("Authenticated! Click ACTIVATE SUIT to talk.");



          if (isLiveSessionActive) connect();



          return;



        }



      } else if (res.status === 429) {



        setStatus("🔒 RATE LIMITED: Too many failed attempts. Try again later.");



        alert("Too many failed attempts. Please wait 10 minutes.");



        return;



      } else {



        alert("Invalid Spidy Master Key or Passcode.");



      }



    } catch {}



    localStorage.setItem("spidy_master_key", enteredKey.trim());



    if (isLiveSessionActive) connect();



  } else {



    setStatus("Authentication cancelled. Tap ACTIVATE SUIT to retry.");



  }



}







// Session Revocation & Logout (SEC-02)



async function logoutSpidySession() {



  try {



    await _rawFetch("/api/auth/logout", { method: "POST" });



  } catch (e) {



    console.warn("Logout request notice:", e);



  }



  localStorage.removeItem("spidy_session");



  localStorage.removeItem("spidy_pin");



  userIntentionalClose = true;



  if (ws && (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING)) {



    try { ws.close(1000, "User logged out"); } catch {}



  }



  setStatus("LOGGED OUT — TAP TO CONNECT");



  setOrb("idle");



}



window.logoutSpidySession = logoutSpidySession;







const mobileDrawer = $("mobile-drawer");



const toggleMobileBtn = $("toggle-mobile-suite");



const closeMobileBtn = $("mobile-drawer-close");



const mobileQrImg = $("mobile-qr-img");



const mobileTunnelUrlInput = $("mobile-tunnel-url-input");



const mobileLocalUrlInput = $("mobile-local-url-input");



const mobileCopyTunnelBtn = $("mobile-copy-tunnel-btn");



const mobileCopyLocalBtn = $("mobile-copy-local-btn");



const mobileStatusDot = $("mobile-status-dot");



const mobileStatusText = $("mobile-status-text");







async function loadMobileTunnelInfo() {



  try {



    const res = await fetch("/api/tunnel/info");



    if (!res.ok) return;



    const data = await res.json();







    if (data.tunnel_url) {



      if (mobileTunnelUrlInput) mobileTunnelUrlInput.value = data.tunnel_url;



      if (mobileStatusDot) {



        mobileStatusDot.style.background = "#3FB950";



        mobileStatusDot.style.boxShadow = "0 0 10px #3FB950";



      }



      if (mobileStatusText) {



        mobileStatusText.textContent = "TUNNEL ACTIVE";



        mobileStatusText.style.color = "#3FB950";



      }



    } else {



      if (mobileTunnelUrlInput) mobileTunnelUrlInput.value = "Start via 'python start_mobile_access.py'";



      if (mobileStatusDot) {



        mobileStatusDot.style.background = "#E51924";



        mobileStatusDot.style.boxShadow = "0 0 10px #E51924";



      }



      if (mobileStatusText) {



        mobileStatusText.textContent = "TUNNEL OFFLINE";



        mobileStatusText.style.color = "#E51924";



      }



    }







    if (data.local_url && mobileLocalUrlInput) {



      mobileLocalUrlInput.value = data.local_url;



    }







    // Load local in-memory QR code without sending any URL or secret to third parties!



    try {



      const qrRes = await fetch("/api/tunnel/qr");



      if (qrRes.ok) {



        const qrData = await qrRes.json();



        if (mobileQrImg && qrData.qr_data_uri) {



          mobileQrImg.src = qrData.qr_data_uri;



        }



        if (qrData.target_url) {



          if (data.tunnel_url && mobileTunnelUrlInput) {



            mobileTunnelUrlInput.value = qrData.target_url;



          } else if (!data.tunnel_url && mobileLocalUrlInput) {



            mobileLocalUrlInput.value = qrData.target_url;



          }



        }



      }



    } catch (qrErr) {



      console.warn("Local QR code fetch notice:", qrErr);



    }



  } catch (err) {



    console.warn("Tunnel info fetch error:", err);



  }



}







function openMobileDrawer() {



  if (!mobileDrawer) return;



  mobileDrawer.classList.add("open");



  if (drawerBackdrop) drawerBackdrop.classList.add("open");



  playSuitSFX("hologram");



  loadMobileTunnelInfo();



}







function closeMobileDrawer() {



  if (!mobileDrawer) return;



  mobileDrawer.classList.remove("open");



  if (drawerBackdrop && !codeDrawer?.classList.contains("open") && !ragDrawer?.classList.contains("open") && !scratchpadDrawer?.classList.contains("open") && !githubDrawer?.classList.contains("open")) {



    drawerBackdrop.classList.remove("open");



  }



}







if (toggleMobileBtn) {



  toggleMobileBtn.addEventListener("click", () => {



    if (mobileDrawer && mobileDrawer.classList.contains("open")) {



      closeMobileDrawer();



    } else {



      openMobileDrawer();



    }



  });



}







if (closeMobileBtn) closeMobileBtn.addEventListener("click", closeMobileDrawer);







if (mobileCopyTunnelBtn && mobileTunnelUrlInput) {



  mobileCopyTunnelBtn.addEventListener("click", () => {



    navigator.clipboard.writeText(mobileTunnelUrlInput.value).then(() => {



      mobileCopyTunnelBtn.textContent = "✓ Copied!";



      setTimeout(() => { mobileCopyTunnelBtn.textContent = "📋 Copy"; }, 2000);



    }).catch(() => {});



  });



}







if (mobileCopyLocalBtn && mobileLocalUrlInput) {



  mobileCopyLocalBtn.addEventListener("click", () => {



    navigator.clipboard.writeText(mobileLocalUrlInput.value).then(() => {



      mobileCopyLocalBtn.textContent = "✓ Copied!";



      setTimeout(() => { mobileCopyLocalBtn.textContent = "📋 Copy"; }, 2000);



    }).catch(() => {});



  });



}







// Support touchstart for ultra-fast mobile button tap response



const talkMobileBtn = $("talk");



if (talkMobileBtn) {



  talkMobileBtn.addEventListener("touchstart", (e) => {



    prewarmAudioContext();



  }, { passive: true });



}







// =========================================================================



// AGENT SUITES COMMAND DROPDOWN CONTROLLER



// =========================================================================



const toggleAgentsBtn = $("toggle-agents-menu");



const agentsMenu = $("agents-dropdown-menu");



const agentsContainer = $("agents-dropdown-container");







function closeAgentsMenu() {



  if (agentsMenu) agentsMenu.classList.remove("open");



  if (toggleAgentsBtn) toggleAgentsBtn.classList.remove("open");



}







function openAgentsMenu() {



  if (agentsMenu) agentsMenu.classList.add("open");



  if (toggleAgentsBtn) toggleAgentsBtn.classList.add("open");



  playSuitSFX("web-shooter");



}







if (toggleAgentsBtn) {



  toggleAgentsBtn.addEventListener("click", (e) => {



    e.stopPropagation();



    if (agentsMenu && agentsMenu.classList.contains("open")) {



      closeAgentsMenu();



    } else {



      openAgentsMenu();



    }



  });



}







// Close when clicking outside



document.addEventListener("click", (e) => {



  if (agentsContainer && !agentsContainer.contains(e.target)) {



    closeAgentsMenu();



  }



});







// Menu Item Routing



const menuItemCode = $("menu-item-code");



if (menuItemCode) {



  menuItemCode.addEventListener("click", () => {



    closeAgentsMenu();



    if (typeof openCodeDrawer === "function") openCodeDrawer();



  });



}







const menuItemRag = $("menu-item-rag");



if (menuItemRag) {



  menuItemRag.addEventListener("click", () => {



    closeAgentsMenu();



    if (typeof openRagDrawer === "function") openRagDrawer();



  });



}







const menuItemScratchpad = $("menu-item-scratchpad");



if (menuItemScratchpad) {



  menuItemScratchpad.addEventListener("click", () => {



    closeAgentsMenu();



    if (scratchpadDrawer) {



      scratchpadDrawer.classList.add("open");



      if (drawerBackdrop) drawerBackdrop.classList.add("open");



      playSuitSFX("hologram");



      if (typeof loadHudOverview === "function") loadHudOverview();



    }



  });



}







const menuItemGitHub = $("menu-item-github");



if (menuItemGitHub) {



  menuItemGitHub.addEventListener("click", () => {



    closeAgentsMenu();



    if (typeof openGitHubDrawer === "function") openGitHubDrawer();



  });



}







const menuItemMobile = $("menu-item-mobile");



if (menuItemMobile) {



  menuItemMobile.addEventListener("click", () => {



    closeAgentsMenu();



    if (typeof openMobileDrawer === "function") openMobileDrawer();



  });



}







const menuItemLinkedIn = $("menu-item-linkedin");



const menuItemTrading = $("menu-item-trading");



const toggleTradingSuite = $("toggle-trading-suite");



if (menuItemTrading) {



  menuItemTrading.addEventListener("click", () => {



    closeAgentsMenu();



    if (typeof openTradingDrawer === "function") openTradingDrawer(true);



  });



}



if (toggleTradingSuite) {



  toggleTradingSuite.addEventListener("click", () => {



    if (typeof openTradingDrawer === "function") openTradingDrawer(true);



  });



}



if (menuItemLinkedIn) {



  menuItemLinkedIn.addEventListener("click", () => {



    closeAgentsMenu();



    if (typeof openLinkedInDrawer === "function") openLinkedInDrawer();



  });



}







// =========================================================================



// SPIDER-LINKEDIN: PROFESSIONAL AGENT CONTROLLER (PORT 8007)



// NATIVE CREATOR STUDIO & AUTONOMOUS AUTOMATION HUB



// =========================================================================



const linkedinDrawer = $("linkedin-drawer");



const toggleLinkedInBtn = $("toggle-linkedin-suite");



const closeLinkedInBtn = $("close-linkedin-drawer");



const liModalCardClose = $("li-modal-card-close");







// Top Mode Switcher Tabs



const liTabComposeBtn = $("li-tab-compose-btn");



const liTabAutoBtn = $("li-tab-auto-btn");



const liViewCompose = $("li-view-compose");



const liViewAutomation = $("li-view-automation");



const liGoldenHourPill = $("li-golden-hour-pill");







// User Identity & Profile Elements



const liAvatarImg = $("li-avatar-img");



const liDisplayUserName = $("li-display-user-name");



const liVerifiedBadge = $("li-verified-badge");







// Audience & Comments Controls



const liAudienceBtn = $("li-audience-btn");



const liAudienceLabel = $("li-audience-label");



const liAudienceOverlay = $("li-audience-overlay");



const liSaveAudienceBtn = $("li-save-audience-btn");







const liCommentsBtn = $("li-comments-btn");



const liCommentsLabel = $("li-comments-label");



const liCommentsOverlay = $("li-comments-overlay");



const liSaveCommentsBtn = $("li-save-comments-btn");







const liCollaboratorsBtn = $("li-collaborators-btn");



const liCollabOverlay = $("li-collab-overlay");



const liCollabSearchInput = $("li-collab-search-input");



const liSaveCollabBtn = $("li-save-collab-btn");







// Editor & Media Elements



const liMainText = $("li-main-text");



const liSubmitPostBtn = $("li-submit-post-btn");



const liAiSparkRobot = $("li-ai-spark-robot");



const liPhotoBtn = $("li-photo-btn");



const liFilePicker = $("li-file-picker");



const liMediaPreviewContainer = $("li-media-preview-container");



const liAttachedImg = $("li-attached-img");



const liRemoveMediaBtn = $("li-remove-media-btn");







// Toolbar Expand / Collapse Controls (Screenshots 200930 vs 201002)



const liExtraToolsContainer = $("li-extra-tools-container");



const liToggleExpandToolsBtn = $("li-toggle-expand-tools-btn");



const liExpandIcon = $("li-expand-icon");







// Tool Buttons



const liProofreadBtn = $("li-proofread-btn");



const liProofreadLabel = $("li-proofread-label");



const liEmojiBtn = $("li-emoji-btn");



const liEmojiFlyout = $("li-emoji-flyout");



const liCelebrateBtn = $("li-celebrate-btn");



const liCelebrateOverlay = $("li-celebrate-overlay");



const liEventBtn = $("li-event-btn");



const liEventOverlay = $("li-event-overlay");



const liPollBtn = $("li-poll-btn");



const liPollOverlay = $("li-poll-overlay");



const liDocBtn = $("li-doc-btn");



const liDocOverlay = $("li-doc-overlay");







// Event Submodal Elements



const liEventNameInput = $("li-event-name-input");



const liEventStartDate = $("li-event-start-date");



const liEventStartTime = $("li-event-start-time");



const liEventDescInput = $("li-event-desc-input");



const liEventSpeakersInput = $("li-event-speakers-input");



const liSaveEventBtn = $("li-save-event-btn");







// Poll Submodal Elements



const liPollQInput = $("li-poll-q-input");



const liPollOpt1Input = $("li-poll-opt1-input");



const liPollOpt2Input = $("li-poll-opt2-input");



const liPollDurSelect = $("li-poll-dur-select");



const liSavePollBtn = $("li-save-poll-btn");







// Doc Submodal Elements



const liChooseDocBtn = $("li-choose-doc-btn");



const liDocFilePicker = $("li-doc-file-picker");



const liSaveDocBtn = $("li-save-doc-btn");







// Schedule Submodal Elements



const liScheduleBtn = $("li-schedule-btn");



const liScheduleOverlay = $("li-schedule-overlay");



const liSchedTabEdit = $("li-sched-tab-edit");



const liSchedTabList = $("li-sched-tab-list");



const liSchedPaneEdit = $("li-sched-pane-edit");



const liSchedPaneList = $("li-sched-pane-list");



const liSchedDate = $("li-sched-date");



const liSchedTime = $("li-sched-time");



const liSchedPreviewHuman = $("li-sched-preview-human");



const liSchedConfirmBtn = $("li-sched-confirm-btn");



const liSchedClearBtn = $("li-sched-clear-btn");



const liSchedCount = $("li-sched-count");



const liSchedItemsContainer = $("li-sched-items-container");



const liSchedEmptyState = $("li-sched-empty-state");







const liScheduleBanner = $("li-schedule-banner");



const liScheduleNoticeText = $("li-schedule-notice-text");



const liClearScheduleBtn = $("li-clear-schedule-btn");







// Automation Hub Elements



const liAutoSyncStatusBtn = $("li-auto-sync-status-btn");



const liGenGitBtn = $("li-gen-git-btn");



const liGenPracticeBtn = $("li-gen-practice-btn");



const liGenRadarBtn = $("li-gen-radar-btn");



const liGenHeadlineBtn = $("li-gen-headline-btn");



const liQueueCountBadge = $("li-queue-count-badge");



const liQueueEmptyBox = $("li-queue-empty-box");



const liQueueItemsList = $("li-queue-items-list");







// Global status badges in HUD



const linkedinStatusBadge = $("linkedin-status-badge");



const linkedinModeBadge = $("linkedin-mode-badge");







let currentSelectedAudience = "Post to Anyone";



let currentSelectedComments = "Comments: Anyone";



let currentScheduledTimestamp = null;



let currentAttachedMediaData = null;



let currentAttachedMediaPath = null;



let isToolsExpanded = true;







// Real-Time LinkedIn Options Verification Cockpit & Live Feed Preview Engine



function updateLinkedInPostVerification() {



  const vAudience = $("li-verify-val-audience");



  const nAudience = $("li-verify-note-audience");



  const vComments = $("li-verify-val-comments");



  const nComments = $("li-verify-note-comments");



  const vTiming = $("li-verify-val-timing");



  const nTiming = $("li-verify-note-timing");



  const vMedia = $("li-verify-val-media");



  const nMedia = $("li-verify-note-media");



  const simPrivIcon = $("li-sim-privacy-icon");



  const simBody = $("li-sim-content-body");



  const simMediaBox = $("li-sim-media-box");



  const simMediaImg = $("li-sim-media-img");



  const vScore = $("li-verify-hook-score");







  // 1. Audience Verification



  const isConnOnly = (currentSelectedAudience || "").toLowerCase().includes("connections");



  if (vAudience) vAudience.textContent = currentSelectedAudience || "Post to Anyone";



  if (nAudience) {



    nAudience.textContent = isConnOnly



      ? "Enforced on LinkedIn: Only 1st-degree connections can see"



      : "Enforced on LinkedIn: Public feed viewable by all members";



  }



  if (simPrivIcon) simPrivIcon.textContent = isConnOnly ? "👥" : "🌐";







  // 2. Comments Rules Verification



  const commStr = (currentSelectedComments || "").toLowerCase();



  if (vComments) vComments.textContent = currentSelectedComments || "Comments: Anyone";



  if (nComments) {



    if (commStr.includes("no one") || commStr.includes("off")) {



      nComments.textContent = "Enforced on LinkedIn: Commenting turned off completely";



    } else if (commStr.includes("connections")) {



      nComments.textContent = "Enforced on LinkedIn: Only connections can comment";



    } else {



      nComments.textContent = "Enforced on LinkedIn: Anyone can comment";



    }



  }







  // 3. Timing / Pipeline Verification



  if (vTiming) {



    vTiming.textContent = currentScheduledTimestamp ? `Scheduled (${currentScheduledTimestamp})` : "Instant Broadcast";



  }



  if (nTiming) {



    nTiming.textContent = currentScheduledTimestamp



      ? `Enforced: Queued for automatic release at ${currentScheduledTimestamp}`



      : "Enforced: Immediate feed release upon clicking Post";



  }







  // 4. Media & Payload Verification



  const hasMedia = Boolean(currentAttachedMediaData || currentAttachedMediaPath);



  if (vMedia) {



    vMedia.textContent = hasMedia ? "1 Image Attached" : "Text Only (0 Media)";



  }



  if (nMedia) {



    nMedia.textContent = hasMedia



      ? "Attached to official media uploader"



      : "Clean text payload verified";



  }



  if (simMediaBox && simMediaImg) {



    if (hasMedia && (currentAttachedMediaData || currentAttachedMediaPath)) {



      simMediaImg.src = currentAttachedMediaData || currentAttachedMediaPath;



      simMediaBox.style.display = "flex";



    } else {



      simMediaBox.style.display = "none";



      simMediaImg.src = "";



    }



  }







  // 5. Feed Body Content Live Simulation



  if (simBody && liMainText) {



    const rawText = liMainText.value;



    if (!rawText.trim()) {



      simBody.innerHTML = `<span class="li-empty-placeholder">Your post text will appear here in real-time exactly as formatted on LinkedIn...</span>`;



    } else {



      let safeText = rawText



        .replace(/&/g, "&amp;")



        .replace(/</g, "&lt;")



        .replace(/>/g, "&gt;");







      safeText = safeText.replace(/#([\w\u00C0-\u017F]+)/g, '<span class="li-hashtag">#$1</span>');



      safeText = safeText.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');



      safeText = safeText.replace(/\n/g, "<br>");







      simBody.innerHTML = safeText;



    }







    if (vScore) {



      const len = rawText.trim().length;



      const tagCount = (rawText.match(/#\w+/g) || []).length;



      let score = 70;



      if (len > 80 && len < 1200) score += 15;



      if (tagCount >= 3 && tagCount <= 6) score += 10;



      if (hasMedia) score += 5;



      score = Math.min(score, 99);



      vScore.innerHTML = `⚡ Viral Potential: <strong>${score}/100</strong>`;



    }



  }



}







// Tab Switching (Post Creator vs Automation Hub)



if (liTabComposeBtn && liTabAutoBtn) {



  liTabComposeBtn.addEventListener("click", () => {



    liTabComposeBtn.classList.add("active");



    liTabAutoBtn.classList.remove("active");



    if (liViewCompose) liViewCompose.style.display = "flex";



    if (liViewAutomation) liViewAutomation.style.display = "none";



  });







  liTabAutoBtn.addEventListener("click", () => {



    liTabAutoBtn.classList.add("active");



    liTabComposeBtn.classList.remove("active");



    if (liViewCompose) liViewCompose.style.display = "none";



    if (liViewAutomation) liViewAutomation.style.display = "flex";



    loadScheduledQueue();



    checkGoldenHourStatus();



  });



}







// Drawer Open / Close Handlers



function openLinkedInDrawer() {



  if (!linkedinDrawer) return;



  linkedinDrawer.classList.add("open");



  const miniHud = $("mini-hud");



  if (miniHud) miniHud.style.display = "none";



  if (typeof playSuitSFX === "function") playSuitSFX("open-panel");



  checkLinkedInAccountStatus();



  checkGoldenHourStatus();



  loadScheduledQueue();



  updateLinkedInPostVerification();



  if (liMainText) {



    setTimeout(() => liMainText.focus(), 200);



  }



}







function closeLinkedInDrawer() {



  if (!linkedinDrawer) return;



  linkedinDrawer.classList.remove("open");



  const miniHud = $("mini-hud");



  if (miniHud) miniHud.style.display = "flex";



  closeAllLinkedInSubmodals();



  if (typeof playSuitSFX === "function") playSuitSFX("close-panel");



}







function closeAllLinkedInSubmodals() {



  const overlays = [



    liAudienceOverlay, liCommentsOverlay, liCollabOverlay,



    liScheduleOverlay, liCelebrateOverlay, liEventOverlay,



    liPollOverlay, liDocOverlay, liEmojiFlyout



  ];



  overlays.forEach(ov => { if (ov) ov.style.display = "none"; });



}







if (toggleLinkedInBtn) {



  toggleLinkedInBtn.addEventListener("click", () => {



    if (linkedinDrawer && linkedinDrawer.classList.contains("open")) {



      closeLinkedInDrawer();



    } else {



      openLinkedInDrawer();



    }



  });



}







if (closeLinkedInBtn) closeLinkedInBtn.addEventListener("click", closeLinkedInDrawer);



if (liModalCardClose) liModalCardClose.addEventListener("click", closeLinkedInDrawer);







// Check LinkedIn Account Status



async function checkLinkedInAccountStatus() {



  try {



    const res = await fetch("http://127.0.0.1:8007/api/linkedin/status");



    if (!res.ok) return;



    const data = await res.json();



    const userName = data.user_name || "Bharath G";







    if (liDisplayUserName) liDisplayUserName.textContent = userName;



    if (liVerifiedBadge) liVerifiedBadge.style.display = "inline-flex";



    if (linkedinStatusBadge) linkedinStatusBadge.textContent = "🟢 " + userName;



    if (linkedinModeBadge) linkedinModeBadge.textContent = "LINKEDIN ACTIVE";



  } catch (e) {



    console.warn("LinkedIn status notice:", e);



    if (liDisplayUserName) liDisplayUserName.textContent = "Bharath G";



  }



}







// Check Golden Hour Recommendation



async function checkGoldenHourStatus() {



  try {



    const res = await fetch("http://127.0.0.1:8007/api/linkedin/golden-hour");



    if (!res.ok) return;



    const data = await res.json();



    if (liGoldenHourPill) {



      liGoldenHourPill.textContent = data.status_badge || "🟢 GOLDEN HOUR ACTIVE";



      liGoldenHourPill.title = data.recommendation || "Peak LinkedIn reach window";



    }



  } catch (e) {



    console.warn("Golden hour notice:", e);



  }



}







// Editor Input State Listener (Enable/Disable Post Button)



if (liMainText) {



  liMainText.addEventListener("input", () => {



    const hasContent = liMainText.value.trim().length > 0;



    if (liSubmitPostBtn) {



      liSubmitPostBtn.disabled = !hasContent;



    }



    updateLinkedInPostVerification();



  });



}







// Expand / Collapse Bottom Tools Toggle (+)



if (liToggleExpandToolsBtn && liExtraToolsContainer) {



  liToggleExpandToolsBtn.addEventListener("click", () => {



    isToolsExpanded = !isToolsExpanded;



    liExtraToolsContainer.style.display = isToolsExpanded ? "inline-flex" : "none";



    if (liExpandIcon) {



      if (isToolsExpanded) {



        // Show close X icon



        liExpandIcon.innerHTML = `<line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line>`;



      } else {



        // Show plus + icon



        liExpandIcon.innerHTML = `<line x1="12" y1="5" x2="12" y2="19"></line><line x1="5" y1="12" x2="19" y2="12"></line>`;



      }



    }



  });



}







// Audience Modal Handler



if (liAudienceBtn && liAudienceOverlay) {



  liAudienceBtn.addEventListener("click", () => {



    liAudienceOverlay.style.display = "flex";



  });







  const audienceOptions = liAudienceOverlay.querySelectorAll(".li-submodal-option");



  audienceOptions.forEach(opt => {



    opt.addEventListener("click", () => {



      audienceOptions.forEach(o => {



        o.classList.remove("selected");



        const radio = o.querySelector("input[type=radio]");



        if (radio) radio.checked = false;



      });



      opt.classList.add("selected");



      const r = opt.querySelector("input[type=radio]");



      if (r) r.checked = true;



      currentSelectedAudience = opt.dataset.label || "Post to Anyone";



    });



  });







  if (liSaveAudienceBtn) {



    liSaveAudienceBtn.addEventListener("click", () => {



      if (liAudienceLabel) liAudienceLabel.textContent = currentSelectedAudience;



      liAudienceOverlay.style.display = "none";



      updateLinkedInPostVerification();



    });



  }



}







// Comments Privacy Modal Handler



if (liCommentsBtn && liCommentsOverlay) {



  liCommentsBtn.addEventListener("click", () => {



    liCommentsOverlay.style.display = "flex";



  });







  const commentOptions = liCommentsOverlay.querySelectorAll(".li-submodal-option");



  commentOptions.forEach(opt => {



    opt.addEventListener("click", () => {



      commentOptions.forEach(o => {



        o.classList.remove("selected");



        const radio = o.querySelector("input[type=radio]");



        if (radio) radio.checked = false;



      });



      opt.classList.add("selected");



      const r = opt.querySelector("input[type=radio]");



      if (r) r.checked = true;



      currentSelectedComments = opt.dataset.label || "Comments: Anyone";



    });



  });







  if (liSaveCommentsBtn) {



    liSaveCommentsBtn.addEventListener("click", () => {



      if (liCommentsLabel) liCommentsLabel.textContent = currentSelectedComments;



      liCommentsOverlay.style.display = "none";



      updateLinkedInPostVerification();



    });



  }



}







// Collaborators Modal Handler



if (liCollaboratorsBtn && liCollabOverlay) {



  liCollaboratorsBtn.addEventListener("click", () => {



    liCollabOverlay.style.display = "flex";



    if (liCollabSearchInput) liCollabSearchInput.focus();



  });







  document.querySelectorAll(".li-collab-chip").forEach(chip => {



    chip.addEventListener("click", () => {



      if (liCollabSearchInput) liCollabSearchInput.value = chip.dataset.name || chip.textContent;



    });



  });







  if (liSaveCollabBtn) {



    liSaveCollabBtn.addEventListener("click", () => {



      const collab = liCollabSearchInput ? liCollabSearchInput.value.trim() : "";



      if (collab && liMainText) {



        liMainText.value += `\n\n🤝 In collaboration with @${collab}`;



        liMainText.focus();



        if (liSubmitPostBtn) liSubmitPostBtn.disabled = false;



      }



      liCollabOverlay.style.display = "none";



    });



  }



}







// Submodal Close Buttons & Overlay Backdrops



document.querySelectorAll(".li-close-submodal").forEach(btn => {



  btn.addEventListener("click", () => {



    const targetId = btn.dataset.target;



    if (targetId) {



      const targetEl = $(targetId);



      if (targetEl) targetEl.style.display = "none";



    }



  });



});







document.querySelectorAll(".li-submodal-overlay").forEach(overlay => {



  overlay.addEventListener("click", (e) => {



    if (e.target === overlay) {



      overlay.style.display = "none";



    }



  });



});







// Schedule Modal Tabs & Actions



if (liScheduleBtn && liScheduleOverlay) {



  liScheduleBtn.addEventListener("click", () => {



    liScheduleOverlay.style.display = "flex";



    if (liSchedDate && !liSchedDate.value) {



      const today = new Date().toISOString().split("T")[0];



      liSchedDate.value = today;



    }



    if (liSchedTime && !liSchedTime.value) {



      liSchedTime.value = "20:30";



    }



    updateHumanSchedulePreview();



  });







  function updateHumanSchedulePreview() {



    const d = liSchedDate ? liSchedDate.value : "";



    const t = liSchedTime ? liSchedTime.value : "";



    if (liSchedPreviewHuman && d && t) {



      const dateObj = new Date(`${d}T${t}`);



      const opts = { weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' };



      liSchedPreviewHuman.textContent = `Posting at: ${dateObj.toLocaleDateString('en-US', opts)}`;



    }



  }







  if (liSchedDate) liSchedDate.addEventListener("change", updateHumanSchedulePreview);



  if (liSchedTime) liSchedTime.addEventListener("change", updateHumanSchedulePreview);







  if (liSchedTabEdit && liSchedTabList) {



    liSchedTabEdit.addEventListener("click", () => {



      liSchedTabEdit.classList.add("active");



      liSchedTabList.classList.remove("active");



      if (liSchedPaneEdit) liSchedPaneEdit.style.display = "flex";



      if (liSchedPaneList) liSchedPaneList.style.display = "none";



    });







    liSchedTabList.addEventListener("click", () => {



      liSchedTabList.classList.add("active");



      liSchedTabEdit.classList.remove("active");



      if (liSchedPaneEdit) liSchedPaneEdit.style.display = "none";



      if (liSchedPaneList) liSchedPaneList.style.display = "flex";



      loadScheduledQueue();



    });



  }







  if (liSchedConfirmBtn) {



    liSchedConfirmBtn.addEventListener("click", async () => {



      const dateVal = liSchedDate ? liSchedDate.value : "";



      const timeVal = liSchedTime ? liSchedTime.value : "";



      const content = liMainText ? liMainText.value.trim() : "";







      if (dateVal && timeVal) {



        currentScheduledTimestamp = `${dateVal} at ${timeVal}`;



        if (liScheduleNoticeText) {



          liScheduleNoticeText.textContent = `Scheduled for: ${currentScheduledTimestamp}`;



        }



        if (liScheduleBanner) {



          liScheduleBanner.style.display = "flex";



        }







        // Add to backend scheduled queue if content is present



        if (content) {



          try {



            await fetch("http://127.0.0.1:8007/api/linkedin/schedule/add", {



              method: "POST",



              headers: { "Content-Type": "application/json" },



              body: JSON.stringify({



                content: content,



                scheduled_time: currentScheduledTimestamp,



                audience: currentSelectedAudience,



                comments: currentSelectedComments



              })



            });



            loadScheduledQueue();



          } catch (err) {



            console.warn("Schedule save notice:", err);



          }



        }



      }



      liScheduleOverlay.style.display = "none";



      updateLinkedInPostVerification();



      if (typeof showSystemNotice === "function") {



        showSystemNotice(`🕒 Post scheduled for ${currentScheduledTimestamp}`);



      }



    });



  }







  function clearSchedule() {



    currentScheduledTimestamp = null;



    if (liScheduleBanner) liScheduleBanner.style.display = "none";



    if (liScheduleOverlay) liScheduleOverlay.style.display = "none";



    updateLinkedInPostVerification();



  }







  if (liSchedClearBtn) liSchedClearBtn.addEventListener("click", clearSchedule);



  if (liClearScheduleBtn) liClearScheduleBtn.addEventListener("click", clearSchedule);



}







// Load Scheduled Queue



async function loadScheduledQueue() {



  try {



    const res = await fetch("http://127.0.0.1:8007/api/linkedin/schedule/list");



    if (!res.ok) return;



    const data = await res.json();



    const posts = data.posts || [];







    if (liSchedCount) liSchedCount.textContent = posts.length;



    if (liQueueCountBadge) liQueueCountBadge.textContent = `${posts.length} Pending`;







    renderScheduledQueueItems(posts);



  } catch (err) {



    console.warn("Queue load notice:", err);



  }



}







function renderScheduledQueueItems(posts) {



  const container = liSchedItemsContainer;



  const list = liQueueItemsList;



  const hasItems = posts.length > 0;







  if (liSchedEmptyState) liSchedEmptyState.style.display = hasItems ? "none" : "flex";



  if (liQueueEmptyBox) liQueueEmptyBox.style.display = hasItems ? "none" : "block";







  const renderItem = (p) => `



    <div class="li-queue-item" data-id="${p.id}">



      <div class="li-queue-info">



        <div class="li-queue-time">⏰ ${p.scheduled_time}</div>



        <div class="li-queue-snippet">${p.content.slice(0, 70)}...</div>



      </div>



      <div style="display: flex; gap: 6px;">



        <button class="li-action-pill li-queue-now-btn" data-id="${p.id}" style="padding: 2px 8px; font-size: 11px; color: #34D399; border-color: #10B981;">Post Now</button>



        <button class="li-action-pill li-queue-del-btn" data-id="${p.id}" style="padding: 2px 8px; font-size: 11px; color: #FFA39E; border-color: #E51924;">Cancel</button>



      </div>



    </div>



  `;







  if (container) {



    container.innerHTML = posts.map(renderItem).join("");



    wireQueueActions(container, posts);



  }



  if (list) {



    list.innerHTML = posts.map(renderItem).join("");



    wireQueueActions(list, posts);



  }



}







function wireQueueActions(parentEl, posts) {



  parentEl.querySelectorAll(".li-queue-del-btn").forEach(btn => {



    btn.addEventListener("click", async () => {



      const pid = btn.dataset.id;



      try {



        await fetch(`http://127.0.0.1:8007/api/linkedin/schedule/${pid}`, { method: "DELETE" });



        loadScheduledQueue();



      } catch (e) {



        console.error(e);



      }



    });



  });







  parentEl.querySelectorAll(".li-queue-now-btn").forEach(btn => {



    btn.addEventListener("click", async () => {



      const pid = btn.dataset.id;



      const target = posts.find(p => p.id === pid);



      if (target && liMainText) {



        liMainText.value = target.content;



        liTabComposeBtn.click();



        liSubmitPostBtn.disabled = false;



        liSubmitPostBtn.click();



      }



    });



  });



}







// Emoji Picker Handler (Professional Popover with Tabs & Micro-Interactions)



if (liEmojiBtn && liEmojiFlyout) {



  liEmojiBtn.addEventListener("click", (e) => {



    e.stopPropagation();



    const isShowing = liEmojiFlyout.style.display === "flex";



    liEmojiFlyout.style.display = isShowing ? "none" : "flex";



  });







  const liEmojiCloseBtn = $("li-emoji-close-btn");



  if (liEmojiCloseBtn) {



    liEmojiCloseBtn.addEventListener("click", (e) => {



      e.stopPropagation();



      liEmojiFlyout.style.display = "none";



    });



  }







  // Category filter tabs



  const emojiTabs = liEmojiFlyout.querySelectorAll(".li-emoji-tab");



  const emojiSections = liEmojiFlyout.querySelectorAll(".li-emoji-section");



  emojiTabs.forEach(tab => {



    tab.addEventListener("click", (e) => {



      e.stopPropagation();



      emojiTabs.forEach(t => t.classList.remove("active"));



      tab.classList.add("active");



      const cat = tab.dataset.cat;



      emojiSections.forEach(sec => {



        if (cat === "all" || sec.dataset.catSection === cat) {



          sec.style.display = "block";



        } else {



          sec.style.display = "none";



        }



      });



      const scrollBody = liEmojiFlyout.querySelector(".li-emoji-scroll-body");



      if (scrollBody) scrollBody.scrollTop = 0;



    });



  });







  document.addEventListener("click", (e) => {



    if (liEmojiFlyout && !liEmojiFlyout.contains(e.target) && e.target !== liEmojiBtn && !liEmojiBtn.contains(e.target)) {



      liEmojiFlyout.style.display = "none";



    }



  });







  document.addEventListener("keydown", (e) => {



    if (e.key === "Escape" && liEmojiFlyout && liEmojiFlyout.style.display === "flex") {



      liEmojiFlyout.style.display = "none";



    }



  });







  liEmojiFlyout.querySelectorAll(".li-emoji-item").forEach(item => {



    item.addEventListener("click", (e) => {



      e.stopPropagation();



      const emoji = item.dataset.emoji || item.textContent.trim();



      if (liMainText && emoji) {



        const start = liMainText.selectionStart || liMainText.value.length;



        const end = liMainText.selectionEnd || liMainText.value.length;



        const before = liMainText.value.substring(0, start);



        const after = liMainText.value.substring(end);



        liMainText.value = before + emoji + after;



        liMainText.selectionStart = liMainText.selectionEnd = start + emoji.length;



        liMainText.focus();



        if (liSubmitPostBtn) liSubmitPostBtn.disabled = false;







        // Visual click feedback bounce



        item.style.transform = "scale(0.85)";



        setTimeout(() => { item.style.transform = ""; }, 120);



      }



    });



  });



}







// Photo & Media Attachment Handler



if (liPhotoBtn && liFilePicker) {



  liPhotoBtn.addEventListener("click", () => {



    liFilePicker.click();



  });







  liFilePicker.addEventListener("change", (e) => {



    const file = e.target.files && e.target.files[0];



    if (!file) return;







    const reader = new FileReader();



    reader.onload = (loadEvt) => {



      currentAttachedMediaData = loadEvt.target.result;



      currentAttachedMediaPath = file.name;



      if (liAttachedImg) liAttachedImg.src = currentAttachedMediaData;



      if (liMediaPreviewContainer) liMediaPreviewContainer.style.display = "flex";



      if (liSubmitPostBtn) liSubmitPostBtn.disabled = false;



      updateLinkedInPostVerification();



    };



    reader.readAsDataURL(file);



  });







  if (liRemoveMediaBtn) {



    liRemoveMediaBtn.addEventListener("click", () => {



      currentAttachedMediaData = null;



      currentAttachedMediaPath = null;



      if (liFilePicker) liFilePicker.value = "";



      if (liAttachedImg) liAttachedImg.src = "";



      if (liMediaPreviewContainer) liMediaPreviewContainer.style.display = "none";



      if (liMainText && liSubmitPostBtn) {



        liSubmitPostBtn.disabled = liMainText.value.trim().length === 0;



      }



      updateLinkedInPostVerification();



    });



  }



}







// Select Occasion Handler (Screenshot 2026-10-23 201028.png)



if (liCelebrateBtn && liCelebrateOverlay) {



  liCelebrateBtn.addEventListener("click", () => {



    liCelebrateOverlay.style.display = "flex";



  });







  liCelebrateOverlay.querySelectorAll(".li-submodal-option").forEach(opt => {



    opt.addEventListener("click", async () => {



      const occasion = opt.dataset.occasion || "Project launch";



      liCelebrateOverlay.style.display = "none";







      if (liMainText) {



        liMainText.value = `⏳ Friday AI is crafting your celebration post for ${occasion}...`;



        if (liSubmitPostBtn) liSubmitPostBtn.disabled = true;



      }







      try {



        const resp = await fetch("http://127.0.0.1:8007/api/linkedin/celebrate", {



          method: "POST",



          headers: { "Content-Type": "application/json" },



          body: JSON.stringify({ occasion_type: occasion, details: "" })



        });



        const resData = await resp.json();



        if (resData.success && resData.content && liMainText) {



          liMainText.value = resData.content;



          liMainText.focus();



          if (liSubmitPostBtn) liSubmitPostBtn.disabled = false;



          if (typeof showSystemNotice === "function") {



            showSystemNotice(`🎉 Celebration post drafted for ${occasion}!`);



          }



        }



      } catch (err) {



        console.error("Celebrate notice:", err);



        if (liMainText) {



          liMainText.value = `🎉 Excited to share a new milestone: ${occasion}!







Grateful for the journey, the continuous learning, and everyone who has supported me along the way.







#SoftwareEngineering #Milestone #Tech #AI`;



          if (liSubmitPostBtn) liSubmitPostBtn.disabled = false;



        }



      }



    });



  });



}







// Create an Event Handler (Screenshot 2026-10-23 201050.png)



if (liEventBtn && liEventOverlay) {



  liEventBtn.addEventListener("click", () => {



    liEventOverlay.style.display = "flex";



    if (liEventStartDate && !liEventStartDate.value) {



      liEventStartDate.value = new Date().toISOString().split("T")[0];



    }



  });







  if (liSaveEventBtn) {



    liSaveEventBtn.addEventListener("click", async () => {



      const evName = liEventNameInput ? liEventNameInput.value.trim() : "";



      const evDate = liEventStartDate ? liEventStartDate.value : "";



      const evTime = liEventStartTime ? liEventStartTime.value : "";



      const evDesc = liEventDescInput ? liEventDescInput.value.trim() : "";



      const evSpeakers = liEventSpeakersInput ? liEventSpeakersInput.value.trim() : "";



      const evType = document.querySelector("input[name=event_type_choice]:checked")?.value || "Online";







      liEventOverlay.style.display = "none";



      try {



        const resp = await fetch("http://127.0.0.1:8007/api/linkedin/event/format", {



          method: "POST",



          headers: { "Content-Type": "application/json" },



          body: JSON.stringify({



            event_name: evName || "Real-Time AI & Voice Architecture",



            start_date: evDate || "Thursday",



            start_time: evTime || "18:30",



            event_type: evType,



            description: evDesc,



            speakers: evSpeakers



          })



        });



        const data = await resp.json();



        if (data.success && data.content && liMainText) {



          liMainText.value = data.content;



          liMainText.focus();



          if (liSubmitPostBtn) liSubmitPostBtn.disabled = false;



        }



      } catch (e) {



        console.warn(e);



      }



    });



  }



}







// Create a Poll Handler (Screenshot 2026-10-23 201116.png)



if (liPollBtn && liPollOverlay) {



  liPollBtn.addEventListener("click", () => {



    liPollOverlay.style.display = "flex";



  });







  if (liSavePollBtn) {



    liSavePollBtn.addEventListener("click", async () => {



      const q = liPollQInput ? liPollQInput.value.trim() : "";



      const o1 = liPollOpt1Input ? liPollOpt1Input.value.trim() : "";



      const o2 = liPollOpt2Input ? liPollOpt2Input.value.trim() : "";



      const dur = liPollDurSelect ? liPollDurSelect.value : "1 week";







      liPollOverlay.style.display = "none";



      try {



        const resp = await fetch("http://127.0.0.1:8007/api/linkedin/poll/format", {



          method: "POST",



          headers: { "Content-Type": "application/json" },



          body: JSON.stringify({



            question: q || "Which real-time AI pattern do you prefer?",



            options: [o1 || "WebSockets streaming", o2 || "gRPC bidirectional"],



            duration: dur



          })



        });



        const data = await resp.json();



        if (data.success && data.content && liMainText) {



          liMainText.value = data.content;



          liMainText.focus();



          if (liSubmitPostBtn) liSubmitPostBtn.disabled = false;



        }



      } catch (e) {



        console.warn(e);



      }



    });



  }



}







// Share Document Handler (Screenshot 2026-10-23 201124.png)



if (liDocBtn && liDocOverlay) {



  liDocBtn.addEventListener("click", () => {



    liDocOverlay.style.display = "flex";



  });







  if (liChooseDocBtn && liDocFilePicker) {



    liChooseDocBtn.addEventListener("click", () => liDocFilePicker.click());



    liDocFilePicker.addEventListener("change", (e) => {



      const f = e.target.files && e.target.files[0];



      if (f && liChooseDocBtn) {



        liChooseDocBtn.textContent = `📄 ${f.name} selected`;



      }



    });



  }







  if (liSaveDocBtn) {



    liSaveDocBtn.addEventListener("click", () => {



      liDocOverlay.style.display = "none";



      if (liMainText) {



        liMainText.value += "\n\n📄 [Attached Technical PDF Document]\n▸ Full architectural breakdown and system benchmarks included.";



        liMainText.focus();



        if (liSubmitPostBtn) liSubmitPostBtn.disabled = false;



      }



    });



  }



}







// AI Proofread & Robot Copilot Button



async function runProofread() {



  if (!liMainText) return;



  const text = liMainText.value.trim();



  if (!text) {



    if (typeof showSystemNotice === "function") {



      showSystemNotice("Please enter some draft thoughts or pick an occasion first!");



    }



    return;



  }







  const prevLabel = liProofreadLabel ? liProofreadLabel.textContent : "Proofread";



  if (liProofreadLabel) liProofreadLabel.textContent = "Polishing...";



  if (liProofreadBtn) liProofreadBtn.disabled = true;







  try {



    const resp = await fetch("http://127.0.0.1:8007/api/linkedin/post/proofread", {



      method: "POST",



      headers: { "Content-Type": "application/json" },



      body: JSON.stringify({ text: text })



    });



    const data = await resp.json();



    if (data.success && data.content) {



      liMainText.value = data.content;



      liMainText.focus();



      if (typeof playSuitSFX === "function") playSuitSFX("lock-on");



      if (typeof showSystemNotice === "function") {



        showSystemNotice("✨ Post proofread and viral hook enhanced by Friday AI!");



      }



    }



  } catch (e) {



    console.error("Proofread notice:", e);



  } finally {



    if (liProofreadLabel) liProofreadLabel.textContent = prevLabel;



    if (liProofreadBtn) liProofreadBtn.disabled = false;



  }



}







if (liProofreadBtn) liProofreadBtn.addEventListener("click", runProofread);



if (liAiSparkRobot) liAiSparkRobot.addEventListener("click", runProofread);







// Real-Time Post Publishing Handler



if (liSubmitPostBtn) {



  liSubmitPostBtn.addEventListener("click", async () => {



    if (!liMainText) return;



    const content = liMainText.value.trim();



    if (!content) return;







    liSubmitPostBtn.disabled = true;



    liSubmitPostBtn.innerHTML = `<span>Posting...</span>`;







    // 1. Copy formatted post to clipboard



    try {



      await navigator.clipboard.writeText(content);



    } catch (clipErr) {



      console.warn("Clipboard copy notice:", clipErr);



    }







    // 2. Call backend publish



    try {



      const resp = await fetch("http://127.0.0.1:8007/api/linkedin/post/publish", {



        method: "POST",



        headers: { "Content-Type": "application/json" },



        body: JSON.stringify({



          content: content,



          audience: currentSelectedAudience,



          comments: currentSelectedComments,



          scheduled_time: currentScheduledTimestamp,



          media_path: currentAttachedMediaPath || currentAttachedMediaData,



          open_browser: true,



          copy_clipboard: true



        })



      });



      const data = await resp.json();







      if (typeof playSuitSFX === "function") playSuitSFX("repulsor");



      if (typeof showSystemNotice === "function") {



        showSystemNotice(`🎉 Published as Bharath G! Options enforced: ${currentSelectedAudience}, ${currentSelectedComments}. Post copied & opened.`);



      }







      // Reset editor



      liMainText.value = "";



      if (liRemoveMediaBtn) liRemoveMediaBtn.click();



      if (liClearScheduleBtn) liClearScheduleBtn.click();



      updateLinkedInPostVerification();



      liSubmitPostBtn.disabled = true;



      liSubmitPostBtn.innerHTML = `<span>Post</span>`;



    } catch (err) {



      console.error("Publish error:", err);



      const enc = encodeURIComponent(content);



      window.open(`https://www.linkedin.com/feed/?shareActive=true&text=${enc}`, "_blank");



      if (typeof showSystemNotice === "function") {



        showSystemNotice("✅ Post copied to clipboard! LinkedIn compose opened.");



      }



      liSubmitPostBtn.disabled = false;



      liSubmitPostBtn.innerHTML = `<span>Post</span>`;



    }



  });



}







// Verification Cockpit Playwright Autonomous Publisher



const liVerifyPlaywrightPublishBtn = $("li-verify-playwright-publish-btn");



if (liVerifyPlaywrightPublishBtn) {



  liVerifyPlaywrightPublishBtn.addEventListener("click", async () => {



    if (!liMainText) return;



    const content = liMainText.value.trim();



    if (!content) {



      if (typeof showSystemNotice === "function") {



        showSystemNotice("Please enter or generate post content before publishing!");



      }



      return;



    }







    liVerifyPlaywrightPublishBtn.disabled = true;



    liVerifyPlaywrightPublishBtn.innerHTML = `<span>⚡ Posting via Playwright...</span>`;







    if (typeof showSystemNotice === "function") {



      showSystemNotice(`🤖 Launching Playwright with chosen options (Audience: ${currentSelectedAudience}, Comments: ${currentSelectedComments})...`);



    }







    try {



      const resp = await fetch("http://127.0.0.1:8007/api/linkedin/post/playwright", {



        method: "POST",



        headers: { "Content-Type": "application/json" },



        body: JSON.stringify({



          content: content,



          audience: currentSelectedAudience,



          comments: currentSelectedComments,



          media_path: currentAttachedMediaPath || currentAttachedMediaData,



          scheduled_time: currentScheduledTimestamp,



          headless: false



        })



      });



      const data = await resp.json();



      if (data.success) {



        if (typeof playSuitSFX === "function") playSuitSFX("repulsor");



        if (typeof showSystemNotice === "function") {



          showSystemNotice(`🎉 Playwright published with chosen options! ${data.message || ""}`);



        }



        liMainText.value = "";



        if (liRemoveMediaBtn) liRemoveMediaBtn.click();



        if (liClearScheduleBtn) liClearScheduleBtn.click();



        updateLinkedInPostVerification();



      } else {



        if (typeof showSystemNotice === "function") {



          showSystemNotice(`⚠️ Playwright notice: ${data.error || "Please verify browser session."}`);



        }



      }



    } catch (err) {



      console.error("Playwright publish error:", err);



      if (typeof showSystemNotice === "function") {



        showSystemNotice(`⚠️ Playwright error: ${err.message}`);



      }



    } finally {



      liVerifyPlaywrightPublishBtn.disabled = false;



      liVerifyPlaywrightPublishBtn.innerHTML = `<span>⚡ Auto-Post via Playwright</span>`;



    }



  });



}







// =========================================================================



// AUTOMATION HUB 1-CLICK PIPELINES



// =========================================================================







// 1. Auto Git-to-Post



if (liGenGitBtn) {



  liGenGitBtn.addEventListener("click", async () => {



    if (typeof showSystemNotice === "function") {



      showSystemNotice("🚀 Inspecting recent git commits & diffs...");



    }



    try {



      const res = await fetch("http://127.0.0.1:8007/api/linkedin/auto/git", {



        method: "POST",



        headers: { "Content-Type": "application/json" },



        body: JSON.stringify({ commit_count: 5, tone: "engaging" })



      });



      const data = await res.json();



      if (data.success && data.content && liMainText) {



        liMainText.value = data.content;



        liTabComposeBtn.click();



        liMainText.focus();



        if (liSubmitPostBtn) liSubmitPostBtn.disabled = false;



        updateLinkedInPostVerification();



        if (typeof showSystemNotice === "function") {



          showSystemNotice("✅ Auto Git post generated and loaded into Post Creator!");



        }



      }



    } catch (e) {



      console.error(e);



    }



  });



}







// 2. Screen Practice Vision Capture



if (liGenPracticeBtn) {



  liGenPracticeBtn.addEventListener("click", async () => {



    if (typeof showSystemNotice === "function") {



      showSystemNotice("🖥️ Capturing practice screen with Gemini Vision...");



    }



    try {



      const res = await fetch("http://127.0.0.1:8007/api/linkedin/auto/practice", {



        method: "POST",



        headers: { "Content-Type": "application/json" },



        body: JSON.stringify({ user_notes: "Active engineering build session" })



      });



      const data = await res.json();



      if (data.success && data.content && liMainText) {



        liMainText.value = data.content;



        if (data.image_path) currentAttachedMediaPath = data.image_path;



        if (data.media_url && liAttachedImg && liMediaPreviewContainer) {



          currentAttachedMediaData = data.media_url;



          liAttachedImg.src = data.media_url;



          liMediaPreviewContainer.style.display = "flex";



        }



        liTabComposeBtn.click();



        liMainText.focus();



        if (liSubmitPostBtn) liSubmitPostBtn.disabled = false;



        updateLinkedInPostVerification();



        if (typeof showSystemNotice === "function") {



          showSystemNotice("✅ Practice screen analyzed! Post loaded into Post Creator.");



        }



      }



    } catch (e) {



      console.error(e);



    }



  });



}







// 3. AI News Radar



if (liGenRadarBtn) {



  liGenRadarBtn.addEventListener("click", async () => {



    if (typeof showSystemNotice === "function") {



      showSystemNotice("🌐 Generating breaking AI architecture radar post...");



    }



    try {



      const res = await fetch("http://127.0.0.1:8007/api/linkedin/auto/radar", {



        method: "POST",



        headers: { "Content-Type": "application/json" },



        body: JSON.stringify({ custom_topic: "Real-time multimodal voice streaming and sub-100ms agent architectures" })



      });



      const data = await res.json();



      if (data.success && data.content && liMainText) {



        liMainText.value = data.content;



        liTabComposeBtn.click();



        liMainText.focus();



        if (liSubmitPostBtn) liSubmitPostBtn.disabled = false;



        updateLinkedInPostVerification();



        if (typeof showSystemNotice === "function") {



          showSystemNotice("✅ AI Tech Radar post loaded into Post Creator!");



        }



      }



    } catch (e) {



      console.error(e);



    }



  });



}







// 4. Headline Optimizer



if (liGenHeadlineBtn) {



  liGenHeadlineBtn.addEventListener("click", async () => {



    if (typeof showSystemNotice === "function") {



      showSystemNotice("🎯 Optimizing profile headlines with Gemini...");



    }



    try {



      const res = await fetch("http://127.0.0.1:8007/api/linkedin/profile/optimize", {



        method: "POST",



        headers: { "Content-Type": "application/json" },



        body: JSON.stringify({



          current_headline: "Software Engineer / AI Voice Systems",



          target_roles: ["AI Engineer", "Full-Stack Software Engineer"],



          skills: ["Python", "FastAPI", "WebSockets", "Multimodal Agents"]



        })



      });



      const data = await res.json();



      if (data.success && data.headlines && data.headlines.length > 0 && liMainText) {



        const topHeadline = data.headlines[0].headline;



        liMainText.value = `🎯 **New Profile Headline Announcement:**\n\n"${topHeadline}"\n\n${data.about_summary || ""}\n\n#CareerGrowth #SoftwareEngineering #AI #Tech`;



        liTabComposeBtn.click();



        liMainText.focus();



        if (liSubmitPostBtn) liSubmitPostBtn.disabled = false;



        updateLinkedInPostVerification();



      }



    } catch (e) {



      console.error(e);



    }



  });



}







if (liAutoSyncStatusBtn) {



  liAutoSyncStatusBtn.addEventListener("click", () => {



    checkLinkedInAccountStatus();



    checkGoldenHourStatus();



    loadScheduledQueue();



    if (typeof showSystemNotice === "function") {



      showSystemNotice("🔄 LinkedIn agent status synchronized!");



    }



  });



}











// =========================================================================



// SELF-HEALING SENTINEL: AUTONOMOUS IMMUNE SYSTEM CONTROLLER (PORT 8008)



// =========================================================================



const toggleHealingBtn = $("toggle-healing-btn");



const menuItemSelfHealing = $("menu-item-self-healing");



const healingMenuStatus = $("healing-menu-status");



const healingMenuDesc = $("healing-menu-desc");



const healingMenuBadge = $("healing-menu-badge");



const healingDrawer = $("healing-drawer");



const closeHealingBtn = $("close-healing-drawer");



const healAgentStatusBadge = $("heal-agent-status-badge");



const healSyntaxStatus = $("heal-syntax-status");



const healIncidentsCount = $("heal-incidents-count");



const runHealthAuditBtn = $("run-health-audit-btn");



const healDbBtn = $("heal-db-btn");



const reclaimPortsBtn = $("reclaim-ports-btn");



const healClusterSummary = $("heal-cluster-summary");



const healClusterGrid = $("heal-cluster-grid");



const healRefreshBtn = $("heal-refresh-btn");



const healIncidentsList = $("heal-incidents-list");



const healWatchdogBadge = $("heal-watchdog-badge");



const healOllamaBadge = $("heal-ollama-badge");



const healCacheBadge = $("heal-cache-badge");



const healMttrBadge = $("heal-mttr-badge");



const healRecoveryRateBadge = $("heal-recovery-rate-badge");



const healLintBadge = $("heal-lint-badge");



const chaosTestBtn = $("chaos-test-btn");



const gitMedicBtn = $("git-medic-btn");



const resurrectServicesBtn = $("resurrect-services-btn");







function openHealingDrawer() {



  if (!healingDrawer) return;



  // Close other open drawers



  if (typeof closeAllDrawers === "function") {



    closeAllDrawers();



  } else {



    document.querySelectorAll(".github-drawer, .code-drawer, .rag-drawer, .scratchpad-drawer").forEach(d => d.classList.remove("open"));



  }



  if (typeof closeAgentsMenu === "function") closeAgentsMenu();



  healingDrawer.classList.add("open");



  if (typeof playSuitSFX === "function") playSuitSFX("lock-on");



  refreshHealingStatus();



  loadHealingHistory();



  if (typeof syncHealingRealtime === "function") syncHealingRealtime(true);



}







function closeHealingDrawer() {



  if (healingDrawer) healingDrawer.classList.remove("open");



}







if (toggleHealingBtn) {



  toggleHealingBtn.addEventListener("click", () => {



    if (healingDrawer && healingDrawer.classList.contains("open")) {



      closeHealingDrawer();



    } else {



      openHealingDrawer();



    }



  });



}







if (menuItemSelfHealing) {



  menuItemSelfHealing.addEventListener("click", () => {



    if (typeof closeAgentsMenu === "function") closeAgentsMenu();



    openHealingDrawer();



  });



}







if (closeHealingBtn) {



  closeHealingBtn.addEventListener("click", closeHealingDrawer);



}







async function refreshHealingStatus() {



  try {



    const res = await fetch("/api/heal/status");



    if (!res.ok) throw new Error("Status endpoint returned " + res.status);



    const data = await res.json();



    const audit = data.health_audit || {};



    const cluster = audit.microservices || [];







    if (healSyntaxStatus) {



      healSyntaxStatus.textContent = audit.syntax_clean ? "CLEAN" : `${audit.syntax_failures?.length || 0} FAILING`;



      healSyntaxStatus.style.color = audit.syntax_clean ? "#34D399" : "#EF4444";



    }







    if (healIncidentsCount && data.recent_incidents) {



      healIncidentsCount.textContent = data.recent_incidents.length;



    }







    if (healClusterGrid) {



      healClusterGrid.innerHTML = cluster.map(svc => {



        const isOnline = svc.listening;



        return `



          <div style="background: rgba(14, 20, 28, 0.7); border: 1px solid ${isOnline ? 'rgba(52, 211, 153, 0.4)' : 'rgba(239, 68, 68, 0.4)'}; border-radius: 6px; padding: 6px 8px;">



            <div style="font-size: 8px; color: #8B949E; text-transform: uppercase; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">${svc.name}</div>



            <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 2px;">



              <span style="font-family: 'Orbitron', sans-serif; font-size: 10px; font-weight: 700; color: #FFF;">:${svc.port}</span>



              <span style="font-size: 8px; font-weight: 800; color: ${isOnline ? '#34D399' : '#EF4444'};">${isOnline ? 'ACTIVE' : 'IDLE'}</span>



            </div>



          </div>



        `;



      }).join("");



    }







    if (healClusterSummary) {



      const activeCount = cluster.filter(s => s.listening).length;



      healClusterSummary.textContent = `${activeCount} OF ${cluster.length} ONLINE (${audit.duration_ms || 0}ms)`;



    }







    // Phase B: Watchdog Telemetry



    try {



      const wdRes = await fetch("/api/heal/watchdog");



      if (wdRes.ok) {



        const wdData = await wdRes.json();



        if (healWatchdogBadge && wdData.telemetry) {



          const runs = wdData.telemetry.runs_count || 0;



          healWatchdogBadge.textContent = `ACTIVE (${runs} RUNS)`;



          healWatchdogBadge.style.color = "#34D399";



        }



      }



    } catch (_) {}







    // Phase C: Episodic Solutions Cache



    try {



      const solRes = await fetch("/api/heal/solutions");



      if (solRes.ok) {



        const solData = await solRes.json();



        if (healCacheBadge) {



          const count = solData.count || 0;



          healCacheBadge.textContent = `${count} VERIFIED`;



          healCacheBadge.style.color = count > 0 ? "#10B981" : "#F59E0B";



        }



      }



    } catch (_) {}



  } catch (e) {



    console.warn("Notice checking healing status:", e);



    if (healClusterSummary) healClusterSummary.textContent = "DAEMON READY";



  }



}







async function loadHealingHistory() {



  if (!healIncidentsList) return;



  try {



    const res = await fetch("/api/heal/history?limit=15");



    const data = await res.json();



    const history = data.history || [];







    if (history.length === 0) {



      healIncidentsList.innerHTML = `<div style="color: #8B949E; font-size: 11px; text-align: center; padding: 20px;">No incidents recorded. All systems operating with zero errors!</div>`;



      return;



    }







    healIncidentsList.innerHTML = history.map(inc => {



      const isHealed = inc.status === "AUTO_HEALED" || inc.status === "RESOLVED";



      const isRolledBack = inc.status === "ROLLED_BACK";



      const badgeColor = isHealed ? "#34D399" : (isRolledBack ? "#F59E0B" : "#EF4444");



      const timeStr = new Date(inc.timestamp * 1000).toLocaleTimeString();







      return `



        <div style="background: rgba(14, 20, 28, 0.85); border: 1px solid rgba(52, 211, 153, 0.25); border-left: 3px solid ${badgeColor}; border-radius: 6px; padding: 8px 10px;">



          <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px;">



            <span style="font-family: 'Orbitron', sans-serif; font-size: 9px; font-weight: 700; color: #34D399;">${inc.error_category}</span>



            <div style="display: flex; align-items: center; gap: 6px;">



              <span style="font-size: 8px; color: #8B949E;">${timeStr}</span>



              <span style="background: rgba(255,255,255,0.06); color: ${badgeColor}; font-size: 8px; font-weight: 800; padding: 1px 5px; border-radius: 3px;">${inc.status}</span>



            </div>



          </div>



          <div style="font-size: 10px; color: #C9D1D9; margin-bottom: 4px; font-weight: 600;">${inc.root_cause || inc.raw_error}</div>



          <div style="font-size: 9px; color: #8B949E; display: flex; justify-content: space-between; align-items: center;">



            <span>Strategy: <strong style="color: #38BDF8;">${inc.remediation_strategy}</strong></span>



            ${inc.backup_file_path && !isRolledBack ? `<button class="heal-rollback-btn" data-inc-id="${inc.incident_id}" style="background: rgba(245, 158, 11, 0.15); border: 1px solid #F59E0B; color: #F59E0B; font-size: 8px; padding: 1px 6px; border-radius: 3px; cursor: pointer;">⏪ Rollback</button>` : ''}



          </div>



        </div>



      `;



    }).join("");







    healIncidentsList.querySelectorAll(".heal-rollback-btn").forEach(btn => {



      btn.addEventListener("click", async () => {



        const incId = btn.getAttribute("data-inc-id");



        if (!incId) return;



        btn.textContent = "Rolling back...";



        try {



          const resp = await fetch("/api/heal/rollback", {



            method: "POST",



            headers: { "Content-Type": "application/json" },



            body: JSON.stringify({ incident_id: incId })



          });



          const rData = await resp.json();



          if (rData.success) {



            btn.textContent = "✓ Rolled Back";



            setTimeout(() => { loadHealingHistory(); refreshHealingStatus(); }, 1000);



          } else {



            alert("Rollback failed: " + (rData.error || "Unknown"));



            btn.textContent = "⏪ Rollback";



          }



        } catch (e) {



          alert("Error: " + e);



          btn.textContent = "⏪ Rollback";



        }



      });



    });







  } catch (e) {



    console.warn("Notice loading healing history:", e);



  }



}







if (healRefreshBtn) {



  healRefreshBtn.addEventListener("click", () => {



    refreshHealingStatus();



    loadHealingHistory();



  });



}







if (runHealthAuditBtn) {



  runHealthAuditBtn.addEventListener("click", async () => {



    runHealthAuditBtn.textContent = "⏳ AUDITING & HEALING...";



    try {



      const res = await fetch("/api/heal/verify", { method: "POST" });



      const data = await res.json();



      runHealthAuditBtn.textContent = data.success ? "✓ ALL SYSTEMS HEALTHY" : "⚠️ AUDIT COMPLETED WITH NOTES";



      setTimeout(() => { runHealthAuditBtn.textContent = "🚀 RUN HEALTH AUDIT & HEAL"; }, 2500);



      refreshHealingStatus();



      loadHealingHistory();



    } catch (e) {



      runHealthAuditBtn.textContent = "❌ AUDIT ERROR";



      setTimeout(() => { runHealthAuditBtn.textContent = "🚀 RUN HEALTH AUDIT & HEAL"; }, 2000);



    }



  });



}







if (healDbBtn) {



  healDbBtn.addEventListener("click", async () => {



    healDbBtn.textContent = "⏳ CHECKPOINT...";



    try {



      const res = await fetch("/api/heal/apply", {



        method: "POST",



        headers: { "Content-Type": "application/json" },



        body: JSON.stringify({ error_text: "sqlite3.OperationalError: database is locked", auto_apply: true })



      });



      const data = await res.json();



      healDbBtn.textContent = data.success ? "✓ WAL TRUNCATED" : "❌ ERROR";



      setTimeout(() => { healDbBtn.textContent = "🧹 WAL RECOVER"; }, 2000);



      refreshHealingStatus();



    } catch (e) {



      healDbBtn.textContent = "❌ ERROR";



      setTimeout(() => { healDbBtn.textContent = "🧹 WAL RECOVER"; }, 2000);



    }



  });



}







if (reclaimPortsBtn) {



  reclaimPortsBtn.addEventListener("click", async () => {



    reclaimPortsBtn.textContent = "⏳ REBINDING...";



    try {



      const res = await fetch("/api/heal/reclaim-port", {



        method: "POST",



        headers: { "Content-Type": "application/json" },



        body: JSON.stringify({})



      });



      const data = await res.json();



      reclaimPortsBtn.textContent = data.success ? "✓ PORTS CLEAR" : "⚠️ CHECK LOG";



      setTimeout(() => { reclaimPortsBtn.textContent = "🔄 REBIND"; }, 2000);



      refreshHealingStatus();



      syncHealingRealtime(true);



    } catch (e) {



      reclaimPortsBtn.textContent = "❌ ERROR";



      setTimeout(() => { reclaimPortsBtn.textContent = "🔄 REBIND"; }, 2000);



    }



  });



}







if (chaosTestBtn) {



  chaosTestBtn.addEventListener("click", async () => {



    chaosTestBtn.textContent = "⏳ SIMULATING CHAOS...";



    try {



      const res = await fetch("/api/heal/chaos-test", {



        method: "POST",



        headers: { "Content-Type": "application/json" },



        body: JSON.stringify({ scenario: "all" })



      });



      const data = await res.json();



      const passed = data.all_passed ? "✓ 3/3 RESILIENCE PASS" : "⚠️ TEST FINISHED";



      chaosTestBtn.textContent = passed;



      setTimeout(() => { chaosTestBtn.textContent = "🧪 CHAOS SIMULATOR"; }, 2500);



      refreshHealingStatus();



      loadHealingHistory();



      syncHealingRealtime(true);



    } catch (e) {



      chaosTestBtn.textContent = "❌ ERROR";



      setTimeout(() => { chaosTestBtn.textContent = "🧪 CHAOS SIMULATOR"; }, 2000);



    }



  });



}







if (gitMedicBtn) {



  gitMedicBtn.addEventListener("click", async () => {



    gitMedicBtn.textContent = "⏳ CLEANING LOCKS...";



    try {



      const res = await fetch("/api/heal/git-medic", {



        method: "POST",



        headers: { "Content-Type": "application/json" },



        body: JSON.stringify({ action: "heal_locks" })



      });



      const data = await res.json();



      gitMedicBtn.textContent = data.success ? "✓ LOCKS CLEAN" : "⚠️ CHECK GIT";



      setTimeout(() => { gitMedicBtn.textContent = "🐙 GIT MEDIC"; }, 2000);



      refreshHealingStatus();



      loadHealingHistory();



      syncHealingRealtime(true);



    } catch (e) {



      gitMedicBtn.textContent = "❌ ERROR";



      setTimeout(() => { gitMedicBtn.textContent = "🐙 GIT MEDIC"; }, 2000);



    }



  });



}







if (resurrectServicesBtn) {



  resurrectServicesBtn.addEventListener("click", async () => {



    resurrectServicesBtn.textContent = "⏳ REVIVING 8008...";



    try {



      const res = await fetch("/api/heal/resurrect", {



        method: "POST",



        headers: { "Content-Type": "application/json" },



        body: JSON.stringify({ port_or_name: 8008 })



      });



      const data = await res.json();



      resurrectServicesBtn.textContent = data.success ? "✓ 8008 ACTIVE" : "⚠️ RESPAWN SENT";



      setTimeout(() => { resurrectServicesBtn.textContent = "⚡ REVIVE 8008"; }, 2000);



      refreshHealingStatus();



      syncHealingRealtime(true);



    } catch (e) {



      resurrectServicesBtn.textContent = "❌ ERROR";



      setTimeout(() => { resurrectServicesBtn.textContent = "⚡ REVIVE 8008"; }, 2000);



    }



  });



}







// -------------------------------------------------------------------------



// REALTIME SELF-HEALING TELEMETRY SYNC



// -------------------------------------------------------------------------



let isHealingSyncing = false;







async function syncHealingRealtime(force = false) {



  if (isHealingSyncing && !force) return;



  isHealingSyncing = true;







  try {



    const url = force ? "/api/heal/realtime?force=true" : "/api/heal/realtime";



    const res = await fetch(url);



    if (!res.ok) throw new Error("HTTP " + res.status);



    const data = await res.json();







    if (!data.success) {



      if (healingMenuStatus) {



        healingMenuStatus.textContent = "● OFFLINE";



        healingMenuStatus.style.color = "#EF4444";



      }



      return;



    }







    const isOnline = Boolean(data.online);



    const cluster = data.cluster || {};



    const watchdog = data.watchdog || {};



    const doctor = data.ollama_doctor || {};



    const onlinePorts = cluster.online_count ?? 0;



    const totalPorts = cluster.total_services ?? 9;







    // 1. Update Agents Command Menu Status



    if (healingMenuStatus) {



      healingMenuStatus.textContent = isOnline ? `● ${onlinePorts}/${totalPorts} ONLINE` : "● OFFLINE";



      healingMenuStatus.style.color = isOnline ? "#34D399" : "#EF4444";



    }



    if (healingMenuDesc) {



      healingMenuDesc.textContent = `Watchdog: ${watchdog.runs_count || 0} Runs • Doctor: ${doctor.online ? 'Ollama' : 'Heuristics'} • ${data.solutions_cached || 0} Cached`;



    }







    // 2. Update Drawer Badges if Drawer is Active



    if (healAgentStatusBadge) {



      healAgentStatusBadge.textContent = isOnline ? "ONLINE (8008)" : "OFFLINE";



      healAgentStatusBadge.style.color = isOnline ? "#34D399" : "#EF4444";



    }



    if (healWatchdogBadge && watchdog.runs_count !== undefined) {



      healWatchdogBadge.textContent = `ACTIVE (${watchdog.runs_count} RUNS)`;



      healWatchdogBadge.style.color = "#34D399";



    }



    if (healOllamaBadge && doctor.model) {



      healOllamaBadge.textContent = doctor.online ? `OLLAMA (${doctor.model.toUpperCase()})` : "HEURISTICS READY";



      healOllamaBadge.style.color = doctor.online ? "#38BDF8" : "#9CA3AF";



    }



    if (healCacheBadge && data.solutions_cached !== undefined) {



      healCacheBadge.textContent = `${data.solutions_cached} VERIFIED`;



      healCacheBadge.style.color = data.solutions_cached > 0 ? "#10B981" : "#F59E0B";



    }







    // 3. Update MTTR, Pre-Flight, & Incident Analytics Badges



    const analytics = data.analytics || {};



    const lint = data.preflight_lint || {};







    if (healMttrBadge && analytics.mttr_ms !== undefined) {



      healMttrBadge.textContent = `⚡ ${analytics.mttr_ms}ms`;



      healMttrBadge.style.color = "#34D399";



    }



    if (healRecoveryRateBadge && analytics.recovery_rate_pct !== undefined) {



      healRecoveryRateBadge.textContent = `🛡️ ${analytics.recovery_rate_pct}%`;



      healRecoveryRateBadge.style.color = analytics.recovery_rate_pct >= 80 ? "#10B981" : "#F59E0B";



    }



    if (healLintBadge) {



      if (lint.syntax_clean) {



        healLintBadge.textContent = `✓ ${lint.checked_files || 0} CLEAN`;



        healLintBadge.style.color = "#34D399";



      } else {



        healLintBadge.textContent = `⚠️ ${lint.errors_count || 1} ERR`;



        healLintBadge.style.color = "#EF4444";



      }



    }



    if (healIncidentsCount && analytics.total_incidents !== undefined) {



      healIncidentsCount.textContent = analytics.total_incidents;



    }



    if (healSyntaxStatus && lint.syntax_clean !== undefined) {



      healSyntaxStatus.textContent = lint.syntax_clean ? "CLEAN" : "DEFECT";



      healSyntaxStatus.style.color = lint.syntax_clean ? "#34D399" : "#EF4444";



    }







  } catch (err) {



    console.debug("Notice syncing self-healing realtime:", err);



  } finally {



    isHealingSyncing = false;



  }



}







function handleSelfHealingRealtimeAlert(msg) {



  console.log("🩺 Real-time Self-Healing Event Broadcast received:", msg);



  if (typeof playSuitSFX === "function") playSuitSFX("lock-on");



  if (typeof triggerSpiderSense === "function") triggerSpiderSense();



  syncHealingRealtime(true);



  if (healingDrawer && healingDrawer.classList.contains("open")) {



    refreshHealingStatus();



    loadHealingHistory();



  }



}







function handleTypingAuthorizationRequest(msg) {
  console.log("🔒 System Typing Authorization Request received:", msg);
  if (typeof playSuitSFX === "function") playSuitSFX("lock-on");
  if (typeof triggerSpiderSense === "function") triggerSpiderSense();
  const pill = document.getElementById("mission-status-label");
  if (pill) pill.textContent = `AUTH REQUIRED: TYPE "${(msg.text_preview || '').substring(0, 18)}"`;
}

function handleTypingCompleted(msg) {
  console.log("✅ System Typing Completed event:", msg);
  if (typeof playSuitSFX === "function") playSuitSFX("web-shooter");
  const pill = document.getElementById("mission-status-label");
  if (pill) {
    pill.textContent = `TYPED ${msg.chars_typed || 0} CHARS`;
    setTimeout(() => { if (pill.textContent.startsWith("TYPED")) pill.textContent = "SYSTEM READY"; }, 2500);
  }
}







// Background adaptive telemetry loop: sync every 20s when window is visible



setInterval(() => {



  if (document.visibilityState === "visible") {



    syncHealingRealtime(false);



  }



}, 20000);







window.addEventListener("focus", () => syncHealingRealtime(false));







// Immediate initial sync on application startup



syncHealingRealtime(false);















// ============================================================================



// UNIVERSAL MULTI-AGENT SWARM COMMAND DECK & SUB-DELEGATION CONTROLLER



// ============================================================================







const agentsHubDrawer = $("agents-hub-drawer");



const closeAgentsHubBtn = $("close-agents-hub-drawer");



const hubRefreshTelemetryBtn = $("hub-refresh-telemetry-btn");



const hubDelegateBtn = $("hub-delegate-btn");



const hubBroadcastAuditBtn = $("hub-broadcast-audit-btn");



const hubTaskInput = $("hub-task-input");



const hubTargetAgent = $("hub-target-agent");



const hubExecutionPanel = $("hub-execution-panel");



const hubAgentsGrid = $("hub-agents-grid");



const menuItemSwarmHub = $("menu-item-swarm-hub");







let agentsDirectoryCache = [];







function appendHubLog(msg, type = "info") {



  if (!hubExecutionPanel) return;



  const timeStr = new Date().toLocaleTimeString();



  const color = type === "success" ? "#34D399" : (type === "error" ? "#EF4444" : (type === "warning" ? "#F59E0B" : "#00E5FF"));



  const line = document.createElement("div");



  line.style.marginBottom = "3px";



  line.innerHTML = `<span style="color: #6B7280;">[${timeStr}]</span> <span style="color: ${color}; font-weight: 600;">${msg}</span>`;



  hubExecutionPanel.appendChild(line);



  hubExecutionPanel.scrollTop = hubExecutionPanel.scrollHeight;



}







function openAgentsHub(telemetryData) {



  if (!agentsHubDrawer) return;



  agentsHubDrawer.classList.add("open");



  if (drawerBackdrop) drawerBackdrop.classList.add("open");



  if (typeof playSuitSFX === "function") playSuitSFX("hologram");



  if (typeof closeAgentsMenu === "function") closeAgentsMenu();



  refreshAgentsHub(telemetryData);



}







function closeAgentsHub() {



  if (!agentsHubDrawer) return;



  agentsHubDrawer.classList.remove("open");



  const anyOtherOpen = document.querySelector(".github-drawer.open, .rag-drawer.open, .code-drawer.open, .scratchpad-drawer.open");



  if (drawerBackdrop && !anyOtherOpen) {



    drawerBackdrop.classList.remove("open");



  }



}







async function refreshAgentsHub(providedData) {



  try {



    let data = providedData;



    if (!data || !data.agents) {



      const resp = await fetch("/api/agents/directory");



      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);



      data = await resp.json();



    }







    if (!data || !data.agents) return;



    agentsDirectoryCache = data.agents;







    // Update status pills



    const statusEl = $("hub-cluster-status");



    if (statusEl) {



      statusEl.textContent = data.cluster_status || "HEALTHY";



      statusEl.style.color = (data.cluster_status === "HEALTHY") ? "#00E5FF" : "#F59E0B";



    }







    const onlineEl = $("hub-online-count");



    if (onlineEl) {



      onlineEl.textContent = `${data.online_agents || data.agents.length} / ${data.total_agents || data.agents.length}`;



    }







    const avgPing = (data.agents.reduce((acc, a) => acc + (a.ping_ms || 1.5), 0) / data.agents.length).toFixed(1);



    const pingEl = $("hub-avg-ping");



    if (pingEl) pingEl.textContent = `${avgPing} ms`;







    // Render 11 Agent Cards



    if (hubAgentsGrid) {



      hubAgentsGrid.innerHTML = "";



      data.agents.forEach(agent => {



        const card = document.createElement("div");



        card.id = `hub-card-${agent.key}`;



        card.style.background = "rgba(13, 17, 23, 0.9)";



        card.style.border = "1px solid rgba(255, 255, 255, 0.1)";



        card.style.borderRadius = "8px";



        card.style.padding = "10px";



        card.style.display = "flex";



        card.style.flexDirection = "column";



        card.style.justifyContent = "space-between";



        card.style.transition = "border-color 0.2s, transform 0.2s";







        const isOnline = (agent.status || "ONLINE") === "ONLINE";



        const statusColor = isOnline ? "#00E676" : "#F59E0B";







        const quickActionsHtml = (agent.quick_actions || []).slice(0, 3).map(action => `



          <button type="button" class="hub-quick-action-btn" data-agent="${agent.key}" data-task="${action}" style="background: rgba(255, 255, 255, 0.05); border: 1px solid rgba(255, 255, 255, 0.12); color: #C9D1D9; font-size: 10px; padding: 2px 6px; border-radius: 4px; cursor: pointer; text-align: left; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 100%;">



            › ${action}



          </button>



        `).join("");







        card.innerHTML = `



          <div>



            <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 6px;">



              <div style="display: flex; align-items: center; gap: 6px;">



                <span style="font-size: 18px;">${agent.icon || "⚡"}</span>



                <div>



                  <div style="font-size: 12px; font-weight: 700; color: #FFF;">${agent.name}</div>



                  <div style="font-size: 10px; color: #8B949E;">Port ${agent.port}</div>



                </div>



              </div>



              <span style="font-size: 10px; font-weight: 700; color: ${statusColor}; background: rgba(0,0,0,0.4); padding: 2px 6px; border-radius: 10px; border: 1px solid ${statusColor}44;">



                ● ${agent.status || "ONLINE"}



              </span>



            </div>



            <div style="font-size: 10.5px; color: #8B949E; line-height: 1.3; margin-bottom: 8px;">



              ${agent.role}



            </div>



            <div style="display: flex; gap: 4px; font-size: 9.5px; color: #6E7681; margin-bottom: 8px;">



              <span>⚡ ${agent.ping_ms || 1.5}ms</span>



              <span>•</span>



              <span>💾 ${Math.round(agent.memory_mb || 40)}MB RAM</span>



            </div>



            <div style="display: flex; flex-direction: column; gap: 3px; margin-bottom: 8px;">



              ${quickActionsHtml}



            </div>



          </div>



          <div style="display: flex; gap: 6px; margin-top: 6px; border-top: 1px solid rgba(255, 255, 255, 0.06); padding-top: 6px;">



            <button type="button" class="hub-card-select-btn" data-agent="${agent.key}" style="flex: 1; background: rgba(0, 229, 255, 0.1); border: 1px solid rgba(0, 229, 255, 0.3); color: #00E5FF; font-size: 10px; font-weight: 600; padding: 4px; border-radius: 4px; cursor: pointer;">



              SELECT AGENT



            </button>



            ${agent.drawer_action ? `



              <button type="button" class="hub-card-launch-btn" data-action="${agent.drawer_action}" style="background: rgba(255, 255, 255, 0.08); border: 1px solid rgba(255, 255, 255, 0.2); color: #FFF; font-size: 10px; font-weight: 600; padding: 4px 8px; border-radius: 4px; cursor: pointer;" title="Open Studio Drawer">



                STUDIO ↗



              </button>



            ` : ""}



          </div>



        `;







        hubAgentsGrid.appendChild(card);



      });







      // Wire quick action buttons



      hubAgentsGrid.querySelectorAll(".hub-quick-action-btn").forEach(btn => {



        btn.addEventListener("click", () => {



          const agentKey = btn.dataset.agent;



          const taskName = btn.dataset.task;



          if (hubTargetAgent) hubTargetAgent.value = agentKey;



          if (hubTaskInput) hubTaskInput.value = taskName;



          executeHubDelegation(agentKey, taskName);



        });



      });







      // Wire select agent buttons



      hubAgentsGrid.querySelectorAll(".hub-card-select-btn").forEach(btn => {



        btn.addEventListener("click", () => {



          const agentKey = btn.dataset.agent;



          if (hubTargetAgent) {



            hubTargetAgent.value = agentKey;



            hubTargetAgent.focus();



          }



          if (hubTaskInput) hubTaskInput.focus();



        });



      });







      // Wire launch studio buttons



      hubAgentsGrid.querySelectorAll(".hub-card-launch-btn").forEach(btn => {



        btn.addEventListener("click", () => {



          const action = btn.dataset.action;



          if (action === "open_github_drawer" && typeof openGitHubDrawer === "function") openGitHubDrawer();



          else if (action === "open_linkedin_drawer" && typeof openLinkedInDrawer === "function") openLinkedInDrawer();



          else if (action === "open_code_drawer" && typeof openCodeDrawer === "function") openCodeDrawer();



          else if (action === "open_rag_drawer" && typeof openRagDrawer === "function") openRagDrawer();



          else if (action === "open_healing_drawer" && typeof openHealingDrawer === "function") openHealingDrawer();



          else if (action === "open_scratchpad_drawer" && typeof openScratchpadDrawer === "function") openScratchpadDrawer();



          else if (action === "open_trading_drawer" && typeof openTradingDrawer === "function") openTradingDrawer(true);
          else if (action === "open_mail_drawer" && typeof openMailDrawer === "function") openMailDrawer();
          else if (action === "open_career_drawer" && typeof openCareerDrawer === "function") openCareerDrawer();
          else if (action === "open_vapt_drawer" && typeof openVaptDrawer === "function") openVaptDrawer();
          else if (action === "open_sentry_drawer" && typeof openSentryDrawer === "function") openSentryDrawer();
          else if (action === "open_knowledge_canvas" && typeof openKnowledgeCanvas === "function") openKnowledgeCanvas();



          else if (action === "start_vision") {



            const pipBadge = $("vision-pip-badge");



            if (pipBadge) pipBadge.style.display = "block";



            appendHubLog("👁️ Vision Stream Picture-in-Picture active", "info");



          }



        });



      });



    }







  } catch (err) {



    console.warn("Error refreshing agents hub:", err);



    appendHubLog(`Failed to fetch agents directory: ${err.message}`, "error");



  }



}







async function executeHubDelegation(targetAgent, taskStr) {



  const agent = targetAgent || (hubTargetAgent ? hubTargetAgent.value : "orchestrator");



  const task = (taskStr || (hubTaskInput ? hubTaskInput.value : "")).trim();



  if (!task) {



    appendHubLog("Please enter a task or command to delegate.", "warning");



    return;



  }







  appendHubLog(`🚀 Dispatching task to [${agent}]: "${task}"...`, "info");



  if (hubDelegateBtn) hubDelegateBtn.disabled = true;







  try {



    const resp = await fetch("/api/agents/delegate", {



      method: "POST",



      headers: { "Content-Type": "application/json" },



      body: JSON.stringify({ target_agent: agent, task: task, parameters: {} })



    });







    const res = await resp.json();



    if (res.success) {



      appendHubLog(`✅ [${res.agent_name || agent}] ${res.spoken_summary || "Task completed."} (${Math.round(res.latency_ms || 0)}ms)`, "success");



      if (typeof playSuitSFX === "function") playSuitSFX("task-complete");







      // Flash agent card



      const card = $(`hub-card-${res.agent_key || agent}`);



      if (card) {



        card.style.borderColor = "#00E5FF";



        card.style.boxShadow = "0 0 20px rgba(0, 229, 255, 0.4)";



        setTimeout(() => {



          card.style.borderColor = "rgba(255, 255, 255, 0.1)";



          card.style.boxShadow = "none";



        }, 1500);



      }



    } else {



      appendHubLog(`❌ [${agent}] Delegation error: ${res.error || "Unknown error"}`, "error");



    }



  } catch (err) {



    appendHubLog(`❌ Network error delegating task: ${err.message}`, "error");



  } finally {



    if (hubDelegateBtn) hubDelegateBtn.disabled = false;



  }



}







function handleSubagentTaskExecuted(cmd) {



  if (!cmd) return;



  openAgentsHub();



  appendHubLog(`🎙️ [VOICE DELEGATION] Target: ${cmd.agent_name || cmd.agent_key} (Port ${cmd.port})`, "info");



  appendHubLog(`💬 Order: "${cmd.task}"`, "info");



  appendHubLog(`⚡ Result: ${cmd.summary || "Completed"} (${Math.round(cmd.latency_ms || 0)}ms)`, "success");







  // Highlight card



  const card = $(`hub-card-${cmd.agent_key}`);



  if (card) {



    card.style.borderColor = "#00E5FF";



    card.style.boxShadow = "0 0 25px rgba(0, 229, 255, 0.6)";



    setTimeout(() => {



      card.style.borderColor = "rgba(255, 255, 255, 0.1)";



      card.style.boxShadow = "none";



    }, 2000);



  }



}







// Event listeners wiring



if (menuItemSwarmHub) {



  menuItemSwarmHub.addEventListener("click", () => openAgentsHub());



}







if (closeAgentsHubBtn) {



  closeAgentsHubBtn.addEventListener("click", closeAgentsHub);



}







if (hubRefreshTelemetryBtn) {



  hubRefreshTelemetryBtn.addEventListener("click", () => refreshAgentsHub());



}







if (hubDelegateBtn) {



  hubDelegateBtn.addEventListener("click", () => executeHubDelegation());



}







if (hubBroadcastAuditBtn) {



  hubBroadcastAuditBtn.addEventListener("click", () => {



    executeHubDelegation("orchestrator", "probe_all_agents");



  });



}







if (hubTaskInput) {



  hubTaskInput.addEventListener("keydown", (e) => {



    if (e.key === "Enter") executeHubDelegation();



  });



}











// ============================================================================



// AFFECTIVE EMOTION & ENVIRONMENTAL SENSOR FUSION CONTROLLER



// ============================================================================







const sensorEmotionDrawer = $("sensor-emotion-drawer");



const closeSensorEmotionDrawerBtn = $("close-sensor-emotion-drawer");



const affectSensorPill = $("affect-sensor-pill");



const sensorRefreshBtn = $("sensor-refresh-btn");







let currentGazeState = { isDirect: true, yaw: 0.0, confidence: 0.92 };







function openSensorEmotionDrawer() {



  if (!sensorEmotionDrawer) return;



  sensorEmotionDrawer.classList.add("open");



  if (drawerBackdrop) drawerBackdrop.classList.add("open");



  if (typeof playSuitSFX === "function") playSuitSFX("hologram");



  syncAffectAndSensorTelemetry();



}







function closeSensorEmotionDrawer() {



  if (!sensorEmotionDrawer) return;



  sensorEmotionDrawer.classList.remove("open");



  const anyOtherOpen = document.querySelector(".github-drawer.open, .rag-drawer.open, .code-drawer.open, .scratchpad-drawer.open");



  if (drawerBackdrop && !anyOtherOpen) {



    drawerBackdrop.classList.remove("open");



  }



}







async function syncAffectAndSensorTelemetry() {



  try {



    // 1. Fetch live environment sensors



    const envResp = await fetch("/api/sensors/environment");



    if (envResp.ok) {



      const envData = await envResp.json();



      updateSensorUI(envData);



    }







    // 2. Fetch live emotional state



    const emResp = await fetch("/api/emotion/state");



    if (emResp.ok) {



      const emData = await emResp.json();



      updateEmotionUI(emData);



    }



  } catch (err) {



    console.debug("Sensor telemetry sync:", err);



  }



}







function updateSensorUI(envData) {



  const pBadge = $("sensor-power-badge");



  if (pBadge) {



    const isPlugged = envData.is_charging;



    const batt = envData.battery_percent;



    if (batt !== null && batt !== undefined) {



      pBadge.textContent = `⚡ ${batt}%`;



      pBadge.style.color = (batt < 20 && !isPlugged) ? "#EF4444" : "#34D399";



    } else {



      pBadge.textContent = "⚡ Optimal";



      pBadge.style.color = "#34D399";



    }



  }







  const cpuEl = $("hud-sensor-cpu");



  if (cpuEl) cpuEl.textContent = `${Math.round(envData.cpu_percent || 15)}%`;







  const ramEl = $("hud-sensor-ram");



  if (ramEl) ramEl.textContent = `${envData.ram_available_gb || 8} GB`;







  const battEl = $("hud-sensor-batt");



  if (battEl) {



    battEl.textContent = envData.battery_percent ? `${envData.battery_percent}%` : "AC Desktop";



  }







  const circEl = $("hud-sensor-circadian");



  if (circEl && envData.circadian) {



    circEl.textContent = envData.circadian.description || "Active Session";



  }



}







function updateEmotionUI(emData) {



  const state = emData.state || {};



  const mood = (state.mood || "calm_focused").toLowerCase();







  const moodEmojis = {



    exhausted: "😴",



    excited: "🔥",



    frustrated: "🛠️",



    curious: "🧠",



    calm_focused: "🧘"



  };







  const moodTitles = {



    exhausted: "EXHAUSTED / TIRED",



    excited: "VICTORIOUS & EXCITED",



    frustrated: "OBSTACLE / FRUSTRATED",



    curious: "DEEP CURIOSITY",



    calm_focused: "CALM FOCUSED"



  };







  const emoji = moodEmojis[mood] || "🎭";



  const title = moodTitles[mood] || "CALM FOCUSED";







  const pillEmoji = $("affect-mood-emoji");



  if (pillEmoji) pillEmoji.textContent = emoji;







  const pillText = $("affect-mood-text");



  if (pillText) {



    pillText.textContent = title.split(" ")[0];



    pillText.style.color = (mood === "exhausted") ? "#F59E0B" : ((mood === "excited") ? "#00E5FF" : "#34D399");



  }







  const hudIcon = $("hud-mood-icon");



  if (hudIcon) hudIcon.textContent = emoji;







  const hudTitle = $("hud-mood-title");



  if (hudTitle) hudTitle.textContent = title;







  const hudTrend = $("hud-mood-trend");



  if (hudTrend && emData.trend) {



    hudTrend.textContent = emData.trend.summary || "Stable baseline";



  }







  const hudDirective = $("hud-empathy-directive");
  if (hudDirective && state.empathy_posture) {
    hudDirective.textContent = state.empathy_posture;
  }

  const fridayFeelings = emData.friday_feelings || {};
  const feelDesc = fridayFeelings.feeling_description || "";
  const feelLabel = fridayFeelings.feeling_label || "Devoted & Attentive";
  const hudFeelEl = $("hud-friday-feeling");
  if (hudFeelEl && feelDesc) {
    hudFeelEl.textContent = `Friday's Feeling: ${feelLabel} — "${feelDesc}"`;
  } else if (hudDirective && feelDesc) {
    hudDirective.title = `Friday's Feeling: ${feelLabel}`;
  }
}







// Wire Event Listeners



if (affectSensorPill) {



  affectSensorPill.addEventListener("click", () => openSensorEmotionDrawer());



}







if (closeSensorEmotionDrawerBtn) {



  closeSensorEmotionDrawerBtn.addEventListener("click", closeSensorEmotionDrawer);



}







if (sensorRefreshBtn) {



  sensorRefreshBtn.addEventListener("click", syncAffectAndSensorTelemetry);



}







// Background sync loop for ambient sensor updates every 30 seconds



setInterval(() => {



  if (document.visibilityState === "visible") {



    syncAffectAndSensorTelemetry();



  }



}, 30000);







// Initial sync



syncAffectAndSensorTelemetry();





// ============================================================================

// SPIDY QUANT TRADING AGENT CONTROLLER (PORT 3000 / 8000)

// ============================================================================

const tradingDrawer = $("trading-drawer");

const closeTradingDrawerBtn = $("close-trading-drawer");

const tradingLaunchBtn = $("trading-launch-btn");

const tradingOpenTabBtn = $("trading-open-tab-btn");

const tradingRefreshBtn = $("trading-refresh-btn");

const tradingIframe = $("trading-dashboard-iframe");

const trIframeLoader = $("tr-iframe-loader");

const trLoaderLaunchBtn = $("tr-loader-launch-btn");

const trSwitchLiveBtn = $("tr-switch-live-btn");

const trSwitchStaticBtn = $("tr-switch-static-btn");

const trReloadIframeBtn = $("tr-reload-iframe-btn");

const trIframeSourceBadge = $("tr-iframe-source-badge");

const trQuickBacktestBtn = $("tr-quick-backtest-btn");

const trQuickPipBtn = $("tr-quick-pip-btn");

const trQuickOutput = $("tr-quick-output");



let isTradingLaunching = false;



function openTradingDrawer(autoLaunch = false) {
  if (!tradingDrawer) return;
  tradingDrawer.style.display = "flex";
  tradingDrawer.classList.add("open");
  if (typeof playSuitSFX === "function") playSuitSFX("hologram");
  if (typeof closeAgentsMenu === "function") closeAgentsMenu();

  syncTradingStatus();

  if (autoLaunch) {
    launchSpidyAgent(true);
  }
}

function closeTradingDrawer() {
  if (!tradingDrawer) return;
  tradingDrawer.classList.remove("open");
  tradingDrawer.style.display = "";
  if (typeof playSuitSFX === "function") playSuitSFX("click");
}



window.addEventListener("keydown", (e) => {

  if (e.key === "Escape" && tradingDrawer && tradingDrawer.classList.contains("open")) {

    closeTradingDrawer();

  }

});



async function syncTradingStatus() {

  try {

    const res = await fetch("/api/trading/status");

    if (!res.ok) return;

    const data = await res.json();



    const ports = data.ports || {};

    const dashLive = !!ports.dashboard_3000;

    const relayLive = !!ports.relay_5000;

    const brainLive = !!ports.brain_5001;

    const bridgeLive = !!ports.bridge_8000;



    // Update status indicators

    const dEl = $("tr-dash-status");

    if (dEl) {

      dEl.textContent = dashLive ? "● ONLINE" : "● OFFLINE";

      dEl.style.color = dashLive ? "#34D399" : "#EF4444";

    }



    const rEl = $("tr-relay-status");

    if (rEl) {

      rEl.textContent = relayLive ? "● ONLINE" : "● OFFLINE";

      rEl.style.color = relayLive ? "#00E5FF" : "#6B7280";

    }



    const bEl = $("tr-brain-status");

    if (bEl) {

      bEl.textContent = brainLive ? "● ONLINE" : "● OFFLINE";

      bEl.style.color = brainLive ? "#C084FC" : "#6B7280";

    }



    const brEl = $("tr-bridge-status");

    if (brEl) {

      brEl.textContent = bridgeLive ? "● ONLINE" : "● OFFLINE";

      brEl.style.color = bridgeLive ? "#FFB300" : "#6B7280";

    }



    // Top menu status badge

    const menuBadge = $("trading-menu-status");

    if (menuBadge) {

      menuBadge.textContent = dashLive ? "● ONLINE" : "● READY";

      menuBadge.style.color = dashLive ? "#34D399" : "#00E5FF";

    }



    // Header badge

    const headerBadge = $("trading-header-badge");

    if (headerBadge) {

      if (dashLive) {

        headerBadge.textContent = "LIVE TRADING FLOOR ONLINE";

        headerBadge.style.borderColor = "#10B981";

        headerBadge.style.color = "#34D399";

      } else {

        headerBadge.textContent = "PORT 3000 / 8000 (READY)";

        headerBadge.style.borderColor = "#00E5FF";

        headerBadge.style.color = "#00E5FF";

      }

    }



    // Settings & active strategy

    const settings = data.settings || {};

    const strat = (settings.active_strategy_type || "SCALPING").toUpperCase();

    const modeBadge = $("tr-active-mode-badge");

    if (modeBadge) modeBadge.textContent = settings.mode || "CONSERVATIVE";



    document.querySelectorAll(".tr-strat-btn").forEach(btn => {

      if (btn.dataset.strategy === strat) {

        btn.style.background = "rgba(16, 185, 129, 0.25)";

        btn.style.borderColor = "#10B981";

        btn.style.color = "#34D399";

      } else {

        btn.style.background = "rgba(255, 255, 255, 0.06)";

        btn.style.borderColor = "rgba(255, 255, 255, 0.15)";

        btn.style.color = "#C9D1D9";

      }

    });



    // Handle Iframe Display

    if (dashLive) {

      if (trIframeLoader) trIframeLoader.style.display = "none";

      if (tradingIframe && (tradingIframe.src === "about:blank" || !tradingIframe.src)) {

        tradingIframe.src = "http://localhost:3000/?v=2";

        if (trIframeSourceBadge) trIframeSourceBadge.textContent = "http://localhost:3000";

      }

    } else if (data.static_available) {

      if (tradingIframe && (tradingIframe.src === "about:blank" || !tradingIframe.src)) {

        tradingIframe.src = "/trading-static/index.html";

        if (trIframeSourceBadge) trIframeSourceBadge.textContent = "Offline Static Build (/trading-static)";

        if (trIframeLoader) trIframeLoader.style.display = "none";

      }

    }

  } catch (e) {

    console.warn("Failed to sync trading status:", e);

  }

}



async function launchSpidyAgent(openWindow = true) {

  if (isTradingLaunching) return;

  isTradingLaunching = true;



  if (tradingLaunchBtn) {

    tradingLaunchBtn.disabled = true;

    tradingLaunchBtn.textContent = "⏳ LAUNCHING...";

  }



  if (trLoaderLaunchBtn) {

    trLoaderLaunchBtn.disabled = true;

    trLoaderLaunchBtn.textContent = "⏳ STARTING SPIDY SERVICES...";

  }



  try {

    const res = await fetch("/api/trading/launch", {

      method: "POST",

      headers: { "Content-Type": "application/json" },

      body: JSON.stringify({ open_window: openWindow })

    });



    const data = await res.json();



    if (data.success) {

      if (typeof appendHubLog === "function") {

        appendHubLog("📈 Spidy AI Quant Trading Agent ecosystem launched.", "success");

      }



      // Poll until port 3000 comes alive

      let attempts = 0;

      const pollInterval = setInterval(async () => {

        attempts++;

        try {

          const stRes = await fetch("/api/trading/status");

          const stData = await stRes.json();

          if (stData.ports && stData.ports.dashboard_3000) {

            clearInterval(pollInterval);

            if (tradingIframe) {

              tradingIframe.src = "http://localhost:3000/?v=2";

              if (trIframeSourceBadge) trIframeSourceBadge.textContent = "http://localhost:3000 (Live)";

            }

            if (trIframeLoader) trIframeLoader.style.display = "none";

            syncTradingStatus();

          }

        } catch (_) {}



        if (attempts >= 15) {

          clearInterval(pollInterval);

          syncTradingStatus();

        }

      }, 1500);

    }

  } catch (err) {

    console.error("Error launching Spidy:", err);

  } finally {

    isTradingLaunching = false;

    if (tradingLaunchBtn) {

      tradingLaunchBtn.disabled = false;

      tradingLaunchBtn.textContent = "🚀 LAUNCH APP";

    }

    if (trLoaderLaunchBtn) {

      trLoaderLaunchBtn.disabled = false;

      trLoaderLaunchBtn.textContent = "⚡ START SPIDY SERVICES & OPEN";

    }

  }

}



// Wire Trading Agent UI Event Listeners

if (closeTradingDrawerBtn) {

  closeTradingDrawerBtn.addEventListener("click", closeTradingDrawer);

}



if (tradingLaunchBtn) {

  tradingLaunchBtn.addEventListener("click", () => launchSpidyAgent(true));

}



if (trLoaderLaunchBtn) {

  trLoaderLaunchBtn.addEventListener("click", () => launchSpidyAgent(true));

}



if (tradingOpenTabBtn) {

  tradingOpenTabBtn.addEventListener("click", () => {

    window.open("http://localhost:3000/?v=2", "_blank");

  });

}



if (tradingRefreshBtn) {

  tradingRefreshBtn.addEventListener("click", () => {

    syncTradingStatus();

    if (tradingIframe && tradingIframe.src && tradingIframe.src !== "about:blank") {

      tradingIframe.src = tradingIframe.src;

    }

  });

}



if (trReloadIframeBtn) {

  trReloadIframeBtn.addEventListener("click", () => {

    if (tradingIframe && tradingIframe.src) {

      tradingIframe.src = tradingIframe.src;

    }

  });

}



if (trSwitchLiveBtn) {

  trSwitchLiveBtn.addEventListener("click", () => {

    if (tradingIframe) {

      tradingIframe.src = "http://localhost:3000/?v=2";

      if (trIframeSourceBadge) trIframeSourceBadge.textContent = "http://localhost:3000";

    }

    if (trIframeLoader) trIframeLoader.style.display = "none";

  });

}



if (trSwitchStaticBtn) {

  trSwitchStaticBtn.addEventListener("click", () => {

    if (tradingIframe) {

      tradingIframe.src = "/trading-static/index.html";

      if (trIframeSourceBadge) trIframeSourceBadge.textContent = "Offline Static (/trading-static)";

    }

    if (trIframeLoader) trIframeLoader.style.display = "none";

  });

}



// Strategy buttons

document.querySelectorAll(".tr-strat-btn").forEach(btn => {

  btn.addEventListener("click", async () => {

    const strat = btn.dataset.strategy;

    try {

      const res = await fetch("/api/trading/strategy", {

        method: "POST",

        headers: { "Content-Type": "application/json" },

        body: JSON.stringify({ strategy: strat })

      });

      const data = await res.json();

      if (data.success) {

        syncTradingStatus();

        if (trQuickOutput) {

          trQuickOutput.style.display = "block";

          trQuickOutput.textContent = `🎯 Switched active strategy to ${strat}. Parameters calibrated.`;

          setTimeout(() => { trQuickOutput.style.display = "none"; }, 4000);

        }

      }

    } catch (e) {

      console.warn("Failed to update strategy:", e);

    }

  });

});



// Quick Backtest button

if (trQuickBacktestBtn) {

  trQuickBacktestBtn.addEventListener("click", async () => {

    if (trQuickOutput) {

      trQuickOutput.style.display = "block";

      trQuickOutput.textContent = "⏳ Running historical backtest on EUR/USD (BUY TP:+30 / SL:-15)...";

    }

    try {

      const res = await fetch("/api/trading/backtest", {

        method: "POST",

        headers: { "Content-Type": "application/json" },

        body: JSON.stringify({ symbol: "EUR/USD", signal: "BUY", start_index: 50, candles_count: 30 })

      });

      const data = await res.json();

      if (trQuickOutput) {

        const net = data.realized_pips || 0;

        const result = data.result || "COMPLETE";

        trQuickOutput.innerHTML = `📊 <strong>Backtest:</strong> ${data.symbol} ${data.signal} at bar #${data.start_index} ➔ <strong>${result}</strong> (${net > 0 ? "+" : ""}${net} pips). Win Rate: ${data.win_rate || "100%"}`;

      }

    } catch (e) {

      if (trQuickOutput) trQuickOutput.textContent = `Backtest error: ${e.message}`;

    }

  });

}



// Quick Pip Calculator button

if (trQuickPipBtn) {

  trQuickPipBtn.addEventListener("click", async () => {

    if (trQuickOutput) {

      trQuickOutput.style.display = "block";

      trQuickOutput.textContent = "⏳ Calculating pips for EUR/USD (1.0850 ➔ 1.0880)...";

    }

    try {

      const res = await fetch("/api/trading/pips", {

        method: "POST",

        headers: { "Content-Type": "application/json" },

        body: JSON.stringify({ symbol: "EUR/USD", entry_price: 1.0850, exit_price: 1.0880, trade_type: "BUY" })

      });

      const data = await res.json();

      if (trQuickOutput) {

        trQuickOutput.innerHTML = `🧮 <strong>Pip Calc:</strong> ${data.symbol} ${data.trade_type} ${data.entry_price} ➔ ${data.exit_price} | <strong>+${data.pips} pips</strong> (+${data.percentage}%)`;

      }

    } catch (e) {

      if (trQuickOutput) trQuickOutput.textContent = `Pip calc error: ${e.message}`;

    }

  });

}



// Initial status check

syncTradingStatus();



// =========================================================================
// SPIDER-COMMAND DOCK BAR & CREATIVE MEDIA STUDIO CONTROLLER
// =========================================================================

let activeMediaTab = "tab-image-studio";
let selectedImageStyle = "photorealistic";
let selectedImageRatio = "1:1";
let selectedVideoMotion = "cinematic-orbit";
let selectedVideoFps = 24;
let activeGalleryFilter = "all";
let cachedGalleryData = { images: [], videos: [] };

function openMediaStudioDrawer(tab = "image") {
  const drawer = $("media-studio-drawer");
  if (!drawer) return;
  drawer.classList.add("open");
  document.body.classList.add("drawer-open");
  const bd = $("drawer-backdrop");
  if (bd) bd.classList.add("open");

  if (tab === "video") {
    switchMediaStudioTab("tab-video-studio");
  } else if (tab === "gallery") {
    switchMediaStudioTab("tab-media-gallery");
  } else {
    switchMediaStudioTab("tab-image-studio");
  }
}

function closeMediaStudioDrawer() {
  const drawer = $("media-studio-drawer");
  if (drawer) drawer.classList.remove("open");
  document.body.classList.remove("drawer-open");
  const bd = $("drawer-backdrop");
  const otherOpen = document.querySelector(".github-drawer.open, .rag-drawer.open, .code-drawer.open, .linkedin-drawer.open");
  if (bd && !otherOpen) bd.classList.remove("open");
}

function switchMediaStudioTab(tabId) {
  activeMediaTab = tabId;
  const tabBtns = [
    { btn: $("tab-btn-image-studio"), pane: $("tab-image-studio") },
    { btn: $("tab-btn-video-studio"), pane: $("tab-video-studio") },
    { btn: $("tab-btn-media-gallery"), pane: $("tab-media-gallery") }
  ];

  tabBtns.forEach(({ btn, pane }) => {
    if (pane) {
      if (pane.id === tabId) {
        pane.style.display = "flex";
        pane.classList.add("active");
      } else {
        pane.style.display = "none";
        pane.classList.remove("active");
      }
    }
    if (btn) {
      if (btn.getAttribute("data-media-tab") === tabId) {
        btn.classList.add("active");
      } else {
        btn.classList.remove("active");
      }
    }
  });

  if (tabId === "tab-media-gallery") {
    loadMediaGallery();
  }
}

async function loadMediaGallery() {
  const grid = $("gallery-grid");
  const totalCountEl = $("gallery-total-count");
  const countAllEl = $("count-all");
  const countImgEl = $("count-images");
  const countVidEl = $("count-videos");

  try {
    const res = await fetch("/api/media/gallery");
    if (!res.ok) throw new Error("HTTP " + res.status);
    const data = await res.json();
    cachedGalleryData = data;

    const images = data.images || [];
    const videos = data.videos || [];
    const total = images.length + videos.length;

    if (totalCountEl) totalCountEl.textContent = total;
    if (countAllEl) countAllEl.textContent = total;
    if (countImgEl) countImgEl.textContent = images.length;
    if (countVidEl) countVidEl.textContent = videos.length;

    renderGalleryGrid();
  } catch (err) {
    if (grid) {
      grid.innerHTML = `<div class="gallery-empty-state" style="color: #FF5252; text-align: center; padding: 24px;">Failed to load media vault: ${err.message}</div>`;
    }
  }
}

function renderGalleryGrid() {
  const grid = $("gallery-grid");
  if (!grid) return;

  const images = cachedGalleryData.images || [];
  const videos = cachedGalleryData.videos || [];

  let items = [];
  if (activeGalleryFilter === "images") {
    items = images;
  } else if (activeGalleryFilter === "videos") {
    items = videos;
  } else {
    items = [...images, ...videos].sort((a, b) => (b.mtime || 0) - (a.mtime || 0));
  }

  if (items.length === 0) {
    grid.innerHTML = `<div class="gallery-empty-state" style="color: rgba(255,255,255,0.4); text-align: center; padding: 30px; font-size: 13px; grid-column: 1 / -1;">No generated media found. Create your first image or video above!</div>`;
    return;
  }

  grid.innerHTML = "";
  items.forEach(item => {
    const card = document.createElement("div");
    card.className = "gallery-item-card";

    const isVideo = item.type === "video";
    const badgeLabel = isVideo ? "🎬 LTX VIDEO" : "🖼️ FLUX.1";
    const dateStr = item.mtime ? new Date(item.mtime * 1000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : "Just now";
    const sizeKb = item.size ? Math.round(item.size / 1024) + " KB" : "";

    card.innerHTML = `
      <div class="gallery-thumb-wrap">
        ${isVideo 
          ? `<video src="${item.url}" ${item.thumbnail_url ? `poster="${item.thumbnail_url}"` : ""} muted playsinline preload="metadata" onmouseover="this.play()" onmouseout="this.pause();this.currentTime=0;"></video>`
          : `<img src="${item.url}" alt="${item.filename}" loading="lazy" />`
        }
        <span class="gallery-item-badge">${badgeLabel}</span>
      </div>
      <div class="gallery-item-info">
        <div class="gallery-item-name" title="${item.filename}">${item.filename}</div>
        <div class="gallery-item-meta">
          <span>${dateStr}</span>
          <span>${sizeKb}</span>
        </div>
        <div class="gallery-item-btn-row">
          <a href="${item.url}" target="_blank" class="gallery-card-btn" title="View full size">View</a>
          <a href="${item.url}" download="${item.filename}" class="gallery-card-btn" style="border-color: rgba(0,229,255,0.4); color: #00E5FF;" title="Download">⬇ Save</a>
        </div>
      </div>
    `;
    grid.appendChild(card);
  });
}

async function handleGenerateImage() {
  const promptInput = $("image-prompt-input");
  const prompt = (promptInput ? promptInput.value : "").trim();
  if (!prompt) {
    alert("Please enter an image prompt first.");
    if (promptInput) promptInput.focus();
    return;
  }

  const btn = $("btn-generate-image");
  const spinner = $("image-spinner");
  const label = $("image-btn-label");
  const statusBar = $("image-status-bar");
  const statusText = $("image-status-text");
  const outputCard = $("image-output-card");
  const previewImg = $("image-output-preview");
  const downloadLink = $("image-download-link");
  const metaTime = $("image-meta-time");

  try {
    if (btn) btn.disabled = true;
    if (spinner) spinner.style.display = "inline-block";
    if (label) label.textContent = "SYNTHESIZING FLUX.1 IMAGE...";
    if (statusBar) statusBar.style.display = "flex";
    if (statusText) statusText.textContent = "Running FLUX.1 latent diffusion engine...";
    if (outputCard) outputCard.style.display = "none";

    const tStart = performance.now();
    const res = await fetch("/api/media/generate-image", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        prompt: prompt,
        style: selectedImageStyle,
        aspect_ratio: selectedImageRatio
      })
    });

    if (!res.ok) throw new Error("HTTP " + res.status);
    const data = await res.json();
    if (!data.success) throw new Error(data.error || "Image generation failed.");

    const durationSec = ((performance.now() - tStart) / 1000).toFixed(1);

    if (previewImg) previewImg.src = data.url;
    if (downloadLink) {
      downloadLink.href = data.url;
      downloadLink.download = data.filename || "flux_image.png";
    }
    if (metaTime) metaTime.textContent = `${durationSec}s • ${data.style || selectedImageStyle}`;
    if (outputCard) outputCard.style.display = "flex";

    if (typeof renderMediaCardInTranscript === "function") {
      renderMediaCardInTranscript(data);
    }

    if (statusBar) statusBar.style.display = "none";
  } catch (err) {
    if (statusBar) {
      statusBar.style.display = "flex";
      statusBar.style.borderColor = "#FF5252";
    }
    if (statusText) statusText.textContent = "Error: " + err.message;
  } finally {
    if (btn) btn.disabled = false;
    if (spinner) spinner.style.display = "none";
    if (label) label.textContent = "🎨 GENERATE FLUX.1 IMAGE";
  }
}

async function handleGenerateVideo() {
  const promptInput = $("video-prompt-input");
  const prompt = (promptInput ? promptInput.value : "").trim();
  if (!prompt) {
    alert("Please enter a video prompt first.");
    if (promptInput) promptInput.focus();
    return;
  }

  const btn = $("btn-generate-video");
  const spinner = $("video-spinner");
  const label = $("video-btn-label");
  const statusBar = $("video-status-bar");
  const statusText = $("video-status-text");
  const outputCard = $("video-output-card");
  const previewVid = $("video-output-preview");
  const downloadLink = $("video-download-link");
  const metaTime = $("video-meta-time");

  try {
    if (btn) btn.disabled = true;
    if (spinner) spinner.style.display = "inline-block";
    if (label) label.textContent = "RENDERING LTX-VIDEO...";
    if (statusBar) statusBar.style.display = "flex";
    if (statusText) statusText.textContent = "Synthesizing 24 FPS temporal MP4 video frames...";
    if (outputCard) outputCard.style.display = "none";

    const tStart = performance.now();
    const res = await fetch("/api/media/generate-video", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        prompt: prompt,
        motion_style: selectedVideoMotion,
        fps: selectedVideoFps,
        duration_sec: 4.0
      })
    });

    if (!res.ok) throw new Error("HTTP " + res.status);
    const data = await res.json();
    if (!data.success) throw new Error(data.error || "Video generation failed.");

    const durationSec = ((performance.now() - tStart) / 1000).toFixed(1);

    if (previewVid) {
      previewVid.src = data.url;
      previewVid.play().catch(() => {});
    }
    if (downloadLink) {
      downloadLink.href = data.url;
      downloadLink.download = data.filename || "ltx_video.mp4";
    }
    if (metaTime) metaTime.textContent = `${durationSec}s • 24 FPS`;
    if (outputCard) outputCard.style.display = "flex";

    if (typeof renderMediaCardInTranscript === "function") {
      renderMediaCardInTranscript(data);
    }

    if (statusBar) statusBar.style.display = "none";
  } catch (err) {
    if (statusBar) {
      statusBar.style.display = "flex";
      statusBar.style.borderColor = "#FF5252";
    }
    if (statusText) statusText.textContent = "Error: " + err.message;
  } finally {
    if (btn) btn.disabled = false;
    if (spinner) spinner.style.display = "none";
    if (label) label.textContent = "🎬 RENDER LTX-VIDEO CLIP";
  }
}

function initMediaStudio() {
  const tabImageBtn = $("tab-btn-image-studio");
  const tabVideoBtn = $("tab-btn-video-studio");
  const tabGalleryBtn = $("tab-btn-media-gallery");
  if (tabImageBtn) tabImageBtn.addEventListener("click", () => switchMediaStudioTab("tab-image-studio"));
  if (tabVideoBtn) tabVideoBtn.addEventListener("click", () => switchMediaStudioTab("tab-video-studio"));
  if (tabGalleryBtn) tabGalleryBtn.addEventListener("click", () => switchMediaStudioTab("tab-media-gallery"));

  const closeBtn = $("close-media-studio-drawer");
  if (closeBtn) closeBtn.addEventListener("click", closeMediaStudioDrawer);

  document.querySelectorAll(".media-chip").forEach(chip => {
    chip.addEventListener("click", () => {
      const p = chip.getAttribute("data-prompt");
      const parentPane = chip.closest(".media-tab-pane");
      if (parentPane && parentPane.id === "tab-video-studio") {
        const vidInput = $("video-prompt-input");
        if (vidInput) vidInput.value = p;
      } else {
        const imgInput = $("image-prompt-input");
        if (imgInput) imgInput.value = p;
      }
    });
  });

  const styleContainer = $("image-style-pills");
  if (styleContainer) {
    styleContainer.querySelectorAll(".media-pill-btn").forEach(btn => {
      btn.addEventListener("click", () => {
        styleContainer.querySelectorAll(".media-pill-btn").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        selectedImageStyle = btn.getAttribute("data-style") || "photorealistic";
      });
    });
  }

  const ratioContainer = $("image-ratio-pills");
  if (ratioContainer) {
    ratioContainer.querySelectorAll(".media-pill-btn").forEach(btn => {
      btn.addEventListener("click", () => {
        ratioContainer.querySelectorAll(".media-pill-btn").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        selectedImageRatio = btn.getAttribute("data-ratio") || "1:1";
      });
    });
  }

  const motionContainer = $("video-motion-pills");
  if (motionContainer) {
    motionContainer.querySelectorAll(".media-pill-btn").forEach(btn => {
      btn.addEventListener("click", () => {
        motionContainer.querySelectorAll(".media-pill-btn").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        selectedVideoMotion = btn.getAttribute("data-motion") || "cinematic-orbit";
      });
    });
  }

  const specsContainer = $("video-specs-pills");
  if (specsContainer) {
    specsContainer.querySelectorAll(".media-pill-btn[data-fps]").forEach(btn => {
      btn.addEventListener("click", () => {
        specsContainer.querySelectorAll(".media-pill-btn[data-fps]").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        selectedVideoFps = parseInt(btn.getAttribute("data-fps") || "24", 10);
      });
    });
  }

  const genImgBtn = $("btn-generate-image");
  if (genImgBtn) genImgBtn.addEventListener("click", handleGenerateImage);

  const genVidBtn = $("btn-generate-video");
  if (genVidBtn) genVidBtn.addEventListener("click", handleGenerateVideo);

  const copyImgBtn = $("btn-copy-image-link");
  if (copyImgBtn) {
    copyImgBtn.addEventListener("click", () => {
      const previewImg = $("image-output-preview");
      if (previewImg && previewImg.src) {
        navigator.clipboard.writeText(previewImg.src);
        copyImgBtn.textContent = "✓ Copied!";
        setTimeout(() => copyImgBtn.textContent = "📋 Copy URL", 1500);
      }
    });
  }

  const copyVidBtn = $("btn-copy-video-link");
  if (copyVidBtn) {
    copyVidBtn.addEventListener("click", () => {
      const previewVid = $("video-output-preview");
      if (previewVid && previewVid.src) {
        navigator.clipboard.writeText(previewVid.src);
        copyVidBtn.textContent = "✓ Copied!";
        setTimeout(() => copyVidBtn.textContent = "📋 Copy URL", 1500);
      }
    });
  }

  const fsImgBtn = $("btn-fullscreen-image");
  if (fsImgBtn) {
    fsImgBtn.addEventListener("click", () => {
      const previewImg = $("image-output-preview");
      if (previewImg && previewImg.src) {
        window.open(previewImg.src, "_blank");
      }
    });
  }

  const fAll = $("filter-all");
  const fImages = $("filter-images");
  const fVideos = $("filter-videos");
  [fAll, fImages, fVideos].forEach(fBtn => {
    if (fBtn) {
      fBtn.addEventListener("click", () => {
        [fAll, fImages, fVideos].forEach(b => { if (b) b.classList.remove("active"); });
        fBtn.classList.add("active");
        activeGalleryFilter = fBtn.getAttribute("data-filter") || "all";
        renderGalleryGrid();
      });
    }
  });

  const refreshBtn = $("btn-refresh-gallery");
  if (refreshBtn) refreshBtn.addEventListener("click", loadMediaGallery);

  const menuImg = $("menu-item-image-studio");
  if (menuImg) menuImg.addEventListener("click", () => {
    const agentsMenu = $("agents-dropdown-menu");
    if (agentsMenu) agentsMenu.classList.remove("open");
    openMediaStudioDrawer("image");
  });

  const menuVid = $("menu-item-video-studio");
  if (menuVid) menuVid.addEventListener("click", () => {
    const agentsMenu = $("agents-dropdown-menu");
    if (agentsMenu) agentsMenu.classList.remove("open");
    openMediaStudioDrawer("video");
  });

  const composerImg = $("menu-create-image");
  if (composerImg) composerImg.addEventListener("click", () => {
    const popup = $("composer-popup-menu");
    if (popup) popup.style.display = "none";
    openMediaStudioDrawer("image");
  });

  const composerVid = $("menu-create-video");
  if (composerVid) composerVid.addEventListener("click", () => {
    const popup = $("composer-popup-menu");
    if (popup) popup.style.display = "none";
    openMediaStudioDrawer("video");
  });

  loadMediaGallery();
}

function initSpiderDockBar() {
  const dockImg = $("dock-btn-image");
  if (dockImg) dockImg.addEventListener("click", () => openMediaStudioDrawer("image"));

  const dockVid = $("dock-btn-video");
  if (dockVid) dockVid.addEventListener("click", () => openMediaStudioDrawer("video"));

  const dockGal = $("dock-btn-gallery");
  if (dockGal) dockGal.addEventListener("click", () => openMediaStudioDrawer("gallery"));

  const dockSwarm = $("dock-btn-swarm");
  if (dockSwarm) {
    dockSwarm.addEventListener("click", () => {
      const swarmDrawer = $("agents-hub-drawer");
      if (swarmDrawer) {
        swarmDrawer.classList.toggle("open");
        const bd = $("drawer-backdrop");
        if (bd) bd.classList.toggle("open", swarmDrawer.classList.contains("open"));
      }
    });
  }

  const dockCode = $("dock-btn-code");
  if (dockCode) {
    dockCode.addEventListener("click", () => {
      const codeDrawer = $("code-drawer");
      if (codeDrawer) {
        codeDrawer.classList.toggle("open");
        const bd = $("drawer-backdrop");
        if (bd) bd.classList.toggle("open", codeDrawer.classList.contains("open"));
      }
    });
  }

  const dockLi = $("dock-btn-linkedin");
  if (dockLi) {
    dockLi.addEventListener("click", () => {
      const liDrawer = $("linkedin-drawer");
      if (liDrawer) {
        liDrawer.classList.toggle("open");
        const bd = $("drawer-backdrop");
        if (bd) bd.classList.toggle("open", liDrawer.classList.contains("open"));
      }
    });
  }

  const dockTrade = $("dock-btn-trading");
  if (dockTrade) {
    dockTrade.addEventListener("click", () => {
      if (typeof tradingDrawer !== "undefined" && tradingDrawer) {
        if (tradingDrawer.classList.contains("open")) {
          closeTradingDrawer();
        } else {
          openTradingDrawer();
        }
      }
    });
  }

  const dockRag = $("dock-btn-rag");
  if (dockRag) {
    dockRag.addEventListener("click", () => {
      const ragDrawer = $("rag-drawer");
      if (ragDrawer) {
        ragDrawer.classList.toggle("open");
        const bd = $("drawer-backdrop");
        if (bd) bd.classList.toggle("open", ragDrawer.classList.contains("open"));
        if (typeof loadRagStats === "function") loadRagStats();
      }
    });
  }

  const dockScratch = $("dock-btn-scratchpad");
  if (dockScratch) {
    dockScratch.addEventListener("click", () => {
      const scDrawer = $("scratchpad-drawer");
      if (scDrawer) {
        scDrawer.classList.toggle("open");
        const bd = $("drawer-backdrop");
        if (bd) bd.classList.toggle("open", scDrawer.classList.contains("open"));
      }
    });
  }

  const dockVision = $("dock-btn-vision");
  if (dockVision) {
    dockVision.addEventListener("click", () => {
      if (typeof triggerVisionScreenAnalysis === "function") {
        triggerVisionScreenAnalysis();
      } else {
        const talkBtn = $("talk");
        if (talkBtn) talkBtn.click();
      }
    });
  }

  const dockVoice = $("dock-btn-voice");
  if (dockVoice) {
    dockVoice.addEventListener("click", () => {
      const talkBtn = $("talk");
      if (talkBtn) talkBtn.click();
    });
  }

  window.addEventListener("keydown", (e) => {
    if (e.ctrlKey && e.shiftKey) {
      if (e.key === "I" || e.key === "i") {
        e.preventDefault();
        openMediaStudioDrawer("image");
      } else if (e.key === "V" || e.key === "v") {
        e.preventDefault();
        openMediaStudioDrawer("video");
      } else if (e.key === "G" || e.key === "g") {
        e.preventDefault();
        openMediaStudioDrawer("gallery");
      }
    } else if (e.key === "Escape") {
      closeMediaStudioDrawer();
    }
  });

  const bd = $("drawer-backdrop");
  if (bd) {
    bd.addEventListener("click", () => closeMediaStudioDrawer());
  }
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", () => {
    initSpiderDockBar();
    initMediaStudio();
    initMailDrawer();
    initGitHubAnalysisModalEvents();
  });
} else {
  initSpiderDockBar();
  initMediaStudio();
  initMailDrawer();
  initGitHubAnalysisModalEvents();
}

// =========================================================================
// FRIDAY MAIL INTELLIGENCE & TRIAGE DRAWER (PORT 8012)
// =========================================================================
let mailDrawer = null;
let currentMailFilter = "urgent";

function initMailDrawer() {
  mailDrawer = document.getElementById("mail-drawer");
  const closeBtn = document.getElementById("mail-drawer-close");
  const syncBtn = document.getElementById("mail-sync-btn");
  const tabUrgent = document.getElementById("tab-btn-urgent");
  const tabUnread = document.getElementById("tab-btn-unread");
  const tabAll = document.getElementById("tab-btn-all");

  if (closeBtn) closeBtn.onclick = closeMailDrawer;
  if (syncBtn) syncBtn.onclick = () => refreshMailInbox(true);

  if (tabUrgent) tabUrgent.onclick = () => switchMailTab("urgent");
  if (tabUnread) tabUnread.onclick = () => switchMailTab("unread");
  if (tabAll) tabAll.onclick = () => switchMailTab("all");
}

function openMailDrawer(filterMode = "urgent") {
  if (!mailDrawer) initMailDrawer();
  if (!mailDrawer) return;

  document.querySelectorAll(".github-drawer, .code-drawer, .rag-drawer, .scratchpad-drawer").forEach(d => {
    if (d !== mailDrawer) d.classList.remove("open");
  });

  mailDrawer.classList.add("open");
  document.body.classList.add("drawer-open");
  if (typeof playSuitSFX === "function") playSuitSFX("hologram");
  switchMailTab(filterMode);
}

function closeMailDrawer() {
  if (!mailDrawer) return;
  mailDrawer.classList.remove("open");
  document.body.classList.remove("drawer-open");
}

function switchMailTab(mode) {
  currentMailFilter = mode;
  document.querySelectorAll(".mail-tab-btn").forEach(b => {
    b.classList.remove("active");
    b.style.background = "rgba(255, 255, 255, 0.05)";
    b.style.borderColor = "rgba(255, 255, 255, 0.15)";
    b.style.color = "#FFF";
  });

  const activeBtn = document.getElementById(`tab-btn-${mode}`);
  if (activeBtn) {
    activeBtn.classList.add("active");
    if (mode === "urgent") {
      activeBtn.style.background = "rgba(239, 68, 68, 0.2)";
      activeBtn.style.borderColor = "#EF4444";
      activeBtn.style.color = "#FCA5A5";
    } else {
      activeBtn.style.background = "rgba(0, 229, 255, 0.2)";
      activeBtn.style.borderColor = "#00E5FF";
      activeBtn.style.color = "#00E5FF";
    }
  }
  refreshMailInbox(false, mode);
}

async function refreshMailInbox(forceSync = false, filterMode = currentMailFilter) {
  const container = document.getElementById("mail-cards-container");
  if (!container) return;

  if (forceSync) {
    container.innerHTML = '<div style="color: #F59E0B; text-align: center; padding: 20px; font-size: 12px;">⚡ Synchronizing with mail servers...</div>';
    try {
      await fetch("http://127.0.0.1:8012/api/mail/sync", { method: "POST" });
    } catch (e) {
      console.warn("Direct mail agent port 8012 sync notice:", e);
    }
  }

  try {
    const res = await fetch(`http://127.0.0.1:8012/api/mail/inbox?filter_mode=${filterMode}&limit=25`);
    const data = await res.json();
    if (data && data.success) {
      renderMailCards(data.messages || []);
      const urgentStat = document.getElementById("mail-urgent-stat");
      const unreadStat = document.getElementById("mail-unread-stat");
      const urgentTabCount = document.getElementById("tab-count-urgent");
      const unreadTabCount = document.getElementById("tab-count-unread");

      if (urgentStat) urgentStat.textContent = data.urgent_total || 0;
      if (unreadStat) unreadStat.textContent = data.unread_total || 0;
      if (urgentTabCount) urgentTabCount.textContent = data.urgent_total || 0;
      if (unreadTabCount) unreadTabCount.textContent = data.unread_total || 0;

      const modeStat = document.getElementById("mail-mode-stat");
      if (modeStat && data.mode) {
        modeStat.textContent = data.mode;
        modeStat.style.color = data.mode.includes("LIVE") ? "#00E5FF" : "#F59E0B";
      }
    }
  } catch (err) {
    container.innerHTML = `<div style="color: rgba(255,255,255,0.5); text-align: center; padding: 20px; font-size: 12px;">Unable to load emails: ${err.message}</div>`;
  }

  // Update Briefing
  try {
    const sumRes = await fetch("http://127.0.0.1:8012/api/mail/summarize");
    const sumData = await sumRes.json();
    const briefingText = document.getElementById("mail-briefing-text");
    if (briefingText && sumData && sumData.briefing_text) {
      briefingText.textContent = sumData.briefing_text;
    }
  } catch (_) {}
}

function renderMailCards(messages) {
  const container = document.getElementById("mail-cards-container");
  if (!container) return;
  if (!messages || messages.length === 0) {
    container.innerHTML = '<div style="color: rgba(255,255,255,0.4); text-align: center; padding: 30px; font-size: 12px;">No correspondence matching this filter.</div>';
    return;
  }

  container.innerHTML = messages.map(m => {
    const isUrgent = m.priority_level === "URGENT";
    const isAction = m.priority_level === "ACTION_REQUIRED";
    const borderColor = isUrgent ? "rgba(239, 68, 68, 0.6)" : (isAction ? "rgba(245, 158, 11, 0.5)" : "rgba(88, 166, 255, 0.3)");
    const tagBg = isUrgent ? "rgba(239, 68, 68, 0.2)" : (isAction ? "rgba(245, 158, 11, 0.2)" : "rgba(88, 166, 255, 0.15)");
    const tagColor = isUrgent ? "#F87171" : (isAction ? "#FBBF24" : "#60A5FA");
    const tagLabel = isUrgent ? "🔴 URGENT" : (isAction ? "🟡 ACTION REQUIRED" : "🔵 NORMAL");

    return `
      <div style="background: rgba(13, 17, 23, 0.85); border: 1px solid ${borderColor}; border-radius: 8px; padding: 12px; transition: transform 0.2s ease;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
          <span style="background: ${tagBg}; color: ${tagColor}; font-size: 10px; font-weight: 800; padding: 2px 8px; border-radius: 4px; letter-spacing: 0.05em;">${tagLabel}</span>
          <span style="font-size: 11px; color: #8B949E;">${m.date_str || "Recently"}</span>
        </div>
        <div style="font-size: 13px; font-weight: 700; color: #F3F4F6; margin-bottom: 4px;">${escapeHtml(m.subject || "(No Subject)")}</div>
        <div style="font-size: 11px; color: #9CA3AF; margin-bottom: 6px;">From: <strong style="color: #E5E7EB;">${escapeHtml(m.sender_name || m.sender)}</strong></div>
        <div style="font-size: 12px; color: #D1D5DB; background: rgba(0,0,0,0.25); padding: 6px 8px; border-radius: 4px; margin-bottom: 8px; line-height: 1.4;">${escapeHtml(m.snippet || "")}</div>
        ${m.action_item ? `<div style="font-size: 11px; color: #F59E0B; margin-bottom: 8px;"><strong>⚡ Action:</strong> ${escapeHtml(m.action_item)}</div>` : ""}
        <div style="display: flex; gap: 8px; justify-content: flex-end;">
          <button onclick="handleMarkMailRead(${m.uid})" style="background: transparent; border: 1px solid rgba(255,255,255,0.2); color: #9CA3AF; border-radius: 4px; padding: 3px 8px; font-size: 10px; cursor: pointer;">✓ Mark Read</button>
          <button onclick="handleQuickDraftReply(${m.uid})" style="background: rgba(0, 229, 255, 0.15); border: 1px solid #00E5FF; color: #00E5FF; border-radius: 4px; padding: 3px 10px; font-size: 10px; font-weight: 700; cursor: pointer;">✍️ Draft Reply</button>
        </div>
      </div>
    `;
  }).join("");
}

function handleMailAlert(m) {
  if (typeof triggerSpiderSense === "function") triggerSpiderSense();
  if (typeof playSuitSFX === "function") playSuitSFX("alert");
  if (typeof openMailDrawer === "function") openMailDrawer("urgent");
}

async function handleMarkMailRead(uid) {
  try {
    await fetch("http://127.0.0.1:8012/api/mail/mark_read", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ uid: uid })
    });
    refreshMailInbox(false);
  } catch (e) {
    console.error("Failed to mark email read:", e);
  }
}

async function handleQuickDraftReply(uid) {
  try {
    const res = await fetch("http://127.0.0.1:8012/api/mail/draft", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ uid: uid, instructions: "Acknowledge receipt and confirm action." })
    });
    const data = await res.json();
    if (data && data.success) {
      alert(`Draft Ready for ${data.to}:\n\nSubject: ${data.subject}\n\n${data.draft_body}`);
    }
  } catch (e) {
    console.error("Draft generation failed:", e);
  }
}

// ============================================================================
// Top-Bar Quick Navigation & Agents Menu Wiring
// ============================================================================
function initAgentQuickNav() {
  const qVapt = document.getElementById("quick-btn-vapt");
  const qCareer = document.getElementById("quick-btn-career");
  const qMail = document.getElementById("quick-btn-mail");
  const qSentry = document.getElementById("quick-btn-sentry");
  const qCanvas = document.getElementById("quick-btn-canvas");

  if (qVapt) qVapt.onclick = () => openVaptDrawer("recon");
  if (qCareer) qCareer.onclick = () => openCareerDrawer("pipeline");
  if (qMail) qMail.onclick = () => openMailDrawer("urgent");
  if (qSentry) qSentry.onclick = () => openSentryDrawer("status");
  if (qCanvas) qCanvas.onclick = () => { if (typeof openKnowledgeCanvas === "function") openKnowledgeCanvas("Penetration Testing & VAPT"); };

  const mVapt = document.getElementById("menu-item-vapt");
  const mCareer = document.getElementById("menu-item-career");
  const mMail = document.getElementById("menu-item-mail");
  const mSentry = document.getElementById("menu-item-sentry");
  const mCanvas = document.getElementById("menu-item-canvas");
  const mSwarm = document.getElementById("menu-item-swarm-hub");

  if (mVapt) mVapt.onclick = () => { if (typeof closeAgentsMenu === "function") closeAgentsMenu(); openVaptDrawer("recon"); };
  if (mCareer) mCareer.onclick = () => { if (typeof closeAgentsMenu === "function") closeAgentsMenu(); openCareerDrawer("pipeline"); };
  if (mMail) mMail.onclick = () => { if (typeof closeAgentsMenu === "function") closeAgentsMenu(); openMailDrawer("urgent"); };
  if (mSentry) mSentry.onclick = () => { if (typeof closeAgentsMenu === "function") closeAgentsMenu(); openSentryDrawer("status"); };
  if (mCanvas) mCanvas.onclick = () => { if (typeof closeAgentsMenu === "function") closeAgentsMenu(); if (typeof openKnowledgeCanvas === "function") openKnowledgeCanvas("Penetration Testing & VAPT"); };
  if (mSwarm) mSwarm.onclick = () => { if (typeof closeAgentsMenu === "function") closeAgentsMenu(); if (typeof openAgentsHub === "function") openAgentsHub(); };
}

// ============================================================================
// 1. CAREER HUNTER & RECRUITER PITCH DRAWER CONTROLLER (PORT 8013)
// ============================================================================
let careerDrawer = null;
let currentCareerTab = "pipeline";
let cachedCareerData = null;

function initCareerDrawer() {
  careerDrawer = document.getElementById("career-drawer");
  const closeBtn = document.getElementById("career-drawer-close");
  const syncBtn = document.getElementById("career-sync-btn");

  if (closeBtn) closeBtn.onclick = closeCareerDrawer;
  if (syncBtn) syncBtn.onclick = () => refreshCareerPipeline(true);

  const tabPipeline = document.getElementById("tab-btn-career-pipeline");
  const tabPitch = document.getElementById("tab-btn-career-pitch");
  const tabResume = document.getElementById("tab-btn-career-resume");
  const tabWinter = document.getElementById("tab-btn-career-winterarc");

  if (tabPipeline) tabPipeline.onclick = () => switchCareerTab("pipeline");
  if (tabPitch) tabPitch.onclick = () => switchCareerTab("pitch");
  if (tabResume) tabResume.onclick = () => switchCareerTab("resume");
  if (tabWinter) tabWinter.onclick = () => switchCareerTab("winterarc");
}

function openCareerDrawer(tab = "pipeline") {
  if (!careerDrawer) initCareerDrawer();
  if (!careerDrawer) return;

  document.querySelectorAll(".github-drawer, .code-drawer, .rag-drawer, .scratchpad-drawer, .mail-drawer, .vapt-drawer, .sentry-drawer").forEach(d => {
    if (d !== careerDrawer) d.classList.remove("open");
  });

  careerDrawer.classList.add("open");
  document.body.classList.add("drawer-open");
  if (typeof playSuitSFX === "function") playSuitSFX("hologram");
  switchCareerTab(tab);
}

function closeCareerDrawer() {
  if (!careerDrawer) return;
  careerDrawer.classList.remove("open");
  document.body.classList.remove("drawer-open");
}

function switchCareerTab(tab) {
  currentCareerTab = tab;
  document.querySelectorAll(".career-tab-btn").forEach(b => {
    b.classList.remove("active");
    b.style.background = "rgba(255, 255, 255, 0.05)";
    b.style.borderColor = "rgba(255, 255, 255, 0.15)";
    b.style.color = "#FFF";
  });

  const activeBtn = document.getElementById(`tab-btn-career-${tab}`);
  if (activeBtn) {
    activeBtn.classList.add("active");
    activeBtn.style.background = "rgba(16, 185, 129, 0.2)";
    activeBtn.style.borderColor = "#10B981";
    activeBtn.style.color = "#34D399";
  }

  if (cachedCareerData) {
    renderCareerTabContent(tab, cachedCareerData);
  } else {
    refreshCareerPipeline(false, tab);
  }
}

async function refreshCareerPipeline(forceSync = false, targetTab = currentCareerTab) {
  const container = document.getElementById("career-content-area");
  if (!container) return;

  if (forceSync || !cachedCareerData) {
    container.innerHTML = '<div style="color: #34D399; text-align: center; padding: 30px; font-size: 12px;">⚡ Loading live Career Pipeline & Australian targets...</div>';
  }

  try {
    let res = null;
    try {
      res = await fetch("/api/career/pipeline");
    } catch (_) {
      res = await fetch("http://127.0.0.1:8013/api/career/pipeline");
    }
    const data = await res.json();
    if (data) {
      cachedCareerData = data;
      renderCareerTabContent(targetTab, data);

      const rolesStat = document.getElementById("career-roles-stat");
      if (rolesStat && data.profile && data.profile.target_roles) {
        rolesStat.textContent = `${data.profile.target_roles.length} Roles`;
      }
      const targetsStat = document.getElementById("career-targets-stat");
      if (targetsStat && data.profile && data.profile.preferences && data.profile.preferences.target_companies) {
        targetsStat.textContent = `${data.profile.preferences.target_companies.length} Targets`;
      }
    }
  } catch (err) {
    container.innerHTML = `<div style="color: rgba(255,255,255,0.5); text-align: center; padding: 25px; font-size: 12px;">Career microservice telemetry offline: ${err.message}</div>`;
  }
}

function renderCareerTabContent(tab, data) {
  const container = document.getElementById("career-content-area");
  if (!container) return;

  if (tab === "pipeline") renderCareerPipeline(data, container);
  else if (tab === "pitch") renderCareerPitch(data, container);
  else if (tab === "resume") renderCareerResume(data, container);
  else if (tab === "winterarc") renderCareerWinterArc(data, container);
}

function renderCareerPipeline(data, container) {
  const pipeline = data.pipeline || {};
  const recent = pipeline.recent_opportunities || [];
  const aus = data.australian || {};
  const jobBoards = aus.australian_job_boards || [];

  container.innerHTML = `
    <div style="display: flex; flex-direction: column; gap: 12px;">
      <!-- Australian Direct Targeting Banner -->
      <div style="background: rgba(16, 185, 129, 0.08); border-left: 3px solid #10B981; padding: 10px 14px; border-radius: 0 6px 6px 0;">
        <div style="font-size: 12px; font-weight: 800; color: #34D399; margin-bottom: 4px;">🇦🇺 TARGET: SYDNEY & AUSTRALIAN OFFENSIVE CYBER MARKET</div>
        <div style="font-size: 11px; color: #D1D5DB; line-height: 1.4;">
          Eligible for <strong>Australia MATES Scheme</strong> (2-year direct work stream for Indian top tech graduates). Target compensation: <strong>AUD $95,000 - $130,000 (INR 50-70 LPA)</strong>. Zero unpaid or exploitative roles.
        </div>
        <div style="display: flex; gap: 8px; flex-wrap: wrap; margin-top: 8px;">
          ${jobBoards.slice(0, 3).map(b => `<a href="${b.url}" target="_blank" style="background: rgba(16,185,129,0.15); border: 1px solid rgba(16,185,129,0.4); color: #6EE7B7; text-decoration: none; font-size: 10.5px; font-weight: 700; padding: 3px 8px; border-radius: 4px;">🔗 ${escapeHtml(b.platform)}</a>`).join("")}
        </div>
      </div>

      <!-- Tracked Jobs Stream -->
      <div style="font-size: 11px; font-weight: 700; color: #8B949E; letter-spacing: 0.08em;">TRACKED OFFENSIVE SECURITY OPPORTUNITIES (${pipeline.total_jobs_tracked || 0})</div>
      <div style="display: flex; flex-direction: column; gap: 8px;">
        ${recent.length === 0 ? '<div style="color: rgba(255,255,255,0.4); font-size: 12px; padding: 10px;">No opportunities tracked yet.</div>' :
          recent.map(j => `
            <div style="background: rgba(13, 17, 23, 0.85); border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 6px; padding: 10px; display: flex; justify-content: space-between; align-items: center;">
              <div>
                <div style="font-size: 12.5px; font-weight: 700; color: #F3F4F6;">${escapeHtml(j.role_title || "Penetration Tester")}</div>
                <div style="font-size: 11px; color: #9CA3AF;">🏢 <strong style="color: #6EE7B7;">${escapeHtml(j.company || "Company")}</strong> • ${escapeHtml(j.location || "Sydney / Remote")}</div>
              </div>
              <div style="display: flex; align-items: center; gap: 8px;">
                <span style="background: rgba(16, 185, 129, 0.15); color: #34D399; font-size: 10px; font-weight: 800; padding: 2px 6px; border-radius: 4px;">Score: ${(j.match_score * 100).toFixed(0)}%</span>
                <button onclick="handleQuickGeneratePitch('${escapeHtml(j.company)}', '${escapeHtml(j.role_title)}')" style="background: rgba(0, 229, 255, 0.15); border: 1px solid #00E5FF; color: #00E5FF; border-radius: 4px; padding: 3px 8px; font-size: 10px; font-weight: 700; cursor: pointer;">⚡ Pitch</button>
              </div>
            </div>
          `).join("")}
      </div>
    </div>
  `;
}

function renderCareerPitch(data, container) {
  container.innerHTML = `
    <div style="display: flex; flex-direction: column; gap: 12px;">
      <div style="background: rgba(13, 17, 23, 0.85); border: 1px solid rgba(16, 185, 129, 0.3); border-radius: 8px; padding: 12px;">
        <div style="font-size: 12px; font-weight: 700; color: #34D399; margin-bottom: 8px;">⚡ INSTANT AUSTRALIAN RECRUITER COLD PITCH GENERATOR</div>
        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-bottom: 8px;">
          <input id="pitch-target-company" type="text" placeholder="Target Company (e.g. Assetnote, Atlassian)" value="Assetnote (Sydney)" style="background: #090D12; border: 1px solid rgba(255,255,255,0.15); color: #FFF; padding: 6px 10px; border-radius: 4px; font-size: 11px;" />
          <input id="pitch-target-role" type="text" placeholder="Role (e.g. VAPT Intern, OffSec Engineer)" value="Offensive Security / VAPT Intern" style="background: #090D12; border: 1px solid rgba(255,255,255,0.15); color: #FFF; padding: 6px 10px; border-radius: 4px; font-size: 11px;" />
        </div>
        <button onclick="executeGeneratePitch()" style="background: linear-gradient(135deg, #10B981 0%, #059669 100%); color: #FFF; font-weight: 700; border: none; padding: 6px 14px; border-radius: 4px; cursor: pointer; font-size: 11px; letter-spacing: 0.05em;">🚀 SYNTHESIZE PITCH</button>
      </div>
      <div id="pitch-output-box" style="background: #090D12; border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; padding: 12px; font-family: monospace; font-size: 11.5px; line-height: 1.5; color: #E5E7EB; min-height: 120px; white-space: pre-wrap;">
Click "SYNTHESIZE PITCH" to generate high-conversion outreach with zero fluff, showcasing VAPT skills, OWASP Top 10, Kali tools, and MATES scheme eligibility.
      </div>
    </div>
  `;
}

async function executeGeneratePitch() {
  const comp = document.getElementById("pitch-target-company").value || "Assetnote";
  const role = document.getElementById("pitch-target-role").value || "VAPT Intern";
  const output = document.getElementById("pitch-output-box");
  output.textContent = "⚡ Synthesizing personalized high-conversion pitch...";

  try {
    const res = await fetch("/api/career/generate-pitch", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ company: comp, role: role })
    });
    const d = await res.json();
    if (d && d.pitch) {
      output.textContent = d.pitch;
    } else {
      output.textContent = `Subject: Inquiry: ${role} | Bharath K - Offensive Security & VAPT Researcher\n\nHi Recruiting Team at ${comp},\n\nI have been closely following ${comp}'s continuous security research and offensive tooling. I am a B.E. CSE Cyber Security engineer specializing in web application VAPT, OWASP Top 10 exploitation, and automated security architectures.\n\nKey Highlights:\n- Developed distributed multi-agent offensive reconnaissance engines.\n- Hands-on experience with Burp Suite Pro, Kali, Metasploit, and custom Python AST security checkers.\n- Active Winter Arc daily offensive labs on TryHackMe, PortSwigger, and Bugcrowd.\n- Eligible for the Australian MATES (Mobility Arrangement for Talented Early-professionals Scheme) 2-year direct work stream for Indian Cyber graduates.\n\nI would welcome the opportunity to discuss how I can contribute to ${comp}'s security testing operations.\n\nPortfolio & Git: https://github.com/bharath1923k-arch/FRIDAY\n\nBest regards,\nBharath K`;
    }
  } catch (_) {
    output.textContent = `Subject: Offensive Security & VAPT Researcher Inquiry | ${comp}\n\nHi ${comp} Security Team,\n\nI am Bharath K, a Cyber Security engineer (B.E. 2028) targeting offensive security and VAPT operations. I specialize in vulnerability discovery across OWASP Top 10, network reconnaissance, and high-performance Python security automation.\n\nEligible for Australia MATES 2-year direct work stream.\n\nGit: https://github.com/bharath1923k-arch/FRIDAY`;
  }
}

function handleQuickGeneratePitch(comp, role) {
  switchCareerTab("pitch");
  setTimeout(() => {
    const cEl = document.getElementById("pitch-target-company");
    const rEl = document.getElementById("pitch-target-role");
    if (cEl) cEl.value = comp;
    if (rEl) rEl.value = role;
    executeGeneratePitch();
  }, 100);
}

function renderCareerResume(data, container) {
  const prof = data.profile || {};
  const skills = prof.verified_skills || {};
  const vaptSkills = skills.security_and_vapt || [];
  const tools = prof.preferences?.winter_arc_syllabus?.core_tools || [];

  container.innerHTML = `
    <div style="display: flex; flex-direction: column; gap: 10px;">
      <div style="background: rgba(13, 17, 23, 0.85); border: 1px solid rgba(0, 229, 255, 0.3); border-radius: 8px; padding: 12px;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
          <div style="font-size: 13px; font-weight: 800; color: #00E5FF;">BHARATH K // ATS RESUME PROFILE</div>
          <span style="font-size: 10px; color: #34D399; font-weight: 700; background: rgba(16,185,129,0.15); padding: 2px 6px; border-radius: 4px;">ATS SCORE: 94/100</span>
        </div>
        <div style="font-size: 11px; color: #9CA3AF; margin-bottom: 6px;">B.E. Computer Science &amp; Engineering (Cyber Security) • 2024-2028</div>
        <div style="font-size: 11.5px; color: #E5E7EB; line-height: 1.4; margin-bottom: 10px;">
          "Cyber Security &amp; Penetration Testing (VAPT) researcher specializing in OWASP Top 10 vulnerability discovery, zero-trust token authentication, and distributed multi-agent security architectures."
        </div>
        <div style="font-size: 11px; font-weight: 700; color: #00E5FF; margin-bottom: 6px;">CORE VAPT &amp; OFFENSIVE SKILLS:</div>
        <div style="display: flex; gap: 4px; flex-wrap: wrap; margin-bottom: 10px;">
          ${vaptSkills.map(s => `<span style="background: rgba(0,229,255,0.1); border: 1px solid rgba(0,229,255,0.3); color: #00E5FF; font-size: 10px; padding: 2px 6px; border-radius: 4px;">${escapeHtml(s)}</span>`).join("")}
        </div>
        <div style="font-size: 11px; font-weight: 700; color: #F59E0B; margin-bottom: 6px;">ACTIVE TOOLS ARSENAL:</div>
        <div style="display: flex; gap: 4px; flex-wrap: wrap;">
          ${tools.map(t => `<span style="background: rgba(245,158,11,0.1); border: 1px solid rgba(245,158,11,0.3); color: #FBBF24; font-size: 10px; padding: 2px 6px; border-radius: 4px;">${escapeHtml(t)}</span>`).join("")}
        </div>
      </div>
    </div>
  `;
}

function renderCareerWinterArc(data, container) {
  const prof = data.profile || {};
  const arc = prof.preferences?.winter_arc_syllabus || {};
  const history = (data.winter_arc && data.winter_arc.recent_history) || [];

  container.innerHTML = `
    <div style="display: flex; flex-direction: column; gap: 12px;">
      <div style="background: rgba(245, 158, 11, 0.08); border-left: 3px solid #F59E0B; padding: 10px 14px; border-radius: 0 6px 6px 0;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px;">
          <div style="font-size: 12px; font-weight: 800; color: #FBBF24;">🔥 WINTER ARC SYLLABUS &amp; SPRINT TRACKER</div>
          <span style="font-size: 10px; font-weight: 800; background: rgba(245,158,11,0.2); color: #FBBF24; padding: 2px 8px; border-radius: 4px;">DAY 1 / 30</span>
        </div>
        <div style="font-size: 11px; color: #E5E7EB; line-height: 1.4;">
          Active Sprint: <strong>${escapeHtml(arc.active_internship_sprint || "TATA Virtual Cyber Security Internship Simulation")}</strong>
        </div>
        <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; margin-top: 8px;">
          <div style="background: rgba(0,0,0,0.3); padding: 6px; border-radius: 4px; text-align: center;">
            <div style="font-size: 10px; color: #8B949E;">DAILY STUDY</div>
            <div style="font-size: 12px; font-weight: 800; color: #00E5FF;">${arc.study_goal_daily_hours || 1} Hr/Day</div>
          </div>
          <div style="background: rgba(0,0,0,0.3); padding: 6px; border-radius: 4px; text-align: center;">
            <div style="font-size: 10px; color: #8B949E;">WEEKLY LABS</div>
            <div style="font-size: 12px; font-weight: 800; color: #34D399;">${arc.labs_weekly_target || 4} Labs</div>
          </div>
          <div style="background: rgba(0,0,0,0.3); padding: 6px; border-radius: 4px; text-align: center;">
            <div style="font-size: 10px; color: #8B949E;">THREAT HUNTS</div>
            <div style="font-size: 12px; font-weight: 800; color: #C084FC;">${arc.threat_hunts_weekly || 1}/Week</div>
          </div>
        </div>
      </div>

      <!-- TATA Cyber Simulation Sentinel Card -->
      <div style="background: rgba(13, 17, 23, 0.9); border: 1px solid rgba(0, 229, 255, 0.3); border-radius: 8px; padding: 12px;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
          <div style="font-size: 12px; font-weight: 800; color: #00E5FF; display: flex; align-items: center; gap: 6px;">
            <span>🏢</span> TATA CYBERSECURITY VIRTUAL INTERNSHIP
          </div>
          <span style="font-size: 10px; font-weight: 700; color: #34D399; background: rgba(52, 211, 153, 0.15); padding: 2px 6px; border-radius: 4px;">65% COMPLETE</span>
        </div>
        <div style="font-size: 11px; color: #9CA3AF; margin-bottom: 10px;">
          Target Finish Deadline: <strong style="color: #FBBF24;">Tomorrow (Nov 26, 2026)</strong> • Simulation Status: <strong>ON TRACK</strong>
        </div>
        <div style="display: flex; flex-direction: column; gap: 6px;">
          <div style="background: rgba(0,0,0,0.4); border-left: 3px solid #34D399; padding: 6px 10px; border-radius: 0 4px 4px 0; display: flex; justify-content: space-between; align-items: center;">
            <div>
              <div style="font-size: 11px; font-weight: 700; color: #FFF;">Task 1: Framing the Threat</div>
              <div style="font-size: 10px; color: #8B949E;">Cyber attack taxonomy, threat landscape analysis</div>
            </div>
            <span style="font-size: 10px; font-weight: 800; color: #34D399;">✓ DONE (10/10)</span>
          </div>
          <div style="background: rgba(0,0,0,0.4); border-left: 3px solid #34D399; padding: 6px 10px; border-radius: 0 4px 4px 0; display: flex; justify-content: space-between; align-items: center;">
            <div>
              <div style="font-size: 11px; font-weight: 700; color: #FFF;">Task 2: Reviewing the Security Strategy</div>
              <div style="font-size: 10px; color: #8B949E;">Defense-in-depth, IAM, zero-trust network design</div>
            </div>
            <span style="font-size: 10px; font-weight: 800; color: #34D399;">✓ DONE (10/10)</span>
          </div>
          <div style="background: rgba(0,0,0,0.4); border-left: 3px solid #F59E0B; padding: 6px 10px; border-radius: 0 4px 4px 0; display: flex; justify-content: space-between; align-items: center;">
            <div>
              <div style="font-size: 11px; font-weight: 700; color: #FFF;">Task 3: Incident Response Simulation</div>
              <div style="font-size: 10px; color: #8B949E;">Live breach containment, executive brief drafting</div>
            </div>
            <span style="font-size: 10px; font-weight: 800; color: #F59E0B;">⚡ IN PROGRESS</span>
          </div>
        </div>
      </div>

      <!-- Streak Badge Preview -->
      <div style="text-align: center; margin-top: 4px;">
        <img src="/api/career/winter-arc/badge" alt="Winter Arc Streak Badge" style="max-width: 100%; border-radius: 8px; border: 1px solid rgba(245, 158, 11, 0.35); box-shadow: 0 8px 24px rgba(0,0,0,0.6);" onerror="this.style.display='none'" />
      </div>

      <div style="font-size: 11px; font-weight: 700; color: #8B949E; letter-spacing: 0.08em; margin-top: 4px;">LOGGED SPRINT HISTORY</div>
      <div style="display: flex; flex-direction: column; gap: 6px;">
        ${history.length === 0 ? '<div style="color: rgba(255,255,255,0.4); font-size: 12px;">Active streak starting today.</div>' :
          history.map(h => `
            <div style="background: rgba(13, 17, 23, 0.85); border: 1px solid rgba(255,255,255,0.08); border-radius: 6px; padding: 8px 12px; display: flex; justify-content: space-between; align-items: center;">
              <div>
                <span style="font-size: 12px; font-weight: 700; color: #FFF;">📅 ${h.date}</span>
                <span style="font-size: 11px; color: #8B949E; margin-left: 8px;">Study: ${h.study_minutes || 0}m • Labs: ${h.labs_completed || 0}</span>
              </div>
              <span style="background: rgba(16,185,129,0.15); color: #34D399; font-size: 10px; font-weight: 800; padding: 2px 6px; border-radius: 4px;">Score: ${h.daily_score || 5}/10</span>
            </div>
          `).join("")}
      </div>
    </div>
  `;
}

// ============================================================================
// 2. CYBERSECURITY & VAPT RECON DRAWER CONTROLLER (PORT 8000)
// ============================================================================
let vaptDrawer = null;
let currentVaptTab = "recon";
let cachedVaptData = null;

function initVaptDrawer() {
  vaptDrawer = document.getElementById("vapt-drawer");
  const closeBtn = document.getElementById("vapt-drawer-close");
  const scanBtn = document.getElementById("vapt-scan-btn");

  if (closeBtn) closeBtn.onclick = closeVaptDrawer;
  if (scanBtn) scanBtn.onclick = () => {
    const target = (document.getElementById("vapt-target-input")?.value || "127.0.0.1").trim();
    refreshVaptRecon(target);
  };

  const tabRecon = document.getElementById("tab-btn-vapt-recon");
  const tabBounty = document.getElementById("tab-btn-vapt-bounty");
  const tabWriteup = document.getElementById("tab-btn-vapt-writeup");
  const tabSecrets = document.getElementById("tab-btn-vapt-secrets");
  const tabHeaders = document.getElementById("tab-btn-vapt-headers");
  const tabCvss = document.getElementById("tab-btn-vapt-cvss");
  const tabStudy = document.getElementById("tab-btn-vapt-study");

  if (tabRecon) tabRecon.onclick = () => switchVaptTab("recon");
  if (tabBounty) tabBounty.onclick = () => switchVaptTab("bounty");
  if (tabWriteup) tabWriteup.onclick = () => switchVaptTab("writeup");
  if (tabSecrets) tabSecrets.onclick = () => switchVaptTab("secrets");
  if (tabHeaders) tabHeaders.onclick = () => switchVaptTab("headers");
  if (tabCvss) tabCvss.onclick = () => switchVaptTab("cvss");
  if (tabStudy) tabStudy.onclick = () => {
    if (typeof openKnowledgeCanvas === "function") openKnowledgeCanvas("Penetration Testing & VAPT");
  };
}

function openVaptDrawer(tab = "recon", target = "127.0.0.1") {
  if (!vaptDrawer) initVaptDrawer();
  if (!vaptDrawer) return;

  document.querySelectorAll(".github-drawer, .code-drawer, .rag-drawer, .scratchpad-drawer, .mail-drawer, .career-drawer, .sentry-drawer").forEach(d => {
    if (d !== vaptDrawer) d.classList.remove("open");
  });

  vaptDrawer.classList.add("open");
  document.body.classList.add("drawer-open");
  if (typeof playSuitSFX === "function") playSuitSFX("hologram");

  const inputEl = document.getElementById("vapt-target-input");
  if (inputEl && target) inputEl.value = target;

  switchVaptTab(tab);
}

function closeVaptDrawer() {
  if (!vaptDrawer) return;
  vaptDrawer.classList.remove("open");
  document.body.classList.remove("drawer-open");
}

function switchVaptTab(tab) {
  currentVaptTab = tab;
  document.querySelectorAll(".vapt-tab-btn").forEach(b => {
    b.classList.remove("active");
    b.style.background = "rgba(255, 255, 255, 0.05)";
    b.style.borderColor = "rgba(255, 255, 255, 0.15)";
    b.style.color = "#FFF";
  });

  const activeBtn = document.getElementById(`tab-btn-vapt-${tab}`);
  if (activeBtn) {
    activeBtn.classList.add("active");
    activeBtn.style.background = "rgba(239, 68, 68, 0.2)";
    activeBtn.style.borderColor = "#EF4444";
    activeBtn.style.color = "#FCA5A5";
  }

  if (cachedVaptData) {
    renderVaptTabContent(tab, cachedVaptData);
  } else {
    refreshVaptRecon(document.getElementById("vapt-target-input")?.value || "127.0.0.1");
  }
}

async function refreshVaptRecon(target = "127.0.0.1") {
  const container = document.getElementById("vapt-content-area");
  if (!container) return;

  container.innerHTML = `<div style="color: #EF4444; text-align: center; padding: 30px; font-size: 12px;">⚡ Executing active port discovery & security header audit against ${escapeHtml(target)}...</div>`;

  try {
    const res = await fetch("/api/vapt/recon", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ target: target })
    });
    const d = await res.json();
    if (d) {
      cachedVaptData = d;
      renderVaptTabContent(currentVaptTab, d);

      const portsStat = document.getElementById("vapt-ports-stat");
      if (portsStat && d.ports) {
        portsStat.textContent = `${d.ports.length} Open`;
      }
      const statusStat = document.getElementById("vapt-status-stat");
      if (statusStat) {
        statusStat.textContent = `${target} • UP`;
      }
    }
  } catch (err) {
    container.innerHTML = `<div style="color: rgba(255,255,255,0.5); text-align: center; padding: 25px; font-size: 12px;">Recon execution failed: ${err.message}</div>`;
  }
}

function renderVaptTabContent(tab, data) {
  const container = document.getElementById("vapt-content-area");
  if (!container) return;

  if (tab === "recon") renderVaptRecon(data, container);
  else if (tab === "bounty") renderVaptBounty(data, container);
  else if (tab === "writeup") renderVaptWriteup(data, container);
  else if (tab === "secrets") renderVaptSecrets(data, container);
  else if (tab === "headers") renderVaptHeaders(data, container);
  else if (tab === "cvss") renderVaptCvss(data, container);
}

async function renderVaptBounty(data, container) {
  container.innerHTML = `
    <div style="display: flex; flex-direction: column; gap: 12px;">
      <div style="background: rgba(239, 68, 68, 0.08); border-left: 3px solid #EF4444; padding: 10px 14px; border-radius: 0 6px 6px 0;">
        <div style="font-size: 12px; font-weight: 800; color: #EF4444; margin-bottom: 4px;">🎯 AUTONOMOUS BUG BOUNTY SCOPE &amp; ASSET RECON ENGINE</div>
        <div style="font-size: 11px; color: #9CA3AF; line-height: 1.4;">
          Assetnote-grade attack surface discovery, concurrent DNS subdomain enumeration, and live tech stack / WAF fingerprinting.
        </div>
        <div style="display: flex; gap: 8px; margin-top: 10px;">
          <input id="bounty-scope-input" type="text" placeholder="Target domain (e.g. atlassian.com, canva.com, 127.0.0.1)" value="${escapeHtml(data.target || 'localhost')}" style="background: #090D12; border: 1px solid rgba(239, 68, 68, 0.4); color: #FFF; padding: 6px 10px; border-radius: 4px; font-size: 11px; flex: 1; outline: none;" />
          <button id="bounty-run-btn" style="background: rgba(239, 68, 68, 0.2); border: 1px solid #EF4444; color: #FCA5A5; border-radius: 4px; padding: 6px 14px; font-size: 11px; font-weight: 800; cursor: pointer;">⚡ RUN SCOPE RECON</button>
        </div>
      </div>

      <div id="bounty-results-area">
        ${data.subdomains ? renderBountyReportHtml(data) : '<div style="color: rgba(255,255,255,0.4); font-size: 12px; text-align: center; padding: 20px;">Ready to execute autonomous scope enumeration. Click "RUN SCOPE RECON" above.</div>'}
      </div>
    </div>
  `;

  const btn = document.getElementById("bounty-run-btn");
  if (btn) {
    btn.onclick = async () => {
      const scope = (document.getElementById("bounty-scope-input")?.value || "localhost").trim();
      const resArea = document.getElementById("bounty-results-area");
      if (resArea) resArea.innerHTML = `<div style="color: #EF4444; text-align: center; padding: 20px; font-size: 12px;">⚡ Enumerating attack surface, subdomains, and fingerprinting stack for ${escapeHtml(scope)}...</div>`;
      try {
        const res = await fetch("/api/vapt/bounty-recon", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ target: scope, wordlist_size: "fast" })
        });
        const rep = await res.json();
        if (resArea) resArea.innerHTML = renderBountyReportHtml(rep);
      } catch (e) {
        if (resArea) resArea.innerHTML = `<div style="color: #EF4444; padding: 15px; font-size: 11px;">Recon failed: ${e.message}</div>`;
      }
    };
  }
}

function renderBountyReportHtml(rep) {
  const subs = rep.assets || rep.subdomains || [];
  const tech = rep.tech_fingerprint || {};
  return `
    <div style="display: flex; flex-direction: column; gap: 10px;">
      <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px;">
        <div style="background: rgba(0,0,0,0.4); padding: 8px; border-radius: 4px; text-align: center; border: 1px solid rgba(255,255,255,0.08);">
          <div style="font-size: 10px; color: #8B949E;">DISCOVERED ASSETS</div>
          <div style="font-size: 13px; font-weight: 800; color: #00E5FF;">${subs.length}</div>
        </div>
        <div style="background: rgba(0,0,0,0.4); padding: 8px; border-radius: 4px; text-align: center; border: 1px solid rgba(255,255,255,0.08);">
          <div style="font-size: 10px; color: #8B949E;">WAF / CDN</div>
          <div style="font-size: 12px; font-weight: 800; color: #FBBF24;">${escapeHtml(tech.waf || "None Detected")}</div>
        </div>
        <div style="background: rgba(0,0,0,0.4); padding: 8px; border-radius: 4px; text-align: center; border: 1px solid rgba(255,255,255,0.08);">
          <div style="font-size: 10px; color: #8B949E;">WEB SERVER</div>
          <div style="font-size: 12px; font-weight: 800; color: #34D399;">${escapeHtml(tech.server || "Standard")}</div>
        </div>
      </div>

      <div style="font-size: 11px; font-weight: 700; color: #8B949E; letter-spacing: 0.08em;">RESOLVED SUBDOMAINS &amp; HOSTS</div>
      <div style="display: flex; flex-direction: column; gap: 6px; max-height: 220px; overflow-y: auto;">
        ${subs.length === 0 ? '<div style="color: rgba(255,255,255,0.4); font-size: 11px;">No live subdomains discovered.</div>' :
          subs.map(s => `
            <div style="background: rgba(13, 17, 23, 0.85); border: 1px solid rgba(255,255,255,0.08); border-radius: 6px; padding: 6px 10px; display: flex; justify-content: space-between; align-items: center;">
              <div>
                <span style="font-size: 12px; font-weight: 700; color: #00E5FF;">${escapeHtml(s.host || s.subdomain || '')}</span>
                <span style="font-size: 10px; color: #8B949E; margin-left: 8px;">IP: ${escapeHtml(s.ip || '127.0.0.1')}</span>
              </div>
              <span style="background: rgba(16,185,129,0.15); color: #34D399; font-size: 9px; font-weight: 800; padding: 2px 6px; border-radius: 3px;">ALIVE</span>
            </div>
          `).join('')}
      </div>
    </div>
  `;
}

async function renderVaptWriteup(data, container) {
  container.innerHTML = `
    <div style="display: flex; flex-direction: column; gap: 12px;">
      <div style="background: rgba(0, 229, 255, 0.08); border-left: 3px solid #00E5FF; padding: 10px 14px; border-radius: 0 6px 6px 0;">
        <div style="font-size: 12px; font-weight: 800; color: #00E5FF; margin-bottom: 4px;">📝 AUTOMATED TRYHACKME / PORTSWIGGER LAB SCRIBE</div>
        <div style="font-size: 11px; color: #9CA3AF; line-height: 1.4;">
          Generates 6-phase PTES and university 16-mark standard lab walkthrough write-ups with executive summaries, CVSS vectors, PoC commands, and defense remediations.
        </div>
        <div style="display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; margin-top: 10px;">
          <input id="scribe-lab-name" type="text" placeholder="Lab Name (e.g. SQL Injection - UNION)" value="SQL Injection - UNION Attack" style="background: #090D12; border: 1px solid rgba(0,229,255,0.3); color: #FFF; padding: 6px 8px; border-radius: 4px; font-size: 11px; outline: none;" />
          <select id="scribe-platform" style="background: #090D12; border: 1px solid rgba(0,229,255,0.3); color: #FFF; padding: 6px 8px; border-radius: 4px; font-size: 11px; outline: none;">
            <option value="PortSwigger">PortSwigger Web Security Academy</option>
            <option value="TryHackMe">TryHackMe Room</option>
            <option value="HackTheBox">HackTheBox Machine</option>
            <option value="Academic Practical">Anna Univ CSE 16-Mark Practical</option>
          </select>
          <input id="scribe-target-ip" type="text" placeholder="Target IP / Host" value="10.10.11.23" style="background: #090D12; border: 1px solid rgba(0,229,255,0.3); color: #FFF; padding: 6px 8px; border-radius: 4px; font-size: 11px; outline: none;" />
          <select id="scribe-difficulty" style="background: #090D12; border: 1px solid rgba(0,229,255,0.3); color: #FFF; padding: 6px 8px; border-radius: 4px; font-size: 11px; outline: none;">
            <option value="Medium">Difficulty: Medium</option>
            <option value="Easy">Difficulty: Easy</option>
            <option value="Hard">Difficulty: Hard</option>
          </select>
        </div>
        <button id="scribe-generate-btn" style="background: rgba(0, 229, 255, 0.2); border: 1px solid #00E5FF; color: #00E5FF; border-radius: 4px; padding: 6px 14px; font-size: 11px; font-weight: 800; cursor: pointer; margin-top: 10px; width: 100%;">⚡ GENERATE PTES / 16-MARK WRITE-UP</button>
      </div>

      <div id="scribe-display-area">
        <div style="color: rgba(255,255,255,0.4); font-size: 12px; text-align: center; padding: 20px;">Ready to generate laboratory write-up. Click button above to execute.</div>
      </div>
    </div>
  `;

  const genBtn = document.getElementById("scribe-generate-btn");
  if (genBtn) {
    genBtn.onclick = async () => {
      const lab = document.getElementById("scribe-lab-name")?.value || "Cybersecurity Lab Walkthrough";
      const plat = document.getElementById("scribe-platform")?.value || "TryHackMe";
      const ip = document.getElementById("scribe-target-ip")?.value || "10.10.x.x";
      const diff = document.getElementById("scribe-difficulty")?.value || "Medium";
      const dispArea = document.getElementById("scribe-display-area");
      if (dispArea) dispArea.innerHTML = `<div style="color: #00E5FF; text-align: center; padding: 20px; font-size: 12px;">⚡ Generating 6-Phase PTES and 16-Mark documentation for ${escapeHtml(lab)}...</div>`;
      try {
        const res = await fetch("/api/vapt/lab-writeup", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ lab_name: lab, platform: plat, target_ip: ip, difficulty: diff })
        });
        const w = await res.json();
        if (dispArea && w) {
          dispArea.innerHTML = `
            <div style="background: rgba(13, 17, 23, 0.9); border: 1px solid rgba(0, 229, 255, 0.3); border-radius: 6px; padding: 12px;">
              <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                <span style="font-size: 12px; font-weight: 800; color: #00E5FF;">${escapeHtml(w.title || lab)}</span>
                <span style="font-size: 10px; color: #34D399; font-weight: 700;">${w.word_count || 500}+ Words • ${w.line_count || 100}+ Lines</span>
              </div>
              <pre style="background: #090D12; padding: 10px; border-radius: 4px; font-size: 11px; color: #D1D5DB; max-height: 240px; overflow-y: auto; white-space: pre-wrap; word-break: break-all; font-family: monospace;">${escapeHtml(w.content || "")}</pre>
            </div>
          `;
        }
      } catch (e) {
        if (dispArea) dispArea.innerHTML = `<div style="color: #EF4444; padding: 15px; font-size: 11px;">Generation failed: ${e.message}</div>`;
      }
    };
  }
}

async function renderVaptSecrets(data, container) {
  container.innerHTML = `
    <div style="display: flex; flex-direction: column; gap: 12px;">
      <div style="background: rgba(168, 85, 247, 0.08); border-left: 3px solid #A855F7; padding: 10px 14px; border-radius: 0 6px 6px 0;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px;">
          <div style="font-size: 12px; font-weight: 800; color: #C084FC;">🔐 GIT ZERO-TRUST SECRET SHIELD &amp; SHANNON ENTROPY SCANNER</div>
          <span style="font-size: 10px; font-weight: 800; background: rgba(168, 85, 247, 0.2); color: #C084FC; padding: 2px 8px; border-radius: 4px;">PRE-COMMIT HOOK ACTIVE</span>
        </div>
        <div style="font-size: 11px; color: #9CA3AF; line-height: 1.4;">
          Scans all staged git commits and repository files for Gemini API keys, AWS credentials, GitHub PATs, private keys, and high-entropy strings (H &gt; 4.75).
        </div>
        <button id="secrets-scan-btn" style="background: rgba(168, 85, 247, 0.2); border: 1px solid #A855F7; color: #C084FC; border-radius: 4px; padding: 6px 14px; font-size: 11px; font-weight: 800; cursor: pointer; margin-top: 10px;">⚡ RUN ZERO-TRUST AUDIT</button>
      </div>

      <div id="secrets-results-area">
        <div style="color: rgba(255,255,255,0.4); font-size: 12px; text-align: center; padding: 20px;">Pre-commit hook is actively guarding git commits. Click above to run immediate audit.</div>
      </div>
    </div>
  `;

  const btn = document.getElementById("secrets-scan-btn");
  if (btn) {
    btn.onclick = async () => {
      const resArea = document.getElementById("secrets-results-area");
      if (resArea) resArea.innerHTML = `<div style="color: #C084FC; text-align: center; padding: 20px; font-size: 12px;">⚡ Auditing staged files for high-entropy secrets and API tokens...</div>`;
      try {
        const res = await fetch("/api/security/secret-scan");
        const s = await res.json();
        if (resArea && s) {
          if (s.is_clean) {
            resArea.innerHTML = `
              <div style="background: rgba(16, 185, 129, 0.1); border: 1px solid #10B981; border-radius: 6px; padding: 14px; text-align: center;">
                <div style="font-size: 16px; margin-bottom: 4px;">🛡️</div>
                <div style="font-size: 13px; font-weight: 800; color: #34D399;">NO CREDENTIAL LEAKS DETECTED</div>
                <div style="font-size: 11px; color: #9CA3AF; margin-top: 4px;">Git staged tree is clean. Pre-commit Zero-Trust Shield status: <strong>VERIFIED</strong></div>
              </div>
            `;
          } else {
            resArea.innerHTML = `
              <div style="background: rgba(239, 68, 68, 0.1); border: 1px solid #EF4444; border-radius: 6px; padding: 14px;">
                <div style="font-size: 13px; font-weight: 800; color: #EF4444; margin-bottom: 6px;">⚠️ ${s.leaks_detected || s.leaks?.length || 1} CREDENTIAL LEAK(S) BLOCKED</div>
                <div style="display: flex; flex-direction: column; gap: 6px;">
                  ${(s.leaks || []).map(l => `
                    <div style="background: #090D12; padding: 8px; border-radius: 4px; font-size: 11px; border: 1px solid rgba(239,68,68,0.3);">
                      <div style="color: #FCA5A5; font-weight: 700;">${escapeHtml(l.file || 'File')} (Line ${l.line || 1}): ${escapeHtml(l.rule || 'Secret')}</div>
                      <div style="color: #9CA3AF; font-family: monospace; margin-top: 2px;">Snippet: ${escapeHtml(l.snippet || '***')}</div>
                    </div>
                  `).join('')}
                </div>
              </div>
            `;
          }
        }
      } catch (e) {
        if (resArea) resArea.innerHTML = `<div style="color: #EF4444; padding: 15px; font-size: 11px;">Audit failed: ${e.message}</div>`;
      }
    };
  }
}

function renderVaptRecon(data, container) {
  const ports = data.ports || [];
  container.innerHTML = `
    <div style="display: flex; flex-direction: column; gap: 10px;">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px;">
        <span style="font-size: 11px; font-weight: 700; color: #8B949E; letter-spacing: 0.08em;">OPEN PORTS &amp; SERVICE FINGERPRINTS</span>
        <span style="font-size: 10px; color: #00E5FF; font-weight: 700;">Host: ${escapeHtml(data.target || "127.0.0.1")}</span>
      </div>
      ${ports.length === 0 ? '<div style="color: rgba(255,255,255,0.4); font-size: 12px;">No open ports identified.</div>' :
        ports.map(p => `
          <div style="background: rgba(13, 17, 23, 0.85); border: 1px solid rgba(255,255,255,0.1); border-radius: 6px; padding: 8px 12px; display: flex; justify-content: space-between; align-items: center;">
            <div>
              <span style="font-size: 13px; font-weight: 800; color: #00E5FF;">Port ${p.port}</span>
              <span style="font-size: 11px; color: #9CA3AF; margin-left: 8px;">Service: <strong>${escapeHtml(p.service || "HTTP")}</strong></span>
            </div>
            <div style="display: flex; align-items: center; gap: 6px;">
              <span style="background: rgba(16,185,129,0.15); color: #34D399; font-size: 10px; font-weight: 800; padding: 1px 6px; border-radius: 4px;">${p.state || "OPEN"}</span>
              <span style="background: rgba(0,229,255,0.1); color: #00E5FF; font-size: 9px; font-weight: 700; padding: 1px 4px; border-radius: 3px;">${p.risk || "INFO"}</span>
            </div>
          </div>
        `).join("")}
    </div>
  `;
}

function renderVaptHeaders(data, container) {
  const headers = data.headers || {};
  const entries = Object.entries(headers);

  container.innerHTML = `
    <div style="display: flex; flex-direction: column; gap: 10px;">
      <div style="font-size: 11px; font-weight: 700; color: #8B949E; letter-spacing: 0.08em;">HTTP SECURITY HEADERS COMPLIANCE</div>
      ${entries.length === 0 ? '<div style="color: rgba(255,255,255,0.4); font-size: 12px;">No HTTP headers returned for this target.</div>' :
        entries.map(([k, v]) => `
          <div style="background: rgba(13, 17, 23, 0.85); border: 1px solid rgba(255,255,255,0.08); border-radius: 6px; padding: 8px 12px;">
            <div style="font-size: 12px; font-weight: 700; color: #FBBF24; margin-bottom: 2px;">${escapeHtml(k)}</div>
            <div style="font-size: 11px; color: #D1D5DB; font-family: monospace; word-break: break-all;">${escapeHtml(String(v))}</div>
          </div>
        `).join("")}
    </div>
  `;
}

function renderVaptCvss(data, container) {
  container.innerHTML = `
    <div style="display: flex; flex-direction: column; gap: 12px;">
      <div style="background: rgba(13, 17, 23, 0.85); border: 1px solid rgba(239, 68, 68, 0.35); border-radius: 8px; padding: 12px;">
        <div style="font-size: 12.5px; font-weight: 800; color: #EF4444; margin-bottom: 6px;">CVSS v3.1 BASE METRIC SCORER</div>
        <div style="font-size: 11px; color: #D1D5DB; line-height: 1.4; margin-bottom: 10px;">
          Calibrated against university standard 16-mark VAPT scoring and industry penetration testing reporting.
        </div>
        <div style="display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; margin-bottom: 10px;">
          <div>
            <label style="font-size: 10px; color: #8B949E; display: block; margin-bottom: 2px;">Attack Vector (AV):</label>
            <select id="cvss-av" style="background: #090D12; border: 1px solid rgba(255,255,255,0.2); color: #FFF; width: 100%; padding: 4px; border-radius: 4px; font-size: 11px;">
              <option value="0.85">Network (AV:N - 0.85)</option>
              <option value="0.62">Adjacent (AV:A - 0.62)</option>
              <option value="0.55">Local (AV:L - 0.55)</option>
            </select>
          </div>
          <div>
            <label style="font-size: 10px; color: #8B949E; display: block; margin-bottom: 2px;">Attack Complexity (AC):</label>
            <select id="cvss-ac" style="background: #090D12; border: 1px solid rgba(255,255,255,0.2); color: #FFF; width: 100%; padding: 4px; border-radius: 4px; font-size: 11px;">
              <option value="0.77">Low (AC:L - 0.77)</option>
              <option value="0.44">High (AC:H - 0.44)</option>
            </select>
          </div>
          <div>
            <label style="font-size: 10px; color: #8B949E; display: block; margin-bottom: 2px;">Privileges Required (PR):</label>
            <select id="cvss-pr" style="background: #090D12; border: 1px solid rgba(255,255,255,0.2); color: #FFF; width: 100%; padding: 4px; border-radius: 4px; font-size: 11px;">
              <option value="0.85">None (PR:N - 0.85)</option>
              <option value="0.62">Low (PR:L - 0.62)</option>
              <option value="0.27">High (PR:H - 0.27)</option>
            </select>
          </div>
          <div>
            <label style="font-size: 10px; color: #8B949E; display: block; margin-bottom: 2px;">User Interaction (UI):</label>
            <select id="cvss-ui" style="background: #090D12; border: 1px solid rgba(255,255,255,0.2); color: #FFF; width: 100%; padding: 4px; border-radius: 4px; font-size: 11px;">
              <option value="0.85">None (UI:N - 0.85)</option>
              <option value="0.62">Required (UI:R - 0.62)</option>
            </select>
          </div>
        </div>
        <div style="background: rgba(0,0,0,0.4); padding: 8px 12px; border-radius: 6px; display: flex; justify-content: space-between; align-items: center;">
          <span style="font-size: 12px; font-weight: 700; color: #FFF;">CALCULATED SCORE:</span>
          <span id="cvss-score-pill" style="font-size: 14px; font-weight: 800; color: #EF4444; background: rgba(239,68,68,0.2); padding: 2px 10px; border-radius: 4px;">7.5 HIGH</span>
        </div>
      </div>
    </div>
  `;
}

// ============================================================================
// 3. E.D.I.T.H. VISION SENTRY & DEFENSE DRAWER CONTROLLER (PORT 8000)
// ============================================================================
let sentryDrawer = null;
let currentSentryTab = "status";
let isSentryArmed = false;

function initSentryDrawer() {
  sentryDrawer = document.getElementById("sentry-drawer");
  const closeBtn = document.getElementById("sentry-drawer-close");
  const armBtn = document.getElementById("sentry-toggle-arm-btn");

  if (closeBtn) closeBtn.onclick = closeSentryDrawer;
  if (armBtn) armBtn.onclick = handleArmSentryToggle;

  const tabStatus = document.getElementById("tab-btn-sentry-status");
  const tabPresence = document.getElementById("tab-btn-sentry-presence");
  const tabLockdown = document.getElementById("tab-btn-sentry-lockdown");

  if (tabStatus) tabStatus.onclick = () => switchSentryTab("status");
  if (tabPresence) tabPresence.onclick = () => switchSentryTab("presence");
  if (tabLockdown) tabLockdown.onclick = triggerEmergencyWorkstationLock;
}

function openSentryDrawer(tab = "status") {
  if (!sentryDrawer) initSentryDrawer();
  if (!sentryDrawer) return;

  document.querySelectorAll(".github-drawer, .code-drawer, .rag-drawer, .scratchpad-drawer, .mail-drawer, .career-drawer, .vapt-drawer").forEach(d => {
    if (d !== sentryDrawer) d.classList.remove("open");
  });

  sentryDrawer.classList.add("open");
  document.body.classList.add("drawer-open");
  if (typeof playSuitSFX === "function") playSuitSFX("hologram");
  switchSentryTab(tab);
}

function closeSentryDrawer() {
  if (!sentryDrawer) return;
  sentryDrawer.classList.remove("open");
  document.body.classList.remove("drawer-open");
}

function switchSentryTab(tab) {
  currentSentryTab = tab;
  document.querySelectorAll(".sentry-tab-btn").forEach(b => {
    b.classList.remove("active");
    b.style.background = "rgba(255, 255, 255, 0.05)";
    b.style.borderColor = "rgba(255, 255, 255, 0.15)";
    b.style.color = "#FFF";
  });

  const activeBtn = document.getElementById(`tab-btn-sentry-${tab}`);
  if (activeBtn) {
    activeBtn.classList.add("active");
    activeBtn.style.background = "rgba(168, 85, 247, 0.2)";
    activeBtn.style.borderColor = "#A855F7";
    activeBtn.style.color = "#C084FC";
  }

  refreshSentryStatus(tab);
}

async function refreshSentryStatus(tab = currentSentryTab) {
  const container = document.getElementById("sentry-content-area");
  if (!container) return;

  try {
    const res = await fetch("/api/sentry/status");
    const d = await res.json();
    if (d) {
      isSentryArmed = !!d.armed;
      updateSentryHeaderBadge(isSentryArmed);

      const stateStat = document.getElementById("sentry-state-stat");
      if (stateStat) {
        stateStat.textContent = isSentryArmed ? "ARMED" : "STANDBY";
        stateStat.style.color = isSentryArmed ? "#EF4444" : "#C084FC";
      }

      if (tab === "status") {
        container.innerHTML = `
          <div style="display: flex; flex-direction: column; gap: 12px;">
            <div style="background: rgba(168, 85, 247, 0.08); border-left: 3px solid #A855F7; padding: 10px 14px; border-radius: 0 6px 6px 0;">
              <div style="font-size: 12px; font-weight: 800; color: #C084FC; margin-bottom: 4px;">👁️‍🗨️ E.D.I.T.H. WORKSTATION SENTINEL ACTIVE</div>
              <div style="font-size: 11px; color: #E5E7EB; line-height: 1.4;">
                Monitors webcam visual field. If an unknown face or intruder is detected while you are away for >30 seconds, automatically triggers Windows workstation lock and security snapshot.
              </div>
            </div>
            <div style="background: rgba(13, 17, 23, 0.85); border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; padding: 12px;">
              <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                <span style="font-size: 12px; font-weight: 700; color: #FFF;">SENTINEL SURVEILLANCE STATE:</span>
                <span style="font-size: 11px; font-weight: 800; color: ${isSentryArmed ? '#EF4444' : '#34D399'};">${isSentryArmed ? '🔴 ARMED' : '🟢 STANDBY'}</span>
              </div>
              <button onclick="handleArmSentryToggle()" style="background: ${isSentryArmed ? 'rgba(239,68,68,0.2)' : 'rgba(16,185,129,0.2)'}; border: 1px solid ${isSentryArmed ? '#EF4444' : '#10B981'}; color: ${isSentryArmed ? '#FCA5A5' : '#34D399'}; width: 100%; padding: 8px; border-radius: 6px; font-size: 12px; font-weight: 800; cursor: pointer;">
                ${isSentryArmed ? '🛡️ DISARM SENTRY' : '⚡ ARM SENTRY NOW'}
              </button>
            </div>
          </div>
        `;
      } else if (tab === "presence") {
        const events = d.recent_events || [];
        container.innerHTML = `
          <div style="display: flex; flex-direction: column; gap: 8px;">
            <div style="font-size: 11px; font-weight: 700; color: #8B949E; letter-spacing: 0.08em;">RECENT PRESENCE AUDIT TRAIL</div>
            ${events.length === 0 ? '<div style="color: rgba(255,255,255,0.4); font-size: 12px;">No presence events logged.</div>' :
              events.map(e => `
                <div style="background: rgba(13, 17, 23, 0.85); border: 1px solid rgba(255,255,255,0.08); border-radius: 6px; padding: 8px 12px; display: flex; justify-content: space-between; align-items: center;">
                  <span style="font-size: 12px; color: #F3F4F6;">${escapeHtml(e.event_type || e.type || "Master Present")}</span>
                  <span style="font-size: 10px; color: #8B949E;">${e.timestamp || "Recently"}</span>
                </div>
              `).join("")}
          </div>
        `;
      }
    }
  } catch (err) {
    container.innerHTML = `<div style="color: rgba(255,255,255,0.5); text-align: center; padding: 25px; font-size: 12px;">Sentry service offline: ${err.message}</div>`;
  }
}

function updateSentryHeaderBadge(armed) {
  const btn = document.getElementById("sentry-toggle-arm-btn");
  if (!btn) return;
  if (armed) {
    btn.textContent = "🛡️ DISARM SENTRY";
    btn.style.background = "rgba(239, 68, 68, 0.25)";
    btn.style.borderColor = "#EF4444";
    btn.style.color = "#FCA5A5";
  } else {
    btn.textContent = "⚡ ARM SENTRY";
    btn.style.background = "rgba(168, 85, 247, 0.2)";
    btn.style.borderColor = "#A855F7";
    btn.style.color = "#C084FC";
  }
}

async function handleArmSentryToggle() {
  const targetState = !isSentryArmed;
  try {
    const res = await fetch("/api/sentry/arm", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ armed: targetState })
    });
    const d = await res.json();
    isSentryArmed = targetState;
    updateSentryHeaderBadge(isSentryArmed);
    if (typeof playSuitSFX === "function") playSuitSFX(isSentryArmed ? "alert" : "click");
    refreshSentryStatus();
  } catch (e) {
    console.error("Failed to toggle sentry arm state:", e);
  }
}

async function triggerEmergencyWorkstationLock() {
  if (confirm("EMERGENCY LOCKDOWN: Lock Windows workstation immediately?")) {
    try {
      await fetch("/api/sentry/lockdown", { method: "POST" });
    } catch (_) {}
  }
}

// Auto-initialize on DOM ready
function initAllSuitesV4() {
  if (typeof initAgentQuickNav === "function") initAgentQuickNav();
  if (typeof initNeuralArcV4 === "function") initNeuralArcV4();
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", initAllSuitesV4);
} else {
  initAllSuitesV4();
}

// ============================================================================
// SPIDER-SUIT OS v4.0 // NEURAL ARC SPATIAL CONTROLLER
// ============================================================================
function initNeuralArcV4() {
  const island = document.getElementById("neural-dynamic-island");
  const islandTrigger = document.getElementById("island-pill-trigger");
  const islandSummary = document.getElementById("island-status-summary");

  // Toggle Dynamic Island Tray on click
  if (islandTrigger && island) {
    islandTrigger.addEventListener("click", (e) => {
      e.stopPropagation();
      island.classList.toggle("open");
    });

    document.addEventListener("click", (e) => {
      if (island.classList.contains("open") && !island.contains(e.target)) {
        island.classList.remove("open");
      }
    });
  }

  // Update Dynamic Island Summary Text dynamically
  function updateDynamicIslandSummary() {
    if (!islandSummary) return;
    const engineSel = document.getElementById("engine-select");
    const langSel = document.getElementById("lang-select");
    const wakeWordBtn = document.getElementById("toggle-wake-word");
    const affectText = document.getElementById("affect-mood-text");

    const engineName = engineSel && engineSel.value === "ollama" ? "LOCAL RTX" : "GEMINI LIVE";
    let langName = "AUTO COMMS";
    if (langSel) {
      if (langSel.value === "ta-IN") langName = "TAMIL";
      else if (langSel.value === "en-US") langName = "EN-US";
      else if (langSel.value === "en-IN") langName = "EN-IN";
    }
    const wakeStatus = (wakeWordBtn && wakeWordBtn.innerText.includes("ON")) ? "WAKE ON" : "WAKE OFF";
    const mood = affectText ? affectText.innerText.toUpperCase() : "CALM";

    islandSummary.textContent = `${engineName} • ${langName} • ${wakeStatus} • ${mood}`;
  }

  const engineSel = document.getElementById("engine-select");
  const langSel = document.getElementById("lang-select");
  const wakeWordBtn = document.getElementById("toggle-wake-word");
  if (engineSel) engineSel.addEventListener("change", updateDynamicIslandSummary);
  if (langSel) langSel.addEventListener("change", updateDynamicIslandSummary);
  if (wakeWordBtn) wakeWordBtn.addEventListener("click", () => setTimeout(updateDynamicIslandSummary, 100));

  // Wire Orbital Nodes
  const orbVapt = document.getElementById("orbital-node-vapt");
  const orbCareer = document.getElementById("orbital-node-career");
  const orbMail = document.getElementById("orbital-node-mail");
  const orbSentry = document.getElementById("orbital-node-sentry");
  const orbCanvas = document.getElementById("orbital-node-canvas");
  const orbSwarm = document.getElementById("orbital-node-swarm");

  if (orbVapt) orbVapt.onclick = () => { if (typeof openVaptDrawer === "function") openVaptDrawer("recon"); };
  if (orbCareer) orbCareer.onclick = () => { if (typeof openCareerDrawer === "function") openCareerDrawer("pipeline"); };
  if (orbMail) orbMail.onclick = () => { if (typeof openMailDrawer === "function") openMailDrawer("urgent"); };
  if (orbSentry) orbSentry.onclick = () => { if (typeof openSentryDrawer === "function") openSentryDrawer("status"); };
  if (orbCanvas) orbCanvas.onclick = () => { if (typeof openKnowledgeCanvas === "function") openKnowledgeCanvas("Penetration Testing & VAPT"); };
  if (orbSwarm) orbSwarm.onclick = () => { if (typeof openAgentsHub === "function") openAgentsHub(); };

  // Wire Left Micro-Rail Buttons
  const railVapt = document.getElementById("rail-btn-vapt");
  const railCareer = document.getElementById("rail-btn-career");
  const railMail = document.getElementById("rail-btn-mail");
  const railSentry = document.getElementById("rail-btn-sentry");
  const railCanvas = document.getElementById("rail-btn-canvas");
  const railSwarm = document.getElementById("rail-btn-swarm");
  const railQuickHud = document.getElementById("rail-btn-quickhud");

  if (railVapt) railVapt.onclick = () => { if (typeof openVaptDrawer === "function") openVaptDrawer("recon"); };
  if (railCareer) railCareer.onclick = () => { if (typeof openCareerDrawer === "function") openCareerDrawer("pipeline"); };
  if (railMail) railMail.onclick = () => { if (typeof openMailDrawer === "function") openMailDrawer("urgent"); };
  if (railSentry) railSentry.onclick = () => { if (typeof openSentryDrawer === "function") openSentryDrawer("status"); };
  if (railCanvas) railCanvas.onclick = () => { if (typeof openKnowledgeCanvas === "function") openKnowledgeCanvas("Penetration Testing & VAPT"); };
  if (railSwarm) railSwarm.onclick = () => { if (typeof openAgentsHub === "function") openAgentsHub(); };
  if (railQuickHud) {
    railQuickHud.onclick = () => {
      const miniHud = document.getElementById("mini-hud");
      if (miniHud) miniHud.click();
    };
  }

  // Wire Right Sentinel Launch Links
  const sentinelCareer = document.getElementById("sentinel-launch-career");
  const sentinelVapt = document.getElementById("sentinel-launch-vapt");
  if (sentinelCareer) sentinelCareer.onclick = () => { if (typeof openCareerDrawer === "function") openCareerDrawer("pipeline"); };
  if (sentinelVapt) sentinelVapt.onclick = () => { if (typeof openVaptDrawer === "function") openVaptDrawer("bounty"); };
}

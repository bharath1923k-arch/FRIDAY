# FRIDAY AI — Autonomous Multimodal Voice Assistant & Spider-Suit OS

[![License: Public](https://img.shields.io/badge/Visibility-Public-brightgreen.svg)](https://github.com/bharath1923k-arch/FRIDAY)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%20%7C%203.12%20%7C%203.13-3776AB?logo=python&logoColor=white)](https://python.org)
[![Gemini Live API](https://img.shields.io/badge/Gemini_Live-Sub--100ms_Audio-00E5FF?logo=google)](https://aistudio.google.com)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Architecture: 12 Microservices](https://img.shields.io/badge/Architecture-12_Microservices-FF4081?logo=electron)](run_friday.py)
[![Tested](https://img.shields.io/badge/Tests-Passing_100%25-brightgreen)](tests/)

---

**FRIDAY** is an autonomous, decentralized, real-time voice assistant and cybernetic desktop operating system. Powered by the **Gemini Live API** with bidirectional audio streaming, native client-side barge-in interruption, and a high-resolution multimodal vision engine, Friday orchestrates 12 dedicated microservices to assist with software engineering, DevOps automation, professional creator workflows, system management, and desktop automation.

---

## 🏛️ System Architecture

FRIDAY operates on a high-speed, decentralized multi-agent cluster running across dedicated local ports:

```mermaid
graph TD
    User([🎙️ User Voice & Web HUD]) -->|WebSocket 16kHz Audio| GW[Port 8000: Voice Gateway]
    GW <-->|Live Bidirectional Stream| Gemini[Gemini Live API / Gemini 3.1 Flash]

    GW --> S1[Port 8001: Automation & Telemetry Agent]
    GW --> S2[Port 8002: Multimodal Desktop Vision Agent]
    GW --> S3[Port 8003: Memory & Context Vector Agent]
    GW --> S4[Port 8004: Spider-Sense Sentinel Agent]
    GW --> S5[Port 8005: Code Intelligence Agent]
    GW --> S6[Port 8006: GitHub DevOps Agent]
    GW --> S7[Port 8007: LinkedIn Creator Studio Agent]
    GW --> S8[Port 8008: Self-Healing Sentinel Agent]
    GW --> S9[Port 8009: Knowledge & RAG Agent]
    GW --> S10[Port 8010: Master Orchestrator Agent]
    GW --> S11[Port 8011: Encrypted Vault Agent]
```

### Microservices Port Map

| Port | Service Name | Responsibility |
| :--- | :--- | :--- |
| **`8000`** | **Voice Agent Gateway** | WebSockets audio streaming (16kHz in / 24kHz out), client barge-in, Web UI server |
| **`8001`** | **Automation Agent** | Volume, screen brightness, active process telemetry, and system controls |
| **`8002`** | **Vision Agent** | Windows desktop attachment, real-time screenshot capture & multimodal analysis |
| **`8003`** | **Memory Agent** | Persistent vector memory, conversational history, and context retrieval |
| **`8004`** | **Spider-Sense Sentinel** | Security monitor, background threat inspection, and permission gating |
| **`8005`** | **Code Intelligence** | Sandboxed code execution, syntax validation, and automated refactoring |
| **`8006`** | **GitHub DevOps Agent** | Autonomous repository creation, commit streaks, secret scanning, and CI/CD |
| **`8007`** | **LinkedIn Creator Studio** | Playwright automation, 1-click share intent, golden hour optimization & preview |
| **`8008`** | **Self-Healing Agent** | Automated error recovery, circuit breakers, and runtime immunity |
| **`8009`** | **Knowledge Agent** | Deep research, technical documentation synthesis, and RAG pipelines |
| **`8010`** | **Master Orchestrator** | Inter-agent coordination, state synchronization, and IPC message routing |
| **`8011`** | **Encrypted Vault** | Encrypted key storage, secret isolation, and credentials management |

---

## 🚀 Complete Step-by-Step Installation Guide

Follow these steps to set up, configure, and launch FRIDAY on your machine.

### Step 1: System Prerequisites

Before starting, ensure you have the following installed:
1. **Python 3.11, 3.12, or 3.13** (Python 3.13 recommended):
   ```bash
   python --version
   ```
2. **`uv` Package Manager** (strongly recommended for lightning-fast installation) or `pip`:
   ```bash
   # Install uv on Windows:
   powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
   
   # Or install uv on Linux / macOS:
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```
3. **Git**:
   ```bash
   git --version
   ```
4. **Hardware Requirements**:
   - Working microphone and headphones/speakers (headphones prevent acoustic loopback).
   - Modern browser (Google Chrome or Microsoft Edge recommended for `AudioWorklet` support).
5. **Google Gemini API Key**:
   - Create a free or paid API key at [Google AI Studio](https://aistudio.google.com/).

---

### Step 2: Clone the Repository

Clone the FRIDAY repository from GitHub:

```bash
git clone https://github.com/bharath1923k-arch/FRIDAY.git
cd FRIDAY
```

---

### Step 3: Set Up Virtual Environment & Dependencies

#### Option A: Using `uv` (Recommended — Sub-5 Second Sync)
```bash
# Sync and install all required dependencies into a virtual environment
uv sync
```

#### Option B: Using Standard Python `venv` & `pip`
```bash
# 1. Create a virtual environment
python -m venv .venv

# 2. Activate virtual environment
# On Windows PowerShell:
.venv\Scripts\Activate.ps1
# On Windows Command Prompt:
.venv\Scripts\activate.bat
# On Linux / macOS:
source .venv/bin/activate

# 3. Upgrade pip and install project dependencies
pip install --upgrade pip
pip install -e .
```

---

### Step 4: Configure Environment Variables

1. Copy the example configuration template:
   ```bash
   # On Windows (PowerShell):
   Copy-Item .env.example .env

   # On Linux / macOS:
   cp .env.example .env
   ```

2. Open `.env` in your editor and enter your credentials:
   ```ini
   # 1. CORE GEMINI API CONFIGURATION (Required)
   GOOGLE_GENAI_USE_VERTEXAI=FALSE
   GOOGLE_API_KEY=AIzaSyYourActualGeminiAPIKeyHere

   # 2. REAL-TIME LIVE VOICE MODEL
   LIVE_MODEL=gemini-3.1-flash-live-preview
   LIVE_VOICE=Aoede

   # 3. SECURITY PIN (For Mobile Tunnel Access)
   SPIDY_PIN=1234

   # 4. GITHUB DEVOPS AGENT (Optional - for auto Git push and stats)
   GITHUB_TOKEN=ghp_yourPersonalAccessTokenHere

   # 5. LINKEDIN CREATOR STUDIO (Optional)
   LINKEDIN_ACCESS_TOKEN=your-token-here
   LINKEDIN_PERSON_URN=urn:li:person:your-urn-here

   # 6. SPOTIFY CONTROLLER (Optional)
   SPOTIFY_CLIENT_ID=your-spotify-client-id
   SPOTIFY_CLIENT_SECRET=your-spotify-client-secret
   ```

---

### Step 5: Install Playwright Browsers (For Browser & LinkedIn Automation)

If you plan to use autonomous browser posting or automated web scraping:
```bash
# Using uv:
uv run playwright install chromium

# Using pip:
playwright install chromium
```

---

### Step 6: Launch FRIDAY Multi-Agent Cluster

Launch all 12 microservices with a single command:

```bash
# Using Python:
python run_friday.py

# Or using uv:
uv run python run_friday.py
```

You will see the startup sequence in your terminal:
```
🚀 Launching Automation Agent on http://127.0.0.1:8001...
🚀 Launching Vision Agent on http://127.0.0.1:8002...
🚀 Launching Memory Agent on http://127.0.0.1:8003...
...
🚀 Launching Voice Gateway on http://127.0.0.1:8000...

✅ All Friday Microservice Agents are active!
  👉 Open http://127.0.0.1:8000 in your browser to interact with Friday.
```

---

### Step 7: Interact with FRIDAY

1. Open your browser and navigate to:
   ```
   http://127.0.0.1:8000
   ```
2. **Put on your headphones** to prevent your microphone from picking up Friday's voice output.
3. Click the red 🎙 **Microphone** button to connect the live WebSocket stream.
4. Allow browser microphone access when prompted.
5. Speak naturally! Try:
   - *"Hey Friday, what is my system memory and CPU usage?"*
   - *"Analyze my screen and draft a LinkedIn post about what I'm coding."*
   - *"Inspect my GitHub streak and prepare a git commit."*
   - *"Play some synthwave music."*
6. **Interrupt at any time**: Talk over Friday while she speaks. The client-side RMS gate will immediately mute playback and switch to listening mode.

---

## 🧪 Testing & Verification

Run the comprehensive automated test suite to verify all agents and APIs:

```bash
# Run all unit and integration tests
pytest tests/

# Run specific agent verification tests:
pytest tests/test_linkedin_options_and_vision.py
pytest tests/test_github_realtime.py
pytest tests/test_linkedin.py
```

---

## 🛠️ Troubleshooting & FAQ

### 1. `Port already in use` error
If an old process is still holding a port (e.g., 8000 or 8007):
- **Windows (PowerShell)**:
  ```powershell
  # Find process using port 8000:
  Get-NetTCPConnection -LocalPort 8000 | Select-Object OwningProcess
  # Kill process:
  Stop-Process -Id <PID> -Force
  ```

### 2. Microphone not connecting in browser
- Ensure you are connecting via `http://127.0.0.1:8000` or `http://localhost:8000` (browsers only permit `AudioWorklet` and microphone APIs on `localhost` or `https`).
- Check browser permissions: Site settings -> Microphone -> Allow.

### 3. Screen capture is black/blank on Windows
- Friday uses native Windows desktop attachment (`OpenInputDesktop` and `SetThreadDesktop`) to capture the active desktop session. Ensure your workstation is unlocked and the display is active.

### 4. Gemini API 404 / Invalid Model
- Ensure your `GOOGLE_API_KEY` is from **Google AI Studio** (not Google Cloud Vertex AI unless configured).
- Verify `LIVE_MODEL=gemini-3.1-flash-live-preview` in your `.env`.

---

## 🔒 Security & Privacy Notice

- This is a **public open-source repository**.
- All secrets, API keys, session tokens, local databases, and `.env` files are strictly excluded via `.gitignore`.
- Never commit `.env` or personal tokens to version control.

---

*Engineered by **Bharath G** (@bharath1923k-arch) · Friday AI Voice Assistant & Spider-Suit OS.*

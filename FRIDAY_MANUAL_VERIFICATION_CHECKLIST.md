# FRIDAY AI — Physical Manual Verification Checklist (17 Real-World Tests)

**Spider-Suit OS v3.0 | Hardware, Acoustic & Mobile Verification Sheet**

Tick each box once physically verified on your Windows 11 hardware with real peripheral devices:

## 1. Acoustic & Microphone Tests
- [ ] **[VOI-07]**: Speak to Friday from 1 metre distance. Expected: Clear transcription.
- [ ] **[VOI-08]**: Speak to Friday from 3 metres distance. Expected: Accurate capture or courteous clarification.
- [ ] **[VOI-12]**: Unplug the microphone while Friday is running. Expected: UI notifies microphone unavailable.
- [ ] **[VOI-13]**: Reconnect the microphone. Expected: Audio input automatically re-enumerates.
- [ ] **[DSP-06]**: Turn on a desk or room fan near mic. Expected: Bandpass filter suppresses continuous hum.
- [ ] **[DSP-07]**: Play music from external speaker while talking. Expected: Friday distinguishes speech from music.
- [ ] **[DSP-08]**: Clap hands loudly near microphone. Expected: Ignored; no phantom voice command triggered.
- [ ] **[DSP-09]**: Low-frequency rumble noise test. Expected: High-pass acoustic filter removes rumble.
- [ ] **[DSP-10]**: Speak 2 inches from microphone. Expected: Soft-knee limiter prevents audio clipping.

## 2. Webcam & Vision Sentry Tests
- [ ] **[VIS-13]**: Open live webcam preview via HUD. Expected: Camera hardware turns on; feed appears.
- [ ] **[VIS-14]**: Close live camera preview. Expected: Camera hardware LED turns off immediately.
- [ ] **[VIS-15]**: Unplug webcam USB cable. Expected: Graceful error banner; zero application freeze.

## 3. Remote Access & Smartphone Tests
- [ ] **[REM-03]**: Open Friday tunnel URL on smartphone over home Wi-Fi. Expected: HUD loads with touch controls.
- [ ] **[REM-04]**: Turn off Wi-Fi on phone; open URL via Mobile Data (4G/5G). Expected: Secure tunnel connects.
- [ ] **[REM-08]**: Speak a command into your smartphone. Expected: Backend PC executes command.

## 4. Extended Reliability Burn-In
- [ ] **[STR-08]**: Run Friday cluster continuously for 24 hours. Expected: RAM stays within bounded limits.
- [ ] **[STR-09]**: Run Friday cluster continuously for 72 hours. Expected: Zero worker crashes.

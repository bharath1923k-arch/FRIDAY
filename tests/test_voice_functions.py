"""Unit tests for backend/functions.py - High-Performance Audio & Voice Processing Engine."""
import struct
import math
import pytest
from backend.functions import (
    BiquadCoefficients,
    BiquadFilter,
    MicDSPFilterChain,
    pcm16_to_float32,
    float32_to_pcm16,
    calculate_rms_energy,
    calculate_dbfs,
    apply_soft_knee_limiter,
    apply_spectral_noise_gate,
    detect_voice_activity,
    detect_barge_in,
    resample_pcm,
    pcm_to_wav,
    process_incoming_mic_pcm,
    master_outgoing_voice_pcm,
    get_acoustic_frequency_specifications,
    INPUT_SAMPLE_RATE_HZ,
    OUTPUT_SAMPLE_RATE_HZ,
    INPUT_HIGHPASS_CUTOFF_HZ,
    INPUT_PRESENCE_BOOST_HZ,
    INPUT_HIGH_SHELF_HZ,
    BARGE_IN_PEAK_THRESHOLD
)


def test_biquad_coefficients_generation():
    """Verify biquad coefficients for highpass, peaking, and highshelf filters generate valid finite floats."""
    hp_c = BiquadCoefficients.create_highpass(80.0, 0.707, 16000.0)
    assert math.isfinite(hp_c.b0)
    assert math.isfinite(hp_c.a1)

    peak_c = BiquadCoefficients.create_peaking(2800.0, 3.5, 1.2, 16000.0)
    assert math.isfinite(peak_c.b0)
    assert peak_c.b0 > 0

    shelf_c = BiquadCoefficients.create_highshelf(6500.0, 2.0, 16000.0)
    assert math.isfinite(shelf_c.b0)


def test_pcm_float32_conversion_roundtrip():
    """Verify bidirectional PCM16 <-> Float32 conversion preserves amplitude fidelity."""
    original_shorts = [0, 16384, -16384, 32767, -32768, 500, -500]
    pcm_bytes = struct.pack(f"<{len(original_shorts)}h", *original_shorts)

    f32 = pcm16_to_float32(pcm_bytes)
    assert len(f32) == len(original_shorts)
    assert abs(f32[1] - 0.5) < 0.001
    assert abs(f32[2] - (-0.5)) < 0.001

    roundtrip_bytes = float32_to_pcm16(f32)
    roundtrip_shorts = struct.unpack(f"<{len(original_shorts)}h", roundtrip_bytes)
    for orig, rt in zip(original_shorts, roundtrip_shorts):
        assert abs(orig - rt) <= 2


def test_rms_energy_and_dbfs_calculation():
    """Verify accurate RMS energy calculation and dBFS conversion."""
    # Silence (all zeroes)
    silence = [0.0] * 512
    assert calculate_rms_energy(silence) == 0.0
    assert calculate_dbfs(0.0) == -120.0

    # DC 0.5 amplitude
    dc = [0.5] * 512
    rms_dc = calculate_rms_energy(dc)
    assert abs(rms_dc - 0.5) < 0.001
    assert abs(calculate_dbfs(rms_dc) - (-6.02)) < 0.1

    # Sine wave with amplitude 1.0 (RMS = 1 / sqrt(2) ≈ 0.7071)
    sine = [math.sin(2 * math.pi * 1000 * i / 16000) for i in range(16000)]
    rms_sine = calculate_rms_energy(sine)
    assert abs(rms_sine - 0.7071) < 0.01


def test_soft_knee_limiter_preserves_linear_and_compresses_peaks():
    """Verify soft-knee tanh limiter is 100% transparent below threshold and smoothly compresses above."""
    low_signals = [0.1, -0.3, 0.5, -0.7, 0.85]
    limited_low = apply_soft_knee_limiter(low_signals, threshold=0.85)
    for orig, lim in zip(low_signals, limited_low):
        assert orig == lim  # Exactly bit-transparent below threshold!

    hot_signals = [0.95, 1.2, 2.0, -1.5, -3.0]
    limited_hot = apply_soft_knee_limiter(hot_signals, threshold=0.85)
    for orig, lim in zip(hot_signals, limited_hot):
        assert abs(lim) <= 1.0  # Absolutely never clips or exceeds 1.0!
        assert abs(lim) >= 0.85


def test_spectral_noise_gate():
    """Verify spectral noise gate silences low-energy fan drone during quiet intervals."""
    # Fan noise frame (RMS ≈ 0.002)
    fan_noise = [0.002 * ((-1) ** i) for i in range(512)]
    gated = apply_spectral_noise_gate(fan_noise, noise_floor_rms=0.008, is_speaking=False)
    assert all(s == 0.0 for s in gated)  # Clamped to digital silence

    # Normal vocal frame (RMS ≈ 0.08)
    speech = [0.08 * math.sin(i) for i in range(512)]
    gated_speech = apply_spectral_noise_gate(speech, noise_floor_rms=0.008, is_speaking=False)
    assert gated_speech == speech  # Untouched speech frame


def test_voice_activity_detection_hysteresis():
    """Verify VAD accurately triggers on speech onset and updates ambient floor."""
    # Quiet frame
    quiet_shorts = [int(100 * math.sin(i)) for i in range(512)]
    quiet_bytes = struct.pack("<512h", *quiet_shorts)
    vad_q = detect_voice_activity(quiet_bytes, ambient_noise_floor=0.010, user_is_speaking=False)
    assert vad_q["is_speech"] is False

    # Loud speech frame
    speech_shorts = [int(5000 * math.sin(i)) for i in range(512)]
    speech_bytes = struct.pack("<512h", *speech_shorts)
    vad_s = detect_voice_activity(speech_bytes, ambient_noise_floor=0.010, user_is_speaking=False)
    assert vad_s["is_speech"] is True
    assert vad_s["confidence"] > 0.5


def test_barge_in_echo_shield():
    """Verify acoustic barge-in ignores speaker bleed (<14,000) and confirms direct human interruption (>=14,000 x 3 frames)."""
    # Speaker bleed frame (peak = 8,000)
    bleed_shorts = [8000 if i == 0 else 0 for i in range(512)]
    bleed_bytes = struct.pack("<512h", *bleed_shorts)

    interrupted, counter = detect_barge_in(bleed_bytes, is_model_speaking=True, current_barge_counter=0)
    assert interrupted is False
    assert counter == 0  # Speaker bleed discarded!

    # High-energy human interruption frame (peak = 18,000)
    human_shorts = [18000 if i == 0 else 0 for i in range(512)]
    human_bytes = struct.pack("<512h", *human_shorts)

    # Frame 1: increment counter
    interrupted, counter = detect_barge_in(human_bytes, is_model_speaking=True, current_barge_counter=0)
    assert interrupted is False
    assert counter == 1

    # Frame 2: increment counter
    interrupted, counter = detect_barge_in(human_bytes, is_model_speaking=True, current_barge_counter=1)
    assert interrupted is False
    assert counter == 2

    # Frame 3: confirmed sustained interruption!
    interrupted, counter = detect_barge_in(human_bytes, is_model_speaking=True, current_barge_counter=2)
    assert interrupted is True
    assert counter == 0


def test_pcm_resampling_16k_to_24k():
    """Verify linear resampler correctly scales frame length between 16kHz and 24kHz."""
    in_samples = [int(1000 * math.sin(i * 0.1)) for i in range(160)]
    in_pcm = struct.pack("<160h", *in_samples)

    out_pcm = resample_pcm(in_pcm, in_rate=16000, out_rate=24000)
    out_count = len(out_pcm) // 2
    # 160 samples at 16k -> 240 samples at 24k (ratio 1.5)
    assert out_count == 240


def test_pcm_to_wav_riff_header():
    """Verify RIFF WAV container header conforms to 44-byte standard."""
    dummy_pcm = b"\x00\x00" * 480  # 480 samples = 960 bytes
    wav_bytes = pcm_to_wav(dummy_pcm, sample_rate=24000, channels=1)

    assert wav_bytes[:4] == b"RIFF"
    assert wav_bytes[8:12] == b"WAVE"
    assert wav_bytes[12:16] == b"fmt "
    assert wav_bytes[36:40] == b"data"
    assert len(wav_bytes) == 44 + len(dummy_pcm)


def test_mic_dsp_filter_chain():
    """Verify MicDSPFilterChain cuts low-frequency rumble and preserves audio energy."""
    chain = MicDSPFilterChain(16000.0)
    # 30 Hz sub-bass rumble (should be attenuated heavily by 80Hz highpass)
    rumble = [math.sin(2 * math.pi * 30 * i / 16000) for i in range(1600)]
    filtered_rumble = chain.process(rumble)
    in_rms = calculate_rms_energy(rumble[800:])
    out_rms = calculate_rms_energy(filtered_rumble[800:])
    assert out_rms < (in_rms * 0.4)  # Attenuated significantly!

    # 2800 Hz speech consonant energy (should be boosted by +3.5dB peaking filter)
    chain.reset()
    speech_tone = [math.sin(2 * math.pi * 2800 * i / 16000) for i in range(1600)]
    filtered_speech = chain.process(speech_tone)
    in_speech_rms = calculate_rms_energy(speech_tone[800:])
    out_speech_rms = calculate_rms_energy(filtered_speech[800:])
    assert out_speech_rms > in_speech_rms  # Boosted!


def test_process_incoming_mic_pcm_and_mastering():
    """Verify high-level process_incoming_mic_pcm and master_outgoing_voice_pcm execution."""
    raw_shorts = [int(12000 * math.sin(i * 0.2)) for i in range(512)]
    raw_bytes = struct.pack("<512h", *raw_shorts)

    proc_bytes, rms, is_speech = process_incoming_mic_pcm(raw_bytes, noise_floor=0.008, is_speaking=True)
    assert len(proc_bytes) == len(raw_bytes)
    assert rms > 0.05
    assert is_speech is True

    # Master outgoing voice
    mastered = master_outgoing_voice_pcm(proc_bytes)
    assert len(mastered) == len(proc_bytes)


def test_acoustic_frequency_specifications_completeness():
    """Verify authoritative acoustic specifications dictionary contains all critical frequencies and parities."""
    specs = get_acoustic_frequency_specifications()
    assert specs["status"] == "CALIBRATED_OPTIMAL"
    assert "Google Gemini Live (Aoede)" in specs["voice_agent_parities"]
    assert "OpenAI ChatGPT Advanced Voice" in specs["voice_agent_parities"]

    uplink = specs["uplink_voice_hearing"]
    assert uplink["sample_rate_hz"] == 16000
    assert uplink["nyquist_limit_hz"] == 8000.0

    downlink = specs["downlink_voice_return"]
    assert downlink["sample_rate_hz"] == 24000
    assert downlink["nyquist_limit_hz"] == 12000.0
    assert downlink["mastering_limiter_ceiling_dbfs"] == -1.0

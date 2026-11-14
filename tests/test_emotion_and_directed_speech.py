import pytest
from fastapi.testclient import TestClient
from backend.raw_server import app
from backend.emotion_engine import emotion_engine
from backend.directed_speech_filter import directed_speech_filter
from backend.environment_sensor_service import environment_sensor_service
from backend.tools import dispatch_tool

client = TestClient(app)

def test_emotion_engine_sentiment_classification():
    # 1. Exhaustion / Fatigue in English and Tamil
    res_en_fatigue = emotion_engine.analyze_text_sentiment("I am so exhausted after long college classes today")
    assert res_en_fatigue["mood"] == "exhausted"
    assert res_en_fatigue["valence"] < 0

    res_ta_fatigue = emotion_engine.analyze_text_sentiment("அப்பாடா செம்ம டயர்ட் இன்னைக்கு காலேஜ்ல")
    assert res_ta_fatigue["mood"] == "exhausted"

    # 2. Excitement / Joy in English and Tamil
    res_en_joy = emotion_engine.analyze_text_sentiment("Awesome! We cracked it, let's go!")
    assert res_en_joy["mood"] == "excited"
    assert res_en_joy["valence"] > 0.5

    res_ta_joy = emotion_engine.analyze_text_sentiment("மாஸ் வெறித்தனம் வேலை முடிஞ்சிருச்சு")
    assert res_ta_joy["mood"] == "excited"

    # 3. Frustration / Blocker
    res_frust = emotion_engine.analyze_text_sentiment("This stupid bug is irritating, failed again")
    assert res_frust["mood"] == "frustrated"
    assert res_frust["valence"] < 0

    # 4. Curiosity / Learning
    res_curious = emotion_engine.analyze_text_sentiment("How does the transformer architecture work?")
    assert res_curious["mood"] == "curious"

def test_emotion_engine_state_and_empathy_posture():
    state = emotion_engine.update_state("அப்பாடா ரொம்ப டயர்டா இருக்கு")
    assert state["mood"] == "exhausted"
    assert "EMPATHY DIRECTIVE" in state["empathy_posture"]
    assert "Sir" in state["empathy_posture"]

    trend = emotion_engine.get_recent_mood_trend()
    assert "dominant_mood" in trend
    assert trend["sample_count"] > 0

def test_directed_speech_filter_vocative_and_commands():
    # 1. Direct Vocative
    r1 = directed_speech_filter.evaluate("Friday open Chrome now")
    assert r1["is_directed"] is True
    assert r1["classification"] == "DIRECTED_TO_AGENT"

    # 2. Direct Tamil Vocative
    r2 = directed_speech_filter.evaluate("ஃப்ரைடே பாட்டு போடு")
    assert r2["is_directed"] is True
    assert r2["classification"] == "DIRECTED_TO_AGENT"

    # 3. Imperative command with direct gaze
    r3 = directed_speech_filter.evaluate("open vs code", gaze_is_direct=True)
    assert r3["is_directed"] is True
    assert r3["recommendation"] == "EXECUTE"

def test_directed_speech_filter_ambient_and_phone():
    # 1. Phone Call should be ignored
    r_phone = directed_speech_filter.evaluate("Hello amma, I am on the phone, I will call you back")
    assert r_phone["is_directed"] is False
    assert r_phone["classification"] == "PHONE_CALL"
    assert r_phone["recommendation"] == "IGNORE"

    # 2. Ambient room talk with head turned away
    r_ambient = directed_speech_filter.evaluate("dei enga da pora kadai ku polama", gaze_is_direct=False, head_yaw_degrees=35.0)
    assert r_ambient["is_directed"] is False
    assert r_ambient["classification"] == "AMBIENT_ROOM_CONVERSATION"
    assert r_ambient["recommendation"] == "IGNORE"

def test_directed_speech_sensor_query():
    r_sensor = directed_speech_filter.evaluate("Why is my laptop lagging so much?")
    assert r_sensor["is_directed"] is True
    assert r_sensor["classification"] == "SENSOR_ANOMALY_QUERY"
    assert r_sensor["recommendation"] == "CORRELATE_ENVIRONMENT_SENSORS"

def test_environment_sensor_service():
    snap = environment_sensor_service.get_sensor_snapshot()
    assert "status" in snap
    assert "cpu_percent" in snap
    assert "ram_percent" in snap
    assert "circadian" in snap
    assert snap["circadian"]["hour"] >= 0

    # Test correlation
    diag_lag = environment_sensor_service.correlate_anomaly("why is my system lagging?")
    assert diag_lag is not None
    assert "spoken_diagnosis" in diag_lag

    diag_batt = environment_sensor_service.correlate_anomaly("is my battery low?")
    assert diag_batt is not None
    assert "spoken_diagnosis" in diag_batt

def test_tool_dispatch_emotion_and_sensors():
    # 1. get_environmental_sensor_report
    ui_cmd, res1 = dispatch_tool("get_environmental_sensor_report", {})
    assert res1["result"] == "ok"
    assert "cpu_percent" in res1
    assert ui_cmd["action"] == "update_sensor_telemetry"

    # 2. get_emotional_state_and_empathy_log
    ui_cmd2, res2 = dispatch_tool("get_emotional_state_and_empathy_log", {})
    assert res2["result"] == "ok"
    assert "state" in res2
    assert "trend" in res2
    assert ui_cmd2["action"] == "update_emotion_state"

    # 3. diagnose_sensor_anomaly
    ui_cmd3, res3 = dispatch_tool("diagnose_sensor_anomaly", {"query": "why is the fan spinning and lagging?"})
    assert res3["result"] == "ok"
    assert "spoken_diagnosis" in res3

def test_rest_api_sensor_and_emotion_endpoints():
    # 1. GET /api/sensors/environment
    r1 = client.get("/api/sensors/environment")
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["success"] is True
    assert "cpu_percent" in d1

    # 2. GET /api/emotion/state
    r2 = client.get("/api/emotion/state")
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["success"] is True
    assert "state" in d2

    # 3. POST /api/speech/directedness
    r3 = client.post("/api/speech/directedness", json={
        "transcript": "Friday open Spotify",
        "gaze_is_direct": True,
        "head_yaw_degrees": 2.0
    })
    assert r3.status_code == 200
    d3 = r3.json()
    assert d3["success"] is True
    assert d3["is_directed"] is True
    assert d3["classification"] == "DIRECTED_TO_AGENT"

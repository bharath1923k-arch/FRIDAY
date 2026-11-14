"""Unit tests for Friday LinkedIn Professional Agent and Core Service."""
import pytest
from backend.linkedin_service import linkedin_service
from backend.tools import dispatch_tool


def test_linkedin_status():
    status = linkedin_service.get_status()
    assert status["success"] is True
    assert "share_intent_ready" in status
    assert status["share_intent_ready"] is True
    assert "total_drafts" in status


def test_generate_post():
    res = linkedin_service.generate_post(
        topic="Low Latency Multi-Agent AI Architecture",
        tone="technical_deep_dive",
        tech_stack=["Python", "FastAPI", "WebSockets"]
    )
    assert res["success"] is True
    assert len(res["content"]) > 50
    assert "share_url" in res
    assert "https://www.linkedin.com" in res["share_url"]


def test_generate_project_launch_post():
    res = linkedin_service.generate_project_launch_post(
        project_path=".",
        repo_url="https://github.com/bharath1923k-arch/Voice-Assistant",
        highlights=["7 microservices", "sub-100ms latency", "zero-deadzone wake word"]
    )
    assert res["success"] is True
    assert len(res["content"]) > 50
    assert res["character_count"] > 50


def test_draft_outreach_message():
    res = linkedin_service.draft_outreach_message(
        target_name="Sundar",
        target_role="VP of Engineering",
        company="Google",
        purpose="networking"
    )
    assert res["success"] is True
    assert "connection_note_300char" in res
    # LinkedIn strict character limit for connection notes is 300
    assert len(res["connection_note_300char"]) <= 320
    assert "full_message" in res


def test_optimize_profile_headline():
    res = linkedin_service.optimize_profile_headline(
        current_headline="Student Developer",
        target_roles=["AI Engineer", "Full-Stack Python Developer"],
        skills=["Python", "FastAPI", "WebSockets", "Gemini API"]
    )
    assert res["success"] is True
    assert "headlines" in res
    assert len(res["headlines"]) >= 4
    assert "about_summary" in res


def test_share_url_generation():
    url = linkedin_service.generate_share_url("Excited to launch our new AI co-pilot! #AI #Python")
    assert url.startswith("https://www.linkedin.com/feed/?shareActive=true&text=")
    assert "Excited" in url


def test_publish_or_share_fallback():
    # Test with open_browser=False to prevent popping open browser during test runs
    res = linkedin_service.publish_or_share(
        content="Testing Friday LinkedIn Agent automation pipeline.",
        hashtags=["DevTest", "Python"],
        open_browser=False,
        copy_clipboard=False
    )
    assert res["success"] is True
    assert "share_url" in res


def test_history_persistence():
    history = linkedin_service.get_posts_history(limit=5)
    assert isinstance(history, list)


def test_tool_dispatch_linkedin():
    play_cmd, result = dispatch_tool("generate_linkedin_post", {"topic": "Automated Code Review with AI"})
    assert result.get("result") == "ok"
    assert "content" in result
    assert play_cmd is not None
    assert play_cmd.get("action") == "open_linkedin_drawer"


def test_unicode_formatting():
    bold = linkedin_service.format_unicode("Code 123", style="bold")
    assert isinstance(bold, str)
    assert bold != "Code 123"
    assert len(bold) > 0

    italic = linkedin_service.format_unicode("Python", style="italic")
    assert isinstance(italic, str)
    assert italic != "Python"

    markdown_test = linkedin_service.format_unicode("Launch **Voice AI** with *Python*", style="auto")
    assert isinstance(markdown_test, str)
    assert "**" not in markdown_test


def test_git_to_post():
    res = linkedin_service.generate_post_from_git(".", commit_count=3)
    assert res["success"] is True
    assert len(res["content"]) > 30
    assert "commits_analyzed" in res
    assert "share_url" in res


def test_generate_hooks():
    res = linkedin_service.generate_hooks(topic="Zero-Latency Voice AI Assistant")
    assert res["success"] is True
    assert "hooks" in res
    assert len(res["hooks"]) == 5
    hook_types = [h["type"].lower() for h in res["hooks"]]
    assert "story" in hook_types
    assert any(t in hook_types for t in ["metric", "quantitative"])


def test_virality_score():
    sample_post = (
        "We built a real-time voice AI assistant in Python that speaks with zero lag.\n\n"
        "Here is what made it work:\n"
        "▸ WebSockets for bi-directional audio frames\n"
        "▸ In-memory ring buffer for audio playback\n"
        "▸ Custom VAD barge-in detection\n\n"
        "What is your biggest bottleneck with streaming voice AI?\n\n"
        "#AI #Python #SoftwareEngineering #VoiceAI"
    )
    score_res = linkedin_service.calculate_virality_score(sample_post)
    assert score_res["success"] is True
    assert 50 <= score_res["score"] <= 100
    assert "badge" in score_res
    assert isinstance(score_res["breakdown"], dict)
    assert len(score_res["actionable_tips"]) > 0


def test_generate_carousel_outline():
    res = linkedin_service.generate_carousel_outline(
        topic="5 Secrets to Sub-100ms Voice AI",
        target_slides=6,
        key_takeaways="FastAPI, WebSockets, Audio chunking"
    )
    assert res["success"] is True
    assert "slides" in res
    assert len(res["slides"]) >= 4
    first_slide = res["slides"][0]
    assert "slide_number" in first_slide
    assert "headline" in first_slide
    assert "bullets" in first_slide


def test_quick_outreach():
    res = linkedin_service.quick_outreach(
        prospect_input="Alex Rivera VP Engineering Stripe low-latency payments",
        user_goal="networking"
    )
    assert res["success"] is True
    assert "connection_note" in res
    # Strict limit: LinkedIn notes must be <= 300 chars
    assert len(res["connection_note"]) <= 300
    assert "inmail_draft" in res


def test_render_carousel_pdf():
    slides = [
        {"slide_number": 1, "headline": "Intro to Real-Time Voice AI", "bullets": ["Full duplex WebSockets", "Sub-100ms latency"]},
        {"slide_number": 2, "headline": "Audio Pipeline Architecture", "bullets": ["16kHz linear PCM", "Zero-deadzone VAD"]}
    ]
    res = linkedin_service.render_carousel_pdf(topic="Voice AI Architecture", slides=slides)
    assert res["success"] is True
    assert "pdf_url" in res
    assert res["total_slides"] == 2
    assert "pdf_path" in res


def test_render_code_card():
    code = "async def handle_stream():\n    async for chunk in audio_stream:\n        yield chunk"
    res = linkedin_service.render_code_card(code_text=code, language="python", filename="streaming.py")
    assert res["success"] is True
    assert "card_url" in res
    assert "card_path" in res
    assert res["lines_rendered"] == 3


def test_generate_comment_replies():
    post = "We built a real-time full-duplex voice AI assistant in Python."
    comment = "Impressive! How do you handle acoustic echo cancellation when speakers and mic are active?"
    res = linkedin_service.generate_comment_replies(post_content=post, comment_text=comment)
    assert res["success"] is True
    assert "replies" in res
    assert len(res["replies"]) == 3
    strategies = [r["strategy"] for r in res["replies"]]
    assert "technical" in strategies
    assert "socratic" in strategies
    assert "appreciation" in strategies


def test_get_golden_hour_info():
    info = linkedin_service.get_golden_hour_info()
    assert info["success"] is True
    assert "is_golden_hour" in info
    assert "local_day" in info
    assert "local_hour" in info
    assert "next_optimal_window" in info
    assert "recommendation" in info


def test_generate_ai_news_radar():
    res = linkedin_service.generate_ai_news_radar(custom_topic="Gemini 3.8 Flash Streaming")
    assert res["success"] is True
    assert "post_content" in res
    assert len(res["post_content"]) > 40
    assert len(res["hashtags"]) >= 3


def test_practice_capture_and_generate_post():
    res = linkedin_service.capture_and_generate_practice_post(user_notes="Practicing WebSocket audio streaming")
    assert res["success"] is True
    assert res["status"] == "VERIFIED_READY_TO_POST"
    assert "screenshot_path" in res
    assert "media_url" in res
    assert "post_content" in res
    assert len(res["hashtags"]) >= 3


def test_tool_dispatch_practice_and_radar():
    cmd1, res1 = dispatch_tool("capture_learning_screenshot_post", {"user_notes": "Unit test practice"})
    assert res1.get("result") == "ok"
    assert "post_content" in res1
    assert cmd1["action"] == "open_linkedin_drawer"
    assert "media_url" in cmd1

    cmd2, res2 = dispatch_tool("generate_ai_news_radar", {"topic": "DeepSeek MoE"})
    assert res2.get("result") == "ok"
    assert "post_content" in res2
    assert cmd2["action"] == "open_linkedin_drawer"


def test_linkedin_agent_api():
    from fastapi.testclient import TestClient
    from backend.linkedin_agent import app

    client = TestClient(app)

    # 1. Status
    r = client.get("/api/linkedin/status")
    assert r.status_code == 200

    # 2. Golden Hour
    r = client.get("/api/linkedin/schedule/golden-hour")
    assert r.status_code == 200
    assert "is_golden_hour" in r.json()

    # 3. Code Card
    r = client.post("/api/linkedin/code-card/generate", json={
        "code_text": "print('Hello Friday')",
        "language": "python",
        "filename": "hello.py"
    })
    assert r.status_code == 200
    assert r.json()["success"] is True

    # 4. Comment Reply
    r = client.post("/api/linkedin/comments/reply", json={
        "post_content": "AI Assistant Launch",
        "comment_text": "Looks great!"
    })
    assert r.status_code == 200
    assert len(r.json()["replies"]) == 3

    # 5. Execute practice post
    r = client.post("/api/linkedin/execute", json={
        "name": "capture_learning_screenshot_post",
        "args": {"user_notes": "API test"}
    })
    assert r.status_code == 200
    data = r.json()
    assert data["execution_result"]["status"] == "success"
    assert "media_url" in data["play_command"]


def test_link_and_unlink_account(monkeypatch):
    from backend.linkedin_agent import app
    from starlette.testclient import TestClient

    client = TestClient(app)

    # Mock resolve_user_profile to simulate successful verification
    monkeypatch.setattr(
        linkedin_service,
        "resolve_user_profile",
        lambda token: {"success": True, "person_urn": "urn:li:person:mock_123", "user_name": "Bharath Dev"}
    )

    # 1. Test Link Account
    r = client.post("/api/linkedin/link", json={"access_token": "mock_token_xyz"})
    assert r.status_code == 200
    res = r.json()
    assert res["success"] is True
    assert res["person_urn"] == "urn:li:person:mock_123"
    assert res["user_name"] == "Bharath Dev"

    # Verify status reflects linked state
    status = linkedin_service.get_status()
    assert status["api_configured"] is True
    assert status["user_name"] == "Bharath Dev"

    # 2. Test Unlink Account
    r_un = client.post("/api/linkedin/unlink")
    assert r_un.status_code == 200
    res_un = r_un.json()
    assert res_un["success"] is True

    status_un = linkedin_service.get_status()
    assert status_un["api_configured"] is False


def test_profile_context_linking_and_status():
    linkedin_service.unlink_account()
    # Test Option 2: Personal Profile Context Linking
    res = linkedin_service.save_profile_context(
        profile_url="https://www.linkedin.com/in/bharath-g-ai",
        user_name="Bharath G",
        domain_niche="AI Systems & Autonomous Agents",
        target_audience="Tech Founders, AI Recruiters, Lead Engineers"
    )
    assert res["success"] is True
    assert res["profile_url"] == "https://www.linkedin.com/in/bharath-g-ai"
    assert res["user_name"] == "Bharath G"
    assert res["domain_niche"] == "AI Systems & Autonomous Agents"

    # Status check
    st = linkedin_service.get_status()
    assert st["profile_linked"] is True
    assert "Bharath G" in st["connected_account"]
    assert "AI Systems" in st["connected_account"]

    # Context getter
    ctx = linkedin_service.get_profile_context()
    assert ctx["is_linked"] is True
    assert ctx["domain_niche"] == "AI Systems & Autonomous Agents"


def test_browser_session_detection():
    # Test Option 3: Browser Profile Session Detection
    res = linkedin_service.verify_browser_session()
    assert res["success"] is True
    assert res["browser"] == "Google Chrome"
    assert "chrome_installed" in res
    assert "user_data_dir" in res


def test_profile_context_api_and_tool_dispatch():
    from backend.linkedin_agent import app
    from starlette.testclient import TestClient
    from backend.tools import dispatch_tool

    client = TestClient(app)

    # 1. API: Save profile context
    r = client.post("/api/linkedin/profile-context", json={
        "profile_url": "https://www.linkedin.com/in/bharath-g-ai",
        "user_name": "Bharath G",
        "domain_niche": "AI Systems & Full-Stack",
        "target_audience": "Founders & AI Leads"
    })
    assert r.status_code == 200
    assert r.json()["success"] is True

    # 2. API: Get profile context
    r_get = client.get("/api/linkedin/profile-context")
    assert r_get.status_code == 200
    assert r_get.json()["domain_niche"] == "AI Systems & Full-Stack"

    # 3. API: Browser session detection
    r_br = client.get("/api/linkedin/browser-session")
    assert r_br.status_code == 200
    assert r_br.json()["browser"] == "Google Chrome"

    # 4. Tool dispatch: link_linkedin_profile_context
    cmd, tool_res = dispatch_tool("link_linkedin_profile_context", {
        "profile_url": "https://www.linkedin.com/in/bharath-test",
        "domain_niche": "Autonomous Systems"
    })
    assert tool_res["result"] == "ok"
    assert tool_res["profile_context"]["success"] is True
    assert cmd["action"] == "open_linkedin_drawer"

    # 5. Tool dispatch: verify_linkedin_browser_session
    cmd2, tool_res2 = dispatch_tool("verify_linkedin_browser_session", {})
    assert tool_res2["result"] == "ok"
    assert tool_res2["browser_session"]["browser"] == "Google Chrome"


def test_proofread_and_celebrate_endpoints():
    from backend.linkedin_agent import app
    from starlette.testclient import TestClient

    client = TestClient(app)

    # Test Proofread
    r_proof = client.post("/api/linkedin/post/proofread", json={
        "text": "building an ai assistant with real time voice barge in"
    })
    assert r_proof.status_code == 200
    data_proof = r_proof.json()
    assert data_proof["success"] is True
    assert len(data_proof["content"]) > 10

    # Test Celebrate
    r_celeb = client.post("/api/linkedin/celebrate", json={
        "occasion_type": "Project Launch",
        "details": "Released version 2.0 of Friday Voice Assistant"
    })
    assert r_celeb.status_code == 200
    data_celeb = r_celeb.json()
    assert data_celeb["success"] is True
    assert "content" in data_celeb


def test_schedule_post_management():
    from backend.linkedin_agent import app
    from starlette.testclient import TestClient

    client = TestClient(app)

    # Add schedule post
    r_add = client.post("/api/linkedin/schedule/add", json={
        "text": "Autonomous Friday schedule test post",
        "scheduled_time": "Tomorrow, 10:00 AM",
        "audience": "Anyone",
        "comments": "Anyone"
    })
    assert r_add.status_code == 200
    data_add = r_add.json()
    assert data_add["success"] is True
    item = data_add["post"]
    post_id = item["id"]
    assert item["scheduled_time"] == "Tomorrow, 10:00 AM"

    # List scheduled posts
    r_list = client.get("/api/linkedin/schedule/list")
    assert r_list.status_code == 200
    data_list = r_list.json()
    assert data_list["success"] is True
    assert any(p["id"] == post_id for p in data_list["posts"])

    # Cancel scheduled post
    r_del = client.delete(f"/api/linkedin/schedule/{post_id}")
    assert r_del.status_code == 200
    data_del = r_del.json()
    assert data_del["success"] is True


def test_poll_and_event_format_endpoints():
    from backend.linkedin_agent import app
    from starlette.testclient import TestClient

    client = TestClient(app)

    # Test Poll format
    r_poll = client.post("/api/linkedin/poll/format", json={
        "question": "Which architecture do you prefer for real-time voice agents?",
        "options": ["FastAPI + WebSocket", "gRPC bidirectional", "WebRTC Native", "Server-Sent Events"],
        "duration": "1 week"
    })
    assert r_poll.status_code == 200
    data_poll = r_poll.json()
    assert data_poll["success"] is True
    assert "FastAPI + WebSocket" in data_poll["content"]
    assert "POLL:" in data_poll["content"]

    # Test Event format
    r_event = client.post("/api/linkedin/event/format", json={
        "event_name": "Friday AI Voice Assistant v2 Showcase",
        "start_date": "2026-11-15",
        "start_time": "06:00 PM",
        "event_type": "Online",
        "description": "Live demo of sub-second neural voice barge-in and multi-agent coordination.",
        "speakers": "Bharath G"
    })
    assert r_event.status_code == 200
    data_event = r_event.json()
    assert data_event["success"] is True
    assert "Friday AI Voice Assistant" in data_event["content"]
    assert "2026-11-15" in data_event["content"]


def test_automation_endpoints():
    from backend.linkedin_agent import app
    from starlette.testclient import TestClient

    client = TestClient(app)

    # Test Git Auto Post
    r_git = client.post("/api/linkedin/auto/git")
    assert r_git.status_code == 200
    data_git = r_git.json()
    assert data_git["success"] is True
    assert len(data_git["content"]) > 20

    # Test Radar Auto Post
    r_radar = client.post("/api/linkedin/auto/radar")
    assert r_radar.status_code == 200
    data_radar = r_radar.json()
    assert data_radar["success"] is True
    assert len(data_radar["content"]) > 20

    # Test Golden hour
    r_gh = client.get("/api/linkedin/golden-hour")
    assert r_gh.status_code == 200
    data_gh = r_gh.json()
    assert data_gh["success"] is True
    assert "is_golden_hour" in data_gh







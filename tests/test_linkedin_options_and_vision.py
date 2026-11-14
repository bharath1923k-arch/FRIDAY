import os
import pytest
from pathlib import Path
from PIL import Image
from fastapi.testclient import TestClient

from backend.vision_service import capture_vision_frame
from backend.linkedin_service import linkedin_service
from backend.linkedin_agent import app

client = TestClient(app)


def test_automatic_screen_capture_reliability():
    """Verify automatic screenshot capture reliably captures desktop without black/blank frames."""
    res = capture_vision_frame()
    assert res["success"] is True
    assert "filepath" in res
    img_path = Path(res["filepath"])
    assert img_path.exists()
    assert img_path.stat().st_size > 5000  # Non-trivial image size

    with Image.open(img_path) as img:
        assert img.width > 800
        assert img.height > 600
        # Verify image is not pure uniform black/transparent
        colors = img.getcolors(maxcolors=2)
        assert colors is None or len(colors) > 1, "Captured screen is single-color black frame!"


def test_linkedin_options_enforcement_in_service():
    """Verify audience, comments, and schedule options are retained and enforced."""
    res = linkedin_service.publish_or_share(
        content="Testing options enforcement with Friday AI",
        hashtags=["#Python", "#AI"],
        audience="Connections only",
        comments="No one",
        scheduled_time="2026-11-05 at 14:00",
        media_path="frontend/media/bharath_avatar.png",
        open_browser=False,
        copy_clipboard=False
    )
    assert res["success"] is True
    assert res["audience"] == "Connections only"
    assert res["comments"] == "No one"
    assert res["scheduled_time"] == "2026-11-05 at 14:00"

    # Check post history
    history = linkedin_service.get_posts_history()
    assert len(history) > 0
    latest = history[0]
    assert latest.get("audience") == "Connections only"
    assert latest.get("comments") == "No one"
    assert latest.get("scheduled_time") == "2026-11-05 at 14:00"


def test_linkedin_agent_publish_api_enforces_options():
    """Verify the /api/linkedin/post/publish endpoint receives and enforces selected options."""
    payload = {
        "content": "Autonomous Friday LinkedIn Post with strict options enforcement",
        "audience": "Connections only",
        "comments": "Comments: Connections only",
        "scheduled_time": "2026-11-06 at 09:30",
        "media_path": "frontend/media/bharath_avatar.png",
        "open_browser": False,
        "copy_clipboard": False
    }
    response = client.post("/api/linkedin/post/publish", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["audience"] == "Connections only"
    assert data["comments"] == "Comments: Connections only"
    assert data["scheduled_time"] == "2026-11-06 at 09:30"


def test_practice_screen_vision_generator():
    """Verify Gemini multimodal vision captures live desktop and generates practice post."""
    res = linkedin_service.capture_and_generate_practice_post(user_notes="Unit test verification")
    assert res["success"] is True
    assert "content" in res
    assert len(res["content"]) > 50
    assert "image_path" in res
    assert Path(res["image_path"]).exists()
    assert res["status"] == "VERIFIED_READY_TO_POST"

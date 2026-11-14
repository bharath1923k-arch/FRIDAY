"""Tests for GitHub Agent Realtime Telemetry and Caching.

Verifies:
- get_realtime_overview() returns complete telemetry structure (user, streak, repositories, online status)
- In-memory caching prevents unnecessary API round-trips
- Cache invalidation flushes cached data
- FastAPI /api/github/realtime endpoints in raw_server and github_agent
"""
import pytest
from datetime import datetime, timezone
from unittest.mock import patch, MagicMock
from starlette.testclient import TestClient

from backend.github_service import GitHubService


@pytest.fixture
def mock_gh_service():
    service = GitHubService()
    service._token = "mock-token-12345"
    service._username = "test-agent-dev"
    return service


def test_get_realtime_overview_structure(mock_gh_service):
    with patch.object(mock_gh_service, "_request") as mock_req:
        def fake_request(endpoint, method="GET", data=None):
            if endpoint == "/user":
                return {
                    "success": True,
                    "data": {
                        "login": "test-agent-dev",
                        "name": "Test Agent",
                        "avatar_url": "https://example.com/avatar.png",
                        "html_url": "https://github.com/test-agent-dev",
                        "bio": "DevOps AI",
                        "public_repos": 5,
                        "total_private_repos": 2,
                        "followers": 10,
                        "following": 5
                    }
                }
            elif "/events" in endpoint:
                return {
                    "success": True,
                    "data": [
                        {
                            "type": "PushEvent",
                            "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                            "payload": {"commits": [{}, {}]}
                        }
                    ]
                }
            elif "/user/repos" in endpoint:
                return {
                    "success": True,
                    "data": [
                        {
                            "id": 101,
                            "name": "friday-core",
                            "full_name": "test-agent-dev/friday-core",
                            "private": False,
                            "html_url": "https://github.com/test-agent-dev/friday-core",
                            "description": "Core engine",
                            "stargazers_count": 12,
                            "forks_count": 3,
                            "language": "Python",
                            "updated_at": "2026-10-18T09:00:00Z"
                        }
                    ]
                }
            return {"success": False, "error": "Not mocked"}

        mock_req.side_effect = fake_request

        overview = mock_gh_service.get_realtime_overview(force_refresh=True)

        assert overview["success"] is True
        assert overview["online"] is True
        assert overview["agent_port"] == 8006
        assert overview["user"]["username"] == "test-agent-dev"
        assert overview["user"]["total_repos"] == 7
        assert overview["repo_count"] == 7
        assert overview["streak"]["success"] is True
        assert overview["streak"]["current_streak"] >= 1
        assert len(overview["repositories"]) == 1
        assert overview["repositories"][0]["name"] == "friday-core"


def test_realtime_overview_caching(mock_gh_service):
    with patch.object(mock_gh_service, "get_user_profile") as mock_prof:
        mock_prof.return_value = {
            "success": True,
            "user": {"username": "cached-user", "public_repos": 3}
        }
        with patch.object(mock_gh_service, "get_streak_and_contributions") as mock_streak:
            mock_streak.return_value = {"success": True, "current_streak": 2}
            with patch.object(mock_gh_service, "list_repositories") as mock_repos:
                mock_repos.return_value = {"success": True, "repositories": []}

                res1 = mock_gh_service.get_realtime_overview(force_refresh=True)
                assert res1["user"]["username"] == "cached-user"
                assert mock_prof.call_count == 1

                # Second call should use cache
                res2 = mock_gh_service.get_realtime_overview(force_refresh=False)
                assert res2["user"]["username"] == "cached-user"
                assert mock_prof.call_count == 1

                # Invalidation
                mock_gh_service.invalidate_cache()
                res3 = mock_gh_service.get_realtime_overview(force_refresh=False)
                assert mock_prof.call_count == 2


def test_github_agent_realtime_route():
    from backend.github_agent import app
    client = TestClient(app)

    with patch("backend.github_agent.github_service.get_realtime_overview") as mock_overview:
        mock_overview.return_value = {
            "success": True,
            "online": True,
            "agent_port": 8006,
            "user": {"username": "bharath1923k-arch", "total_repos": 4},
            "streak": {"current_streak": 0, "committed_today": False},
            "repositories": [],
            "repo_count": 4
        }
        resp = client.get("/api/github/realtime")
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert data["user"]["username"] == "bharath1923k-arch"


def test_raw_server_realtime_route():
    from backend.raw_server import app
    client = TestClient(app)

    unlock_res = client.post("/api/auth/master-key-unlock")
    assert unlock_res.status_code == 200
    token = unlock_res.json()["session_token"]

    with patch("backend.raw_server.github_service.get_realtime_overview") as mock_overview:
        mock_overview.return_value = {
            "success": True,
            "online": True,
            "agent_port": 8006,
            "user": {"username": "bharath1923k-arch", "total_repos": 4},
            "streak": {"current_streak": 0, "committed_today": False},
            "repositories": [],
            "repo_count": 4
        }

        resp = client.get("/api/github/realtime", headers={"X-Spidy-Session": token})
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert data["user"]["username"] == "bharath1923k-arch"
        assert data["repo_count"] == 4


def test_deep_analyze_repository(mock_gh_service):
    with patch.object(mock_gh_service, "_request") as mock_req:
        def fake_req(endpoint, method="GET", data=None):
            if "/repos/test-owner/test-voice-agent" in endpoint and "/readme" not in endpoint and "/releases" not in endpoint and "/commits" not in endpoint:
                return {
                    "success": True,
                    "data": {
                        "name": "test-voice-agent",
                        "full_name": "test-owner/test-voice-agent",
                        "html_url": "https://github.com/test-owner/test-voice-agent",
                        "description": "Ultra low latency WebRTC voice agent",
                        "stargazers_count": 3500,
                        "forks_count": 420,
                        "open_issues_count": 12,
                        "language": "Python",
                        "license": {"spdx_id": "MIT"},
                        "topics": ["voice-agent", "webrtc", "vad"],
                        "pushed_at": "2026-10-25T12:00:00Z"
                    }
                }
            elif "/readme" in endpoint:
                import base64
                sample_readme = base64.b64encode(b"# Test Voice Agent\nHigh performance audio streaming.").decode("utf-8")
                return {"success": True, "data": {"content": sample_readme}}
            elif "/releases/latest" in endpoint:
                return {
                    "success": True,
                    "data": {
                        "tag_name": "v2.1.0",
                        "name": "Release 2.1.0",
                        "html_url": "https://github.com/test-owner/test-voice-agent/releases/tag/v2.1.0",
                        "published_at": "2026-10-20T10:00:00Z"
                    }
                }
            elif "/commits" in endpoint:
                return {"success": True, "data": [{"sha": "abc1234"}]}
            return {"success": False, "error": "Not mocked"}

        mock_req.side_effect = fake_req

        result = mock_gh_service.deep_analyze_repository("https://github.com/test-owner/test-voice-agent.git", force_reanalyze=True)
        assert result["success"] is True
        assert result["repo_slug"] == "test-owner/test-voice-agent"
        assert result["stars"] == 3500
        assert result["latest_release_tag"] == "v2.1.0"
        
        deep = result["deep_analysis"]
        assert deep["overall_score"] >= 80
        assert "verdict_badge" in deep
        assert "architecture_style" in deep
        assert "working_quality" in deep
        assert "performance_benchmarks" in deep
        assert "friday_synergy" in deep
        assert len(deep["strengths"]) > 0


def test_radar_continuous_monitoring_lifecycle(mock_gh_service):
    # Test initial status
    status = mock_gh_service.get_radar_status()
    assert status["success"] is True
    assert status["running"] is False

    # Toggle to start
    t1 = mock_gh_service.toggle_continuous_monitor()
    assert t1["success"] is True
    assert t1["running"] is True
    assert mock_gh_service.get_radar_status()["running"] is True

    # Toggle to stop
    t2 = mock_gh_service.toggle_continuous_monitor()
    assert t2["success"] is True
    assert t2["running"] is False
    assert mock_gh_service.get_radar_status()["running"] is False


def test_realtime_pulse(mock_gh_service):
    pulse = mock_gh_service.get_realtime_pulse()
    assert pulse["success"] is True
    assert "timestamp" in pulse
    assert "monitor_running" in pulse
    assert "domains_count" in pulse
    assert pulse["domains_count"] >= 4


def test_radar_agent_routes():
    from backend.github_agent import app
    client = TestClient(app)

    with patch("backend.github_agent.github_service.get_realtime_pulse") as mock_pulse:
        mock_pulse.return_value = {
            "success": True,
            "timestamp": "2026-10-30T12:00:00Z",
            "monitor_running": True,
            "total_monitored_repos": 8
        }
        resp = client.get("/api/github/realtime/pulse")
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert data["monitor_running"] is True

    with patch("backend.github_agent.github_service.deep_analyze_repository") as mock_analyze:
        mock_analyze.return_value = {
            "success": True,
            "repo_slug": "snakers4/silero-vad",
            "deep_analysis": {"overall_score": 96, "verdict_badge": "PRODUCTION-GRADE (96/100)"}
        }
        resp = client.post("/api/github/radar/analyze", json={"repo": "snakers4/silero-vad", "force": True})
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert data["deep_analysis"]["overall_score"] == 96


def test_radar_raw_server_routes():
    from backend.raw_server import app
    client = TestClient(app)

    unlock_res = client.post("/api/auth/master-key-unlock")
    assert unlock_res.status_code == 200
    token = unlock_res.json()["session_token"]

    with patch("backend.raw_server.github_service.get_realtime_pulse") as mock_pulse:
        mock_pulse.return_value = {
            "success": True,
            "timestamp": "2026-10-30T12:00:00Z",
            "monitor_running": True,
            "total_monitored_repos": 12
        }
        resp = client.get("/api/github/realtime/pulse", headers={"X-Spidy-Session": token})
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert data["total_monitored_repos"] == 12


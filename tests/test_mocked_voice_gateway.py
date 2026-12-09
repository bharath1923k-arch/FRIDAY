import asyncio
import threading
from time import perf_counter
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from fastapi.testclient import TestClient

from backend import hardware_service, raw_server


@pytest.mark.parametrize("fail_primary", [False, True, "all", "cancel", "before-token", "synthesis"])
def test_authenticated_voice_stream_and_cleanup(monkeypatch, fail_primary):
    cancel_scenario = fail_primary in {"cancel", "before-token", "synthesis"}
    audio = b"\x01\x00" * 512
    output = b"\x02\x00" * 512
    token = "isolated-voice-token"

    class Provider:
        def __init__(self):
            self.events = asyncio.Queue()
            self.inputs = []

        async def send_realtime_input(self, **message):
            self.inputs.append(message)
            if message.get("audio_stream_end"):
                await self.events.put(self.response(b"stale"))
                await self.events.put(SimpleNamespace(
                    server_content=SimpleNamespace(turn_complete=True)
                ))
                await self.events.put(self.response(output))
            elif "audio" in message:
                await self.events.put(self.response(output))

        @staticmethod
        def response(data):
            part = SimpleNamespace(inline_data=SimpleNamespace(data=data))
            return SimpleNamespace(
                server_content=SimpleNamespace(model_turn=SimpleNamespace(parts=[part]))
            )

        async def receive(self):
            while True:
                yield await self.events.get()

    provider = Provider()
    context = AsyncMock()
    context.__aenter__.return_value = provider
    connect = Mock(return_value=context)
    if fail_primary:
        failed = AsyncMock()
        failed.__aenter__.side_effect = TimeoutError("mocked primary provider timeout")
        connect.side_effect = [failed, context] if fail_primary is True else None
        if (fail_primary == "all" or cancel_scenario):
            connect.return_value = failed
    monkeypatch.setattr(raw_server, "client", SimpleNamespace(
        aio=SimpleNamespace(live=SimpleNamespace(connect=connect))
    ))
    monkeypatch.setattr(raw_server, "build_live_config", lambda lang: {"language": lang})
    monkeypatch.setattr(raw_server, "session_mgr", Mock(
        validate_session=Mock(side_effect=lambda candidate: candidate == token),
        get_session_user=Mock(return_value="isolated-user"),
    ))
    limiter = Mock()
    limiter.is_locked.return_value = (False, 0)
    monkeypatch.setattr(raw_server, "auth_limiter", limiter)
    monkeypatch.setattr(raw_server, "active_voice_by_user", {})
    monkeypatch.setattr(hardware_service, "get_realtime_system_metrics", lambda: {"success": True})

    from backend.local_tts_service import tts_engine
    ollama_stream = Mock(return_value=iter([{"type": "token", "text": "Synthetic local answer."}]))
    released = threading.Event()
    closed = threading.Event()
    started = threading.Event()
    synthesis_started = threading.Event()

    def slow_stream(prompt, **kwargs):
        if prompt == "Next prompt":
            yield {"type": "token", "text": "Synthetic local answer."}
            return
        try:
            started.set()
            if fail_primary == "synthesis":
                yield {"type": "token", "text": "First synthetic sentence."}
            elif fail_primary != "before-token":
                yield {"type": "token", "text": "First token"}
            released.wait(0.75)
            yield {"type": "token", "text": "Stale token"}
        finally:
            closed.set()

    if cancel_scenario:
        ollama_stream.side_effect = slow_stream
    record_turn = Mock()
    monkeypatch.setattr(raw_server, "stream_chat_with_ollama", ollama_stream)
    monkeypatch.setattr(raw_server.memory, "add_turn", record_turn)
    monkeypatch.setattr(raw_server.fast_command_lexer, "match", lambda text: None)
    def synthesize(text):
        if fail_primary == "synthesis" and text == "First synthetic sentence.":
            synthesis_started.set()
            released.wait(0.75)
        return output

    monkeypatch.setattr(tts_engine, "synthesize_to_pcm16_bytes", synthesize)

    client = TestClient(raw_server.app, client=("192.0.2.5", 55555))
    headers = {"origin": "http://localhost:8000", "x-spidy-session": token}
    with client.websocket_connect("/ws?lang=auto", headers=headers) as ws:
        status = ws.receive_json()
        if (fail_primary == "all" or cancel_scenario):
            assert status["engine"] == "ollama"
            assert ws.receive_json()["type"] == "telemetry_metrics"
            ws.send_json({"type": "text", "text": "Synthetic prompt"})
            assert ws.receive_json()["role"] == "user"
            assert ws.receive_json()["type"] == "speaking_started"
            if cancel_scenario:
                assert started.wait(2)
                if fail_primary == "synthesis":
                    assert ws.receive_json()["text"] == "First synthetic sentence."
                    assert synthesis_started.wait(2)
                elif fail_primary == "cancel":
                    assert ws.receive_json()["text"] == "First token"
                interrupt_started = perf_counter()
                ws.send_json({"type": "interrupted"})
                ws.send_json({"type": "interrupted"})
                ws.send_json({"type": "toggle_vision", "active": True})
                try:
                    observed = ws.receive_json()
                    assert observed["type"] == "vision_status"
                    print(f"{fail_primary} interruption-to-control acknowledgement: "
                          f"{(perf_counter() - interrupt_started) * 1000:.2f} ms")
                    assert not released.is_set()
                finally:
                    released.set()
                assert closed.wait(2)
                ws.send_json({"type": "text", "text": "Next prompt"})
                assert ws.receive_json()["text"] == "Next prompt"
                assert ws.receive_json()["type"] == "speaking_started"
                assert ws.receive_json()["text"] == "Synthetic local answer."
                assert ws.receive_bytes() == output
                assert ws.receive_json()["type"] == "turn_complete"
            else:
                assert ws.receive_json()["text"] == "Synthetic local answer."
                assert ws.receive_bytes() == output
                assert ws.receive_json()["type"] == "turn_complete"
                ollama_stream.assert_called_once()
                assert ollama_stream.call_args.kwargs["user_id"] == "isolated-user"
                assert all(call.kwargs["user_id"] == "isolated-user" for call in record_turn.call_args_list)
        else:
            assert status["engine"] == "gemini"
            assert (status["model"] != raw_server.MODEL) == fail_primary
            assert ws.receive_json()["type"] == "telemetry_metrics"
            ws.send_bytes(b"\x01")
            ws.send_bytes(audio)
            assert ws.receive_json()["type"] == "speaking_started"
            assert ws.receive_bytes() == output
            assert [message["audio"].data for message in provider.inputs] == [audio]

            ws.send_json({"type": "interrupted"})
            ws.send_json({"type": "turn_end"})
            assert ws.receive_json()["type"] == "speaking_started"
            assert ws.receive_bytes() == output

    if (fail_primary == "all" or cancel_scenario):
        assert connect.call_count >= 2
        context.__aexit__.assert_not_awaited()
    else:
        assert connect.call_count == (2 if fail_primary else 1)
        context.__aexit__.assert_awaited_once()
    assert not raw_server.active_voice_by_user
    assert token not in raw_server.session_active_websockets

def test_two_authenticated_users_keep_separate_voice_sessions(monkeypatch):
    sessions = []

    class Provider:
        def __init__(self):
            self.audio = asyncio.Queue()

        async def send_realtime_input(self, **message):
            await self.audio.put(message["audio"].data)

        async def receive(self):
            while True:
                data = await self.audio.get()
                part = SimpleNamespace(inline_data=SimpleNamespace(data=data))
                yield SimpleNamespace(server_content=SimpleNamespace(
                    model_turn=SimpleNamespace(parts=[part])
                ))

    def connect(**kwargs):
        context = AsyncMock()
        context.__aenter__.return_value = Provider()
        sessions.append(context)
        return context

    monkeypatch.setattr(raw_server, "client", SimpleNamespace(
        aio=SimpleNamespace(live=SimpleNamespace(connect=connect))
    ))
    monkeypatch.setattr(raw_server, "build_live_config", lambda lang: {})
    identities = {"test-a": "user-a", "test-b": "user-b"}
    monkeypatch.setattr(raw_server, "session_mgr", Mock(
        validate_session=Mock(side_effect=identities.__contains__),
        get_session_user=Mock(side_effect=identities.__getitem__),
    ))
    limiter = Mock()
    limiter.is_locked.return_value = (False, 0)
    monkeypatch.setattr(raw_server, "auth_limiter", limiter)
    monkeypatch.setattr(hardware_service, "get_realtime_system_metrics", lambda: {"success": True})
    client = TestClient(raw_server.app, client=("192.0.2.5", 55555))

    def socket_for(token):
        return client.websocket_connect("/ws", headers={
            "origin": "http://localhost:8000",
            "x-spidy-session": token,
        })

    def initialize(ws):
        assert ws.receive_json()["engine"] == "gemini"
        assert ws.receive_json()["type"] == "telemetry_metrics"

    def exchange(ws, audio):
        ws.send_bytes(audio)
        assert ws.receive_json()["type"] == "speaking_started"
        assert ws.receive_bytes() == audio

    with socket_for("test-b") as b:
        initialize(b)
        with socket_for("test-a") as a:
            initialize(a)
            a.send_bytes(b"\x10\x00" * 512)
            b.send_bytes(b"\x11\x00" * 512)
            assert a.receive_json()["type"] == "speaking_started"
            assert b.receive_json()["type"] == "speaking_started"
            assert a.receive_bytes() == b"\x10\x00" * 512
            assert b.receive_bytes() == b"\x11\x00" * 512
        with socket_for("test-a") as a_again:
            initialize(a_again)
            exchange(a_again, b"\x12\x00" * 512)
            a_again.send_json({"type": "interrupted"})
        b.send_json({"type": "playback_drained"})
        exchange(b, b"\x13\x00" * 512)
        assert sessions[0].__aexit__.await_count == 0
        assert "test-b" in raw_server.session_active_websockets
    assert len(sessions) == 3
    for context in sessions:
        context.__aexit__.assert_awaited_once()
    assert not raw_server.session_active_websockets
    assert not raw_server.active_voice_by_user

@pytest.mark.parametrize("revoke", [False, True])
def test_ollama_pending_tool_is_not_dispatched(monkeypatch, revoke):
    import json
    from backend import ollama_service

    response_closed = threading.Event()

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            response_closed.set()

        def __iter__(self):
            yield json.dumps({
                "message": {"tool_calls": [{"function": {"name": "mock_action", "arguments": {}}}]},
                "done": True,
            }).encode()

    dispatch = Mock()
    request = Mock(return_value=Response())
    monkeypatch.setattr(ollama_service, "resolve_model", lambda *args, **kwargs: "mock-model")
    monkeypatch.setattr(ollama_service.memory, "get_context_summary", lambda **kwargs: "")
    monkeypatch.setattr(ollama_service, "get_friday_instruction_local", lambda *args, **kwargs: "")
    monkeypatch.setattr(ollama_service, "format_tools_for_ollama", lambda *args: [])
    monkeypatch.setattr(ollama_service.urllib.request, "urlopen", request)
    monkeypatch.setattr(ollama_service, "dispatch_tool", dispatch)
    cancelled = threading.Event()
    permitted = Mock(return_value=True)
    stream = ollama_service.stream_chat_with_ollama(
        "mock request", cancelled=cancelled, can_start_tool=permitted,
    )
    assert next(stream)["type"] == "start"
    assert next(stream)["type"] == "tool_start"
    if revoke:
        permitted.return_value = False
    else:
        cancelled.set()
    assert list(stream) == []
    assert response_closed.is_set()
    dispatch.assert_not_called()
    request.assert_called_once()

@pytest.mark.parametrize("sample", range(5))
def test_concurrent_ollama_cancellation_and_reconnect(monkeypatch, sample):
    from contextlib import ExitStack
    from backend.local_tts_service import tts_engine

    manager = raw_server.SessionManager()
    tokens = {
        "token-a": manager.create_session(user_id="user-a"),
        "token-b": manager.create_session(user_id="user-b"),
    }
    expired = manager.create_session(user_id="user-a", ttl_seconds=-1)
    monkeypatch.setattr(raw_server, "session_mgr", manager)
    limiter = Mock()
    limiter.is_locked.return_value = (False, 0)
    monkeypatch.setattr(raw_server, "auth_limiter", limiter)
    monkeypatch.setattr(raw_server, "active_voice_by_user", {})
    monkeypatch.setattr(raw_server, "session_active_websockets", {})
    monkeypatch.setattr(hardware_service, "get_realtime_system_metrics", lambda: {})
    monkeypatch.setattr(raw_server.memory, "add_turn", Mock())
    monkeypatch.setattr(raw_server.fast_command_lexer, "match", lambda text: None)
    monkeypatch.setattr(tts_engine, "synthesize_to_pcm16_bytes", lambda text: b"\x01\x00")

    class Gate:
        def __init__(self):
            self.release = threading.Event()
            self.closed = threading.Event()
            self.close_count = 0
            self.cancelled = None

    gates = {name: Gate() for name in ("A1", "B1", "A2", "B2", "A3", "B3", "A4", "A5", "B5")}
    owners = {}

    def stream(prompt, *, user_id, cancelled, **kwargs):
        gate = gates[prompt]
        gate.cancelled = cancelled
        owners[prompt] = user_id
        try:
            yield {"type": "token", "text": prompt + " first"}
            assert gate.release.wait(5), prompt
            yield {"type": "token", "text": prompt + " final."}
        finally:
            gate.close_count += 1
            gate.closed.set()

    monkeypatch.setattr(raw_server, "stream_chat_with_ollama", stream)
    client = TestClient(raw_server.app, client=("192.0.2.5", 55555))

    def connect(stack, token):
        ws = stack.enter_context(client.websocket_connect("/ws?engine=ollama", headers={
            "origin": "http://localhost:8000", "x-spidy-session": tokens[token],
        }))
        assert ws.receive_json()["engine"] == "ollama"
        assert ws.receive_json()["type"] == "telemetry_metrics"
        return ws

    def begin(ws, prompt):
        ws.send_json({"type": "text", "text": prompt})
        assert ws.receive_json()["text"] == prompt
        assert ws.receive_json()["type"] == "speaking_started"
        assert ws.receive_json()["text"] == prompt + " first"

    def marker(ws):
        ws.send_json({"type": "toggle_vision", "active": True})
        assert ws.receive_json()["type"] == "vision_status"

    def finish(ws, prompt):
        gates[prompt].release.set()
        assert ws.receive_json()["text"] == prompt + " final."
        assert ws.receive_bytes() == b"\x01\x00"
        assert ws.receive_json()["type"] == "turn_complete"

    try:
        with ExitStack() as b_stack, ExitStack() as a_stack:
            a, b = connect(a_stack, "token-a"), connect(b_stack, "token-b")
            begin(a, "A1")
            begin(b, "B1")
            start = perf_counter()
            a.send_json({"type": "interrupted"})
            marker(a)
            print(f"phase8 ack {(perf_counter() - start) * 1000:.2f}")
            assert gates["A1"].cancelled.is_set() and not gates["B1"].cancelled.is_set()
            start = perf_counter()
            gates["A1"].release.set()
            assert gates["A1"].closed.wait(2)
            print(f"phase8 close {(perf_counter() - start) * 1000:.2f}")
            marker(a)
            finish(b, "B1")

            begin(a, "A2")
            begin(b, "B2")
            start = perf_counter()
            b.send_json({"type": "interrupted"})
            marker(b)
            print(f"phase8 ack {(perf_counter() - start) * 1000:.2f}")
            assert gates["B2"].cancelled.is_set() and not gates["A2"].cancelled.is_set()
            start = perf_counter()
            gates["B2"].release.set()
            assert gates["B2"].closed.wait(2)
            print(f"phase8 close {(perf_counter() - start) * 1000:.2f}")
            marker(b)
            finish(a, "A2")

            begin(a, "A3")
            begin(b, "B3")
            a.close()
            # A new socket queues frames on a distinct connection while the old provider is blocked.
            with ExitStack() as reconnect_stack:
                a_new = connect(reconnect_stack, "token-a")
                begin(a_new, "A4")
                assert gates["A3"].cancelled.wait(2)
                assert not gates["A3"].closed.is_set()
                gates["A3"].release.set()
                assert gates["A3"].closed.wait(2)
                marker(a_new)
                finish(b, "B3")
                finish(a_new, "A4")
                begin(a_new, "A5")
                begin(b, "B5")
                a_new.send_json({"type": "interrupted"})
                b.send_json({"type": "interrupted"})
                marker(a_new)
                marker(b)
                for name in ("A5", "B5"):
                    assert gates[name].cancelled.is_set()
                    gates[name].release.set()
                    assert gates[name].closed.wait(2)
                marker(a_new)
                marker(b)
        for name, gate in gates.items():
            assert gate.closed.wait(2)
            assert gate.close_count == 1
            assert owners[name] == "user-" + name[0].lower()

        manager.revoke_session(tokens["token-a"])
        for denied_token in (expired, tokens["token-a"]):
            with client.websocket_connect("/ws?engine=ollama", headers={
                "origin": "http://localhost:8000", "x-spidy-session": denied_token,
            }) as denied:
                assert denied.receive_json()["code"] == "AUTH_REQUIRED"
        assert not raw_server.active_voice_by_user
        assert not raw_server.session_active_websockets
    finally:
        for gate in gates.values():
            gate.release.set()

def test_synthetic_conversation_history_is_scoped(tmp_path):
    from backend.memory_service import SQLiteMemoryService

    memory = SQLiteMemoryService(db_path=tmp_path / "isolated-conversations.db")
    memory.add_turn("friday", "Synthetic answer for A", user_id="user-a")
    memory.add_turn("friday", "Synthetic answer for B", user_id="user-b")
    assert memory.get_recent_turns(user_id="user-a") == [
        {"role": "friday", "text": "Synthetic answer for A"}
    ]
    assert memory.get_recent_turns(user_id="user-b") == [
        {"role": "friday", "text": "Synthetic answer for B"}
    ]

def test_ollama_deadline_contains_blocked_workers(monkeypatch):
    manager = raw_server.SessionManager()
    token = manager.create_session(user_id="deadline-user")
    monkeypatch.setattr(raw_server, "session_mgr", manager)
    limiter = Mock()
    limiter.is_locked.return_value = (False, 0)
    monkeypatch.setattr(raw_server, "auth_limiter", limiter)
    monkeypatch.setattr(raw_server, "OLLAMA_VOICE_DEADLINE_SECONDS", 0.15)
    slots = threading.BoundedSemaphore(1)
    monkeypatch.setattr(raw_server, "ollama_voice_slots", slots)
    monkeypatch.setattr(raw_server.memory, "add_turn", Mock())
    monkeypatch.setattr(raw_server.fast_command_lexer, "match", lambda text: None)
    monkeypatch.setattr(hardware_service, "get_realtime_system_metrics", lambda: {})
    release = threading.Event()
    cancelled_events = []

    def blocked(prompt, *, cancelled, request_timeout, **kwargs):
        assert request_timeout == raw_server.OLLAMA_VOICE_IO_TIMEOUT_SECONDS
        if prompt == "Provider error":
            yield {"type": "error", "error": "internal-only diagnostic"}
            return
        cancelled_events.append(cancelled)
        assert release.wait(5)
        yield {"type": "token", "text": "Late output"}

    provider = Mock(side_effect=blocked)
    monkeypatch.setattr(raw_server, "stream_chat_with_ollama", provider)
    headers = {"origin": "http://localhost:8000", "x-spidy-session": token}
    client = TestClient(raw_server.app, client=("192.0.2.5", 55555))
    try:
        with client.websocket_connect("/ws?engine=ollama", headers=headers) as ws:
            ws.receive_json()
            ws.receive_json()

            for prompt, error in [
                ("First request", "Local model response timed out."),
                ("Second request", "Local model is busy. Try again shortly."),
            ]:
                ws.send_json({"type": "text", "text": prompt})
                assert ws.receive_json()["text"] == prompt
                assert ws.receive_json()["type"] == "speaking_started"
                assert ws.receive_json() == {"type": "error", "message": error}
                assert ws.receive_json()["type"] == "turn_complete"
            provider.assert_called_once()
            assert cancelled_events[0].is_set()
            assert not slots.acquire(blocking=False)
            release.set()
            assert slots.acquire(timeout=2)
            slots.release()
            ws.send_json({"type": "toggle_vision", "active": True})
            assert ws.receive_json()["type"] == "vision_status"
            ws.send_json({"type": "text", "text": "Provider error"})
            assert ws.receive_json()["text"] == "Provider error"
            assert ws.receive_json()["type"] == "speaking_started"
            assert ws.receive_json() == {"type": "error", "message": "Local model request failed."}
            assert ws.receive_json()["type"] == "turn_complete"
    finally:
        release.set()


def test_logout_revokes_active_socket_without_closing_other_user(monkeypatch):
    from contextlib import asynccontextmanager

    @asynccontextmanager
    async def no_startup(app):
        yield

    manager = raw_server.SessionManager()
    token_a = manager.create_session(user_id="logout-a")
    token_b = manager.create_session(user_id="logout-b")
    monkeypatch.setattr(raw_server.app.router, "lifespan_context", no_startup)
    monkeypatch.setattr(raw_server, "session_mgr", manager)
    limiter = Mock()
    limiter.is_locked.return_value = (False, 0)
    monkeypatch.setattr(raw_server, "auth_limiter", limiter)
    monkeypatch.setattr(hardware_service, "get_realtime_system_metrics", lambda: {})

    release = threading.Event()
    closed = threading.Event()
    cancellation = []

    def provider(prompt, *, cancelled, **kwargs):
        cancellation.append(cancelled)
        try:
            yield {"type": "token", "text": "Before logout"}
            assert release.wait(3)
            yield {"type": "token", "text": "After logout"}
        finally:
            closed.set()

    monkeypatch.setattr(raw_server, "stream_chat_with_ollama", provider)
    monkeypatch.setattr(raw_server.memory, "add_turn", Mock())
    monkeypatch.setattr(raw_server.fast_command_lexer, "match", lambda text: None)

    def headers(token):
        return {"origin": "http://localhost:8000", "x-spidy-session": token}

    with TestClient(raw_server.app, client=("192.0.2.5", 55555)) as client:
        with client.websocket_connect("/ws?engine=ollama", headers=headers(token_a)) as a:
            with client.websocket_connect("/ws?engine=ollama", headers=headers(token_b)) as b:
                for ws in (a, b):
                    assert ws.receive_json()["engine"] == "ollama"
                    assert ws.receive_json()["type"] == "telemetry_metrics"
                a.send_json({"type": "text", "text": "Synthetic request"})
                assert a.receive_json()["role"] == "user"
                assert a.receive_json()["type"] == "speaking_started"
                assert a.receive_json()["text"] == "Before logout"
                verify = client.get("/api/auth/verify", headers=headers(token_a))
                assert verify.status_code == 200
                assert verify.json() == {"authenticated": True, "type": "session"}
                response = client.post("/api/auth/logout", headers=headers(token_a))
                assert response.status_code == 200
                assert response.json()["success"] is True
                assert not manager.validate_session(token_a)
                verify = client.get("/api/auth/verify", headers=headers(token_a))
                assert verify.status_code == 200
                assert verify.json() == {"authenticated": False}
                assert a.receive()["code"] == 4001
                b.send_json({"type": "toggle_vision", "active": True})
                assert b.receive_json()["type"] == "vision_status"
                assert manager.validate_session(token_b)
            assert cancellation[0].wait(1)
            release.set()
            assert closed.wait(2)

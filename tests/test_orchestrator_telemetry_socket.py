from unittest.mock import AsyncMock, Mock

import pytest
from fastapi import WebSocketDisconnect

from backend import orchestrator_agent
from backend import security_config


@pytest.mark.parametrize(
    ("host", "headers", "permitted"),
    [
        ("127.0.0.1", {}, True),
        ("127.0.0.1", {"origin": "https://untrusted.invalid"}, False),
        ("127.0.0.1", {"origin": "http://localhost:8000", "sec-fetch-site": "cross-site"}, False),
        ("192.0.2.1", {}, False),
        ("192.0.2.1", {"x-friday-internal-token": "dummy-ipc-for-test"}, True),
    ],
)
def test_telemetry_handshake_and_cleanup(monkeypatch, host, headers, permitted):
    monkeypatch.setattr(security_config, "FRIDAY_IPC_TOKEN", "dummy-ipc-for-test")
    probe = Mock(return_value={"cluster_status": "ONLINE"})
    monkeypatch.setattr(orchestrator_agent.orchestrator_service, "probe_all_agents", probe)
    ws = Mock(client=Mock(host=host), headers=headers)
    ws.accept = AsyncMock()
    ws.close = AsyncMock()
    ws.send_text = AsyncMock(side_effect=WebSocketDisconnect)
    with pytest.raises(StopIteration):
        orchestrator_agent.telemetry_websocket(ws).send(None)

    if permitted:
        ws.accept.assert_awaited_once()
        ws.close.assert_not_awaited()
        ws.send_text.assert_awaited_once()
        assert '"type": "telemetry_pulse"' in ws.send_text.await_args.args[0]
        probe.assert_called_once()
    else:
        ws.accept.assert_not_awaited()
        ws.close.assert_awaited_once_with(code=1008)
        probe.assert_not_called()
    assert ws not in orchestrator_agent.active_ws_clients

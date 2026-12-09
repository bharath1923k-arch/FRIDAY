from unittest.mock import Mock
import run_friday as launcher

def test_occupied_port_and_repeated_start_skip_foreign_worker(monkeypatch):
    occupied = iter([False, True, True])
    spawn = Mock()
    monkeypatch.setattr(launcher, "is_port_in_use", lambda port: next(occupied))
    monkeypatch.setattr(launcher.subprocess, "Popen", spawn)
    agent = launcher.AGENTS[-1]
    assert launcher.start_agent(agent) is spawn.return_value
    assert launcher.start_agent(agent) is None
    assert launcher.start_agent(agent) is None
    spawn.assert_called_once()

def test_shutdown_uses_tracked_handles_even_after_worker_crash(monkeypatch):
    import pytest

    worker = Mock(pid=123, **{"poll.return_value": 1})
    agent = launcher.AGENTS[-1]
    monkeypatch.setattr(launcher, "processes", [(None, agent), (worker, agent)])
    monkeypatch.setattr(launcher, "enable_remote_tunnel", False)
    forbidden = Mock(side_effect=AssertionError("Unexpected shell action"))
    monkeypatch.setattr(launcher.subprocess, "Popen", forbidden)
    monkeypatch.setattr(launcher.os, "kill", forbidden)
    with pytest.raises(SystemExit) as result:
        launcher.shutdown()
    assert result.value.code == 0
    worker.terminate.assert_called_once()
    forbidden.assert_not_called()

def test_launch_error_recovers_without_killing_port_owner(monkeypatch):
    from unittest.mock import Mock

    worker = Mock()
    spawn = Mock(side_effect=[OSError("synthetic spawn failure"), worker])
    monkeypatch.setattr(launcher.subprocess, "Popen", spawn)
    monkeypatch.setattr(launcher, "is_port_in_use", Mock(side_effect=[False, True, False]))
    agent = launcher.AGENTS[0]
    assert launcher.start_agent(agent) is None
    assert launcher.start_agent(agent) is None
    assert launcher.start_agent(agent) is worker
    assert spawn.call_count == 2

def test_supervisor_starts_gateway_last_and_recovers_failed_worker(monkeypatch):
    import pytest

    crashed = Mock(pid=101, **{"poll.return_value": 1})
    gateway = Mock(pid=102, **{"poll.return_value": None})
    replacement = Mock(pid=103, **{"poll.return_value": None})
    agents = [launcher.AGENTS[0], launcher.AGENTS[-1]]
    spawn = Mock(side_effect=[crashed, gateway, replacement])
    monkeypatch.setattr(launcher, "AGENTS", agents)
    monkeypatch.setattr(launcher, "processes", [])
    monkeypatch.setattr(launcher, "enable_remote_tunnel", False)
    monkeypatch.setattr(launcher, "start_agent", spawn)
    monkeypatch.setattr(launcher, "is_port_in_use", lambda port: False)
    monkeypatch.setattr(launcher.signal, "signal", Mock())
    monkeypatch.setattr(launcher.sys, "argv", ["run_friday.py"])
    monkeypatch.setattr(launcher.time, "sleep", Mock(side_effect=[None, None, KeyboardInterrupt]))
    with pytest.raises(SystemExit) as exit_info:
        launcher.main()
    assert exit_info.value.code == 0
    assert [call.args[0] for call in spawn.call_args_list] == [agents[0], agents[1], agents[0]]
    crashed.terminate.assert_not_called()
    gateway.terminate.assert_called_once()
    replacement.terminate.assert_called_once()

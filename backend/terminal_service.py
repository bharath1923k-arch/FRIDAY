"""Safe Windows Terminal & PowerShell Command Execution Service for Friday."""
import subprocess
import logging
import shlex

from backend.security_config import is_dangerous_terminal_command

log = logging.getLogger("terminal-service")

BLOCKED_KEYWORDS = ["format", "rmdir /s", "del /f /s /q", "drop database", "shutdown /r /t 0"]

def execute_terminal_command(command: str) -> str:
    """Execute a PowerShell / CMD terminal command safely and return output."""
    if not command or not command.strip():
        return "No command provided."
    
    is_danger, reason = is_dangerous_terminal_command(command)
    if is_danger:
        return f"Command execution blocked for security reasons: {reason}"

    try:
        log.info("Executing terminal command: %s", command)
        res = subprocess.run(
            ["powershell", "-Command", command],
            capture_output=True,
            text=True,
            timeout=10
        )
        output = res.stdout.strip() if res.stdout else ""
        errors = res.stderr.strip() if res.stderr else ""

        if res.returncode == 0:
            if not output:
                return "Command executed successfully (no output returned)."
            # Limit output to 1000 characters for concise voice reading
            if len(output) > 1000:
                output = output[:1000] + "\n... [output truncated]"
            return output
        else:
            return f"Command failed with exit code {res.returncode}:\n{errors or output}"
    except subprocess.TimeoutExpired:
        return "Command timed out after 10 seconds."
    except Exception as e:
        log.error("Error executing command '%s': %s", command, e)
        return f"Execution error: {e}"

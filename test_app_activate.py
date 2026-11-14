"""Test WScript.Shell AppActivate for instant window pop-up on Windows."""
import os
import subprocess

def pop_up_friday():
    ps_cmd = """
    $ws = New-Object -ComObject WScript.Shell
    $activated = $ws.AppActivate('Spider-Suit')
    if (-not $activated) { $activated = $ws.AppActivate('Friday') }
    if (-not $activated) { $activated = $ws.AppActivate('127.0.0.1:8000') }
    if (-not $activated) {
        # Launch Chrome App Mode if window not active
        $chromePaths = @(
            "$env:ProgramFiles\\Google\\Chrome\\Application\\chrome.exe",
            "${env:ProgramFiles(x86)}\\Google\\Chrome\\Application\\chrome.exe",
            "$env:LocalAppData\\Google\\Chrome\\Application\\chrome.exe",
            "${env:ProgramFiles(x86)}\\Microsoft\\Edge\\Application\\msedge.exe"
        )
        foreach ($p in $chromePaths) {
            if (Test-Path $p) {
                Start-Process $p -ArgumentList "--app=http://127.0.0.1:8000"
                break
            }
        }
    }
    """
    try:
        subprocess.run(["powershell", "-Command", ps_cmd], capture_output=True, text=True)
        print("WScript.Shell AppActivate executed successfully!")
    except Exception as e:
        print(f"AppActivate error: {e}")

if __name__ == "__main__":
    pop_up_friday()

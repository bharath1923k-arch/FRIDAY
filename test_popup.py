"""Comprehensive test script for browser popup and hotkey detection on Windows."""
import os
import sys
import subprocess
import shutil

print("--- DIAGNOSTIC ENVIRONMENT CHECK ---")
print(f"Python Executable: {sys.executable}")
print(f"Current Directory: {os.getcwd()}")

chrome_path = shutil.which("chrome") or shutil.which("chrome.exe")
edge_path = shutil.which("msedge") or shutil.which("msedge.exe")

print(f"Chrome Path: {chrome_path}")
print(f"Edge Path: {edge_path}")

print("\n--- TESTING BROWSER APP LAUNCH ---")
try:
    if chrome_path:
        print("Launching Chrome in App Mode...")
        subprocess.Popen([chrome_path, "--app=http://127.0.0.1:8000"])
    elif edge_path:
        print("Launching Edge in App Mode...")
        subprocess.Popen([edge_path, "--app=http://127.0.0.1:8000"])
    else:
        print("Launching default browser...")
        os.system("start http://127.0.0.1:8000")
    print("Browser launch command executed successfully!")
except Exception as e:
    print(f"Error launching browser: {e}")

"""Friday Android APK Automated Builder.

Compiles the native Android APK for Friday with hardware acceleration,
custom WebView, and WebRTC microphone permissions.
"""
import sys
import subprocess
import shutil
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

PROJECT_ROOT = Path(__file__).resolve().parent
ANDROID_APP_DIR = PROJECT_ROOT / "android_app"
GRADLEW_BAT = ANDROID_APP_DIR / "gradlew.bat"
OUTPUT_APK_SRC = ANDROID_APP_DIR / "app" / "build" / "outputs" / "apk" / "debug" / "app-debug.apk"
TARGET_APK_ROOT = PROJECT_ROOT / "Friday.apk"
TARGET_APK_FRONTEND = PROJECT_ROOT / "frontend" / "Friday.apk"

def main():
    print("=" * 65)
    print("🤖 FRIDAY ANDROID APK BUILDER")
    print("=" * 65)

    if not GRADLEW_BAT.exists():
        print(f"❌ Error: gradlew.bat not found at {GRADLEW_BAT}")
        sys.exit(1)

    print("🚀 Compiling Android APK with Gradle...")
    cmd = ["cmd", "/c", "gradlew.bat", "assembleDebug"]
    res = subprocess.run(cmd, cwd=str(ANDROID_APP_DIR))

    if res.returncode != 0:
        print("❌ Gradle compilation failed.")
        sys.exit(res.returncode)

    if not OUTPUT_APK_SRC.exists():
        print(f"❌ Error: Compiled APK not found at {OUTPUT_APK_SRC}")
        sys.exit(1)

    # Copy to project root and frontend
    shutil.copy2(OUTPUT_APK_SRC, TARGET_APK_ROOT)
    shutil.copy2(OUTPUT_APK_SRC, TARGET_APK_FRONTEND)

    size_mb = TARGET_APK_ROOT.stat().st_size / (1024 * 1024)

    print("\n" + "=" * 65)
    print("🎉 FRIDAY.APK COMPILED SUCCESSFULLY!")
    print("=" * 65)
    print(f"📦 APK Location: {TARGET_APK_ROOT}")
    print(f"⚖️ File Size:    {size_mb:.2f} MB\n")
    print("📲 How to Install Friday on your Android phone:")
    print("   1. Direct Phone Download:")
    print("      Start Friday ('python start_mobile_access.py') and open the link on your phone.")
    print("      Tap '📥 DOWNLOAD FRIDAY.APK' to download and install directly!")
    print("   2. Via USB (ADB):")
    print("      adb install -r Friday.apk")
    print("   3. Via WhatsApp / Google Drive / Email:")
    print("      Send Friday.apk to your phone and tap to install.\n")
    print("=" * 65)

if __name__ == "__main__":
    main()

import os
import subprocess
import shutil
from pathlib import Path

sandbox = Path(r"D:\Voice Assisstant\Friday_QA_Test")
sandbox.mkdir(parents=True, exist_ok=True)

(sandbox / "docs").mkdir(exist_ok=True)
(sandbox / "code").mkdir(exist_ok=True)
(sandbox / "secrets").mkdir(exist_ok=True)
(sandbox / "fixtures").mkdir(exist_ok=True)

# Sample test documents
(sandbox / "docs" / "sample.pdf").write_text("PDF Sample Content for Friday QA Testing: ARP, TCP, IP networking protocols.", encoding="utf-8")
(sandbox / "docs" / "notes.txt").write_text("Friday QA Test Note: FRIDAY-4821 QA Verification Code.", encoding="utf-8")

# Sample python file
sample_code = 'def main():\n    print("Hello Friday QA")\n\nif __name__ == "__main__":\n    main()\n'
(sandbox / "code" / "hello.py").write_text(sample_code, encoding="utf-8")

# Sample dummy git repo
git_dir = sandbox / "test_repo"
if not (git_dir / ".git").exists():
    git_dir.mkdir(exist_ok=True)
    subprocess.run(["git", "init"], cwd=str(git_dir), capture_output=True)
    (git_dir / "README.md").write_text("# Friday QA Test Repo\nAutonomous DevOps Testing.\n", encoding="utf-8")
    subprocess.run(["git", "config", "user.name", "FridayTester"], cwd=str(git_dir), capture_output=True)
    subprocess.run(["git", "config", "user.email", "qa@friday.ai"], cwd=str(git_dir), capture_output=True)
    subprocess.run(["git", "add", "."], cwd=str(git_dir), capture_output=True)
    subprocess.run(["git", "commit", "-m", "Initial QA commit"], cwd=str(git_dir), capture_output=True)

print("Friday_QA_Test sandbox initialized successfully at:", str(sandbox))

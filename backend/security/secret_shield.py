"""Zero-Trust Git Pre-Commit Secret Shield & Entropy Scanner for FRIDAY.

Detects high-entropy strings, leaked API credentials, and private keys
before allowing commits or deployment, ensuring elite DevSecOps hygiene.
"""
import sys
import os
import math
import re
import subprocess
import logging
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional

log = logging.getLogger("secret-shield")

PROJECT_ROOT = Path(__file__).resolve().parents[2]

# High-confidence credential signatures
SECRET_SIGNATURES = [
    {
        "name": "Google Gemini / Cloud API Key",
        "pattern": re.compile(r"AIzaSy[A-Za-z0-9_-]{35}"),
        "severity": "CRITICAL"
    },
    {
        "name": "AWS Access Key ID",
        "pattern": re.compile(r"(?:A3T[A-Z0-9]|AKIA[0-9A-Z]{16}|AGPA[0-9A-Z]{16}|AIDA[0-9A-Z]{16})"),
        "severity": "CRITICAL"
    },
    {
        "name": "GitHub Personal Access Token",
        "pattern": re.compile(r"(?:ghp_[a-zA-Z0-9]{36}|github_pat_[a-zA-Z0-9_]{82})"),
        "severity": "CRITICAL"
    },
    {
        "name": "OpenSSH / RSA / EC Private Key",
        "pattern": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
        "severity": "CRITICAL"
    },
    {
        "name": "JSON Web Token (JWT)",
        "pattern": re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]+"),
        "severity": "HIGH"
    },
    {
        "name": "Slack Bot / User Token",
        "pattern": re.compile(r"xox[baprs]-[0-9a-zA-Z]{10,48}"),
        "severity": "HIGH"
    },
    {
        "name": "Generic High-Risk Password Assignment",
        "pattern": re.compile(r"(?i)(?:password|passwd|secret_key|api_secret)\s*[:=]\s*['\"][^'\"]{8,}['\"]"),
        "severity": "MEDIUM"
    }
]

IGNORED_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".ico", ".svg", ".mp3", ".wav", ".mp4",
    ".pyc", ".pyd", ".exe", ".dll", ".so", ".dylib", ".bin", ".lock"
}


def shannon_entropy(data: str) -> float:
    """Calculates the Shannon Entropy of a string to identify cryptographic randomness."""
    if not data:
        return 0.0
    entropy = 0.0
    length = len(data)
    char_counts = {}
    for char in data:
        char_counts[char] = char_counts.get(char, 0) + 1
    for count in char_counts.values():
        p = count / length
        entropy -= p * math.log2(p)
    return entropy


class SecretShieldScanner:
    """Enterprise zero-trust secret leak defense scanner."""

    def __init__(self, root_dir: Optional[Path] = None):
        self.root_dir = root_dir or PROJECT_ROOT

    def scan_content(self, content: str, filename: str = "") -> List[Dict[str, Any]]:
        """Scans arbitrary text content for credential signatures and high-entropy leaks."""
        findings = []

        # 1. Regex signature check
        for rule in SECRET_SIGNATURES:
            for match in rule["pattern"].finditer(content):
                matched_val = match.group(0)
                # Obfuscate preview for security
                masked = matched_val[:4] + "*" * (len(matched_val) - 8) + matched_val[-4:] if len(matched_val) > 8 else "***"
                findings.append({
                    "rule": rule["name"],
                    "severity": rule["severity"],
                    "filename": filename,
                    "masked_preview": masked,
                    "line_estimate": content[:match.start()].count("\n") + 1,
                    "type": "SIGNATURE"
                })

        # 2. Shannon entropy check for continuous long tokens (e.g. 32+ char hex/b64)
        words = re.findall(r"[A-Za-z0-9+/=_-]{32,}", content)
        for word in words:
            # Skip common false positives
            if any(term in word.lower() for term in ["sha256", "checksum", "commit", "content-security"]):
                continue
            ent = shannon_entropy(word)
            if ent > 4.75:
                masked = word[:4] + "*" * (len(word) - 8) + word[-4:]
                findings.append({
                    "rule": f"High Shannon Entropy Token (Score: {ent:.2f})",
                    "severity": "MEDIUM",
                    "filename": filename,
                    "masked_preview": masked,
                    "type": "ENTROPY"
                })

        return findings

    def scan_git_staged_files(self) -> Tuple[bool, List[Dict[str, Any]]]:
        """Scans all Git staged files before commit. Returns (is_clean, findings)."""
        try:
            res = subprocess.run(
                ["git", "diff", "--cached", "--name-only"],
                cwd=str(self.root_dir),
                capture_output=True,
                text=True,
                check=True
            )
            files = [f.strip() for f in res.stdout.splitlines() if f.strip()]
        except Exception as e:
            log.warning("Git command execution failed: %s", e)
            return True, []

        all_findings = []
        for f in files:
            p = self.root_dir / f
            if p.suffix.lower() in IGNORED_EXTENSIONS:
                continue

            try:
                # Fetch staged version directly from git index
                blob_res = subprocess.run(
                    ["git", "show", f":{f}"],
                    cwd=str(self.root_dir),
                    capture_output=True,
                    text=True,
                    errors="ignore"
                )
                if blob_res.returncode == 0:
                    content = blob_res.stdout
                    f_leaks = self.scan_content(content, filename=f)
                    all_findings.extend(f_leaks)
            except Exception:
                pass

        is_clean = len([f for f in all_findings if f["severity"] in ["CRITICAL", "HIGH"]]) == 0
        return is_clean, all_findings

    def install_git_hook(self) -> bool:
        """Installs pre-commit hook into .git/hooks/pre-commit."""
        hooks_dir = self.root_dir / ".git" / "hooks"
        if not hooks_dir.exists():
            return False

        hook_path = hooks_dir / "pre-commit"
        hook_script = (
            "#!/bin/sh\n"
            "# Friday Zero-Trust Secret Shield Hook\n"
            "python -m backend.security.secret_shield --git-check\n"
            "if [ $? -ne 0 ]; then\n"
            "  echo \"[!] Commit rejected: SecretShield detected potential credentials or private keys in staged files.\"\n"
            "  exit 1\n"
            "fi\n"
        )
        try:
            hook_path.write_text(hook_script, encoding="utf-8")
            return True
        except Exception as e:
            log.error("Failed to write pre-commit hook: %s", e)
            return False


# Singleton instance
secret_shield_scanner = SecretShieldScanner()


if __name__ == "__main__":
    scanner = SecretShieldScanner()
    if "--install-hook" in sys.argv:
        installed = scanner.install_git_hook()
        print(f"[SecretShield] Hook installation: {'SUCCESS' if installed else 'FAILED'}")
        sys.exit(0 if installed else 1)

    clean, leaks = scanner.scan_git_staged_files()
    if not clean:
        print(f"\n❌ [SecretShield] BLOCKED: {len(leaks)} sensitive secret signature(s) detected in staged git files:")
        for l in leaks:
            print(f"   - [{l['severity']}] {l['rule']} in {l['filename']}: {l['masked_preview']}")
        sys.exit(1)
    else:
        print("\n✅ [SecretShield] PASSED: No sensitive secrets or private keys detected in staged files.")
        sys.exit(0)

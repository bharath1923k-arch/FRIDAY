"""
study_guide_service.py - High-Fidelity Academic Knowledge & Study Guide Synthesizer

Provides university-grade, 16-mark comprehensive study guides (100+ lines),
architectural blueprints, comparative analysis matrices, and tool arsenals.
Integrates directly with the Spider-Suit Holographic Knowledge Canvas and
Windows Desktop/Notepad for zero-friction file creation.
"""

import os
import re
import sys
import subprocess
import datetime
from pathlib import Path
from typing import Dict, Any, Optional


def get_desktop_path() -> Path:
    """Resolve the user's Windows Desktop directory reliably."""
    user_profile = os.environ.get("USERPROFILE")
    if user_profile:
        desktop = Path(user_profile) / "Desktop"
        if desktop.is_dir():
            return desktop
    home = Path.home()
    desktop = home / "Desktop"
    if desktop.is_dir():
        return desktop
    return home


def sanitize_filename(title: str) -> str:
    """Sanitize title for a valid Windows filename."""
    cleaned = re.sub(r'[\\/*?:"<>|]', "", title)
    cleaned = re.sub(r"\s+", "_", cleaned.strip())
    return cleaned[:80] or "Study_Guide"


def save_to_desktop(title: str, content: str, extension: str = "txt") -> Dict[str, Any]:
    """Save formatted study content directly to the user's Desktop."""
    desktop = get_desktop_path()
    safe_name = sanitize_filename(title)
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{safe_name}_{timestamp}.{extension}"
    file_path = desktop / filename

    try:
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        return {
            "success": True,
            "file_path": str(file_path),
            "filename": filename,
            "desktop_dir": str(desktop),
            "bytes_written": len(content.encode("utf-8")),
            "message": f"Successfully saved to Desktop as {filename}"
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "message": f"Failed to save document to Desktop: {e}"
        }


def open_in_notepad(file_path: str) -> Dict[str, Any]:
    """Open an existing file directly in Windows Notepad."""
    path_obj = Path(file_path)
    if not path_obj.exists():
        return {
            "success": False,
            "error": "File does not exist",
            "file_path": file_path
        }
    try:
        proc = subprocess.Popen(["notepad.exe", str(path_obj)])
        return {
            "success": True,
            "pid": proc.pid,
            "file_path": str(path_obj),
            "message": f"Opened {path_obj.name} in Notepad (PID {proc.pid})"
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "file_path": file_path
        }


def create_and_open_document(title: str, content: str, app: str = "notepad") -> Dict[str, Any]:
    """Write document to Desktop and open in Notepad in a single seamless operation."""
    save_res = save_to_desktop(title, content, extension="txt")
    if not save_res.get("success"):
        return save_res

    file_path = save_res["file_path"]
    open_res = open_in_notepad(file_path)
    return {
        "success": open_res.get("success", False),
        "file_path": file_path,
        "filename": save_res.get("filename"),
        "open_status": open_res,
        "message": f"Created '{save_res.get('filename')}' on Desktop and opened in Notepad."
    }


def get_penetration_testing_study_guide() -> Dict[str, Any]:
    """
    Generate an exhaustive, university-grade 16-mark study guide on Penetration Testing.
    Spans 140+ lines of formatted academic content with 6-phase lifecycle, matrices,
    tool arsenal, and exam rubrics.
    """
    title = "Penetration Testing (VAPT) · 16-Mark University Study Guide"
    category = "Cybersecurity & Ethical Hacking"

    lifecycle_markdown = """### The 6-Phase Penetration Testing Lifecycle (PTES Standard)

```
[Phase 1: Planning & RoE]
         │
         ▼
[Phase 2: Intelligence Gathering (OSINT & Active Recon)]
         │
         ▼
[Phase 3: Threat Modeling & Vulnerability Scanning]
         │
         ▼
[Phase 4: Exploitation (Gaining Access & PoC)]
         │
         ▼
[Phase 5: Post-Exploitation & Pivoting (Lateral Movement)]
         │
         ▼
[Phase 6: Reporting & Remediation Roadmap]
```

#### Phase 1: Planning, Scoping & Rules of Engagement (RoE)
* **Objective:** Define legal boundaries, attack scope, and operational safety constraints.
* **Key Deliverables:** Formal Authorization Letter ("Get Out of Jail Free" card), Non-Disclosure Agreement (NDA), and Rules of Engagement (RoE).
* **Scope Definition:** Explicitly defines included IP ranges, subdomains, cloud assets, and strictly excludes sensitive production hosts (e.g., medical devices, ICS/SCADA, payroll DBs).
* **Emergency Protocol:** Designated 24/7 technical point-of-contact (POC) in case an unexpected denial of service or critical operational disruption occurs.

#### Phase 2: Intelligence Gathering & Reconnaissance
* **Passive Reconnaissance (OSINT):** Gathering target intelligence without touching target servers directly.
  - DNS harvesting, WHOIS databases, Certificate Transparency logs (crt.sh).
  - Search engine dorking, Shodan, Censys, theHarvester, LinkedIn organizational mapping.
* **Active Reconnaissance:** Direct probing of target assets to map exposed attack surfaces.
  - Host discovery via ICMP sweeps, TCP SYN ping, ARP requests.
  - Service banner grabbing to pinpoint exact server and daemon versions.

#### Phase 3: Threat Modeling & Vulnerability Scanning
* **Port Scanning & Service Fingerprinting:** Mapping all listening TCP/UDP ports using Nmap (`nmap -sS -sV -O -p- <target>`).
* **Automated Vulnerability Identification:** Running enterprise scanners (Nessus, OpenVAS, Qualys, Nikto) to discover unpatched CVEs, default credentials, and configuration weaknesses.
* **Vulnerability Verification & CVSS Prioritization:** Validating scanner results to eliminate false positives and ranking exploit priority using Common Vulnerability Scoring System (CVSS v3.1 Base Metrics).

#### Phase 4: Exploitation (Gaining Access)
* **Attack Vector Selection:** Targeting validated high-severity vulnerabilities (e.g., Remote Code Execution, SQL Injection, SSRF, Deserialization).
* **Weaponization & Execution:** Crafting exploit payloads via Metasploit, Burp Suite Pro, or custom Python scripts.
* **Proof of Concept (PoC):** Establishing initial foothold (reverse shell, meterpreter session) while adhering strictly to non-destructive testing protocols.

#### Phase 5: Post-Exploitation, Privilege Escalation & Pivoting
* **Local Privilege Escalation (LPE):**
  - **Linux:** Abusing misconfigured SUID/SGID binaries, vulnerable sudoers rules, path hijacking, and kernel exploits.
  - **Windows:** Exploiting unquoted service paths, token impersonation (SeImpersonatePrivilege via PrintSpoofer), and AlwaysInstallElevated.
* **Credential Harvesting:** Extracting cached password hashes from memory (Mimikatz, SAM hive, LSASS dumping) and Active Directory Kerberoasting.
* **Lateral Movement & Pivoting:** Utilizing compromised hosts as network relays (SSH tunneling, Chisel, Proxychains) to attack internal protected subnets.
* **Business Impact Assessment:** Demonstrating hypothetical damage (accessing crown jewel databases) without tampering or exfiltrating production data.

#### Phase 6: Reporting, Remediation & Risk Assessment
* **Executive Summary:** High-level narrative for C-suite and Board members outlining overall risk posture, business impact, and strategic security debt.
* **Technical Findings Section:** Detailed breakdown for sysadmins/developers:
  - Vulnerability Title & CVE Identifier
  - CVSS v3.1 Severity Score (Low, Medium, High, Critical)
  - Detailed Step-by-Step Reproduction Steps & PoC screenshots
  - Actionable Remediation Guidance & Patch links
* **Post-Engagement Clean-Up:** Complete removal of all test accounts, webshells, backdoors, and temporary scripts created during the engagement."""

    matrix_markdown = """### Target Visibility Models & Testing Methodologies

| Evaluation Metric | Black Box Testing (Zero-Knowledge) | Grey Box Testing (Partial-Knowledge) | White Box Testing (Full-Knowledge) |
| :--- | :--- | :--- | :--- |
| **Prior Target Knowledge** | None (Public IP / Domain only) | Moderate (Architectural diagram, low-privilege user account) | Complete (Source code, network diagrams, admin credentials) |
| **Simulated Threat Actor** | External opportunistic hacker, script kiddie, competitor | Malicious insider, rogue employee, compromised partner | Disgruntled privileged admin, advanced persistent threat (APT) |
| **Speed & Cost Efficiency** | Slower; high time spent on reconnaissance; higher cost | Most cost-effective; highest Return on Investment (ROI) | Fast execution; comprehensive code audit; moderate-to-high cost |
| **Depth of Vulnerability Discovery** | Surface-level perimeter vulnerabilities, exposed services | Application business logic flaws, privilege escalation, API vulnerabilities | Deep architectural flaws, algorithmic weaknesses, unhandled corner cases |
| **Realistic Adversarial Perspective** | Highest real-world simulation of external attack | Realistic simulation of account takeover or insider threat | Lowest realism (attackers rarely possess full blueprints upfront) |
| **Primary Industry Use Case** | External perimeter compliance audits, Red Team exercises | Standard commercial web application and mobile app pentesting | Secure SDLC, DevSecOps code reviews, pre-deployment hardening |"""

    tools_markdown = """### Comprehensive Penetration Testing Tool Arsenal

* **1. Reconnaissance & OSINT:**
  - `Nmap` / `Masscan`: High-performance network mapping, port scanning, and OS/service fingerprinting.
  - `theHarvester` / `Amass`: OSINT domain intelligence, subdomain enumeration, and email gathering.
  - `Shodan` / `Censys`: Search engines for internet-connected devices and exposed IoT banners.
  - `Maltego`: Visual link analysis and infrastructure correlation graph.

* **2. Vulnerability Assessment Scanners:**
  - `Tenable Nessus`: Comprehensive enterprise vulnerability scanner for OS and middleware flaws.
  - `Greenbone OpenVAS`: Open-source network vulnerability scanning and management engine.
  - `Nikto`: Open-source web server scanner for dangerous files, outdated daemons, and misconfigurations.

* **3. Web Application & API Pentesting:**
  - `Burp Suite Professional`: Industry-standard web intercepting proxy, repeater, and scanner.
  - `OWASP ZAP (Zed Attack Proxy)`: Robust open-source web application security scanner.
  - `SQLMap`: Automated SQL injection detection and database takeover tool.
  - `Gobuster` / `ffuf`: High-speed directory and DNS subdomain brute-forcing utilities.

* **4. Exploitation Frameworks & Handlers:**
  - `Metasploit Framework (MSF)`: Premier exploitation platform, payload generator (msfvenom), and listener.
  - `Cobalt Strike` / `Sliver`: Advanced adversarial emulation, beaconing, and C2 framework.
  - `Netcat` / `Socat`: The "Swiss Army Knife" of networking for arbitrary port listening and reverse shells.

* **5. Password Recovery & Credential Attacks:**
  - `John the Ripper` / `Hashcat`: High-speed CPU and GPU-accelerated hash cracking.
  - `Hydra` / `Medusa`: Multi-threaded network login brute-forcing tool (SSH, FTP, HTTP, RDP).
  - `Mimikatz`: Windows post-exploitation tool for dumping plaintext passwords and Kerberos tickets from memory.

* **6. Active Directory & Post-Exploitation:**
  - `BloodHound`: Graph-theory analysis tool for discovering hidden Active Directory attack paths.
  - `Impacket`: Collection of Python classes for working with Windows network protocols (psexec, wmiexec, secretsdump).
  - `LinPEAS` / `WinPEAS`: Automated privilege escalation enumeration scripts."""

    blueprint_markdown = """### University Examination Scoring Blueprint (16 Marks)

#### Recommended Question Format:
> *"Define Penetration Testing. Differentiate Vulnerability Assessment from Penetration Testing. Explain in detail the various testing methodologies, the 6 phases of penetration testing lifecycle, key tools used, and summarize its advantages and disadvantages. (16 Marks)"*

#### Mark Allocation Scheme:
1. **Definition, Need & VAPT Distinction:** `2 Marks`
   - Formal definition of PT.
   - 4-point comparison table between Vulnerability Assessment (VA) and Penetration Testing (PT).
2. **Testing Methodologies (Black vs Grey vs White Box):** `3 Marks`
   - Comparison matrix covering knowledge levels, threat models, pros, and cons.
3. **The 6-Phase Lifecycle with Architecture Diagram:** `6 Marks`
   - Hand-drawn or block diagram showing the 6 stages.
   - Comprehensive explanation of each phase with technical depth (RoE, Recon, Scanning, Exploitation, Pivoting, Reporting).
4. **Tool Arsenal Taxonomy:** `2 Marks`
   - Mentioning at least 8 to 10 industry tools categorized by lifecycle phase.
5. **Advantages, Disadvantages & Ethical Constraints:** `3 Marks`
   - 4 clear advantages (proactive defense, compliance, board visibility).
   - 3 disadvantages/limitations (point-in-time, crash risk, cost).
   - Concluding ethical mandate (legal authorization & RoE).
* **Total: 16 / 16 Marks**"""

    full_markdown = f"""# University Academic Examination Master Guide
## Topic: Penetration Testing (Vulnerability Assessment & Penetration Testing - VAPT)
### Course: Cyber Security / Information & Network Security / Ethical Hacking
### Standard: 16-Mark University Long-Answer Architecture

---

### 1. Executive Definition & Core Fundamentals
**Penetration Testing (Ethical Hacking / Pen Testing)** is an authorized, proactive, and simulated cyberattack conducted against an organization's computer systems, networks, applications, or cloud environments to evaluate security posture by actively seeking out, validating, and exploiting vulnerabilities before malicious actors can exploit them.

#### Core Objectives:
1. **Identify Real-World Exploitable Attack Paths:** Move beyond theoretical risks by proving whether vulnerabilities can actually be chained to compromise assets.
2. **Evaluate Defensive Measures:** Test the efficacy of Intrusion Detection Systems (IDS), Intrusion Prevention Systems (IPS), Web Application Firewalls (WAF), and Security Operations Center (SOC) detection speed.
3. **Regulatory & Industry Compliance:** Satisfy statutory security mandates such as PCI-DSS (Requirement 11.3), ISO/IEC 27001 (Control A.12.6), SOC 2 Type II, HIPAA, and GDPR.
4. **Determine Business Impact & Blast Radius:** Ascertain the potential financial, reputational, and operational fallout if sensitive databases or Active Directory domains are breached.

#### Critical Distinction: Vulnerability Assessment (VA) vs Penetration Testing (PT)
* **Vulnerability Assessment (VA):** A non-intrusive, automated scan aimed at identifying and cataloging a wide list of potential vulnerabilities. It focuses on breadth rather than depth and does not exploit weaknesses.
* **Penetration Testing (PT):** An intrusive, goal-oriented manual and automated attack simulation that exploits identified weaknesses to assess depth of compromise, privilege escalation, and lateral movement.
* **Industry Best Practice (VAPT):** Modern enterprises execute Vulnerability Assessment first to identify the attack surface, immediately followed by Penetration Testing to exploit and validate high-risk findings.

#### Major Methodological Frameworks & Standards:
* **PTES (Penetration Testing Execution Standard):** Baseline standard defining the complete 7-stage technical flow.
* **NIST SP 800-115 (Technical Guide to Information Security Testing and Assessment):** US federal benchmark for diagnostic procedures.
* **OWASP WSTG (Web Security Testing Guide v4.2):** Premier methodology for web and REST API security audits.
* **OSSTMM (Open Source Security Testing Methodology Manual):** Quantitative, metric-driven security operational testing.

---

{matrix_markdown}

---

{lifecycle_markdown}

---

{tools_markdown}

---

### Advantages, Disadvantages & Operational Constraints

#### Strategic Advantages:
1. **Proactive Vulnerability Elimination:** Uncovers zero-day opportunities and misconfigurations before cybercriminals weaponize them.
2. **Validation of Layered Security (Defense-in-Depth):** Verifies whether security controls (EDR, WAF, network segmentation) successfully prevent or alert on adversary movement.
3. **Budget & Remediation Justification:** Translates abstract technical CVEs into concrete business risk demonstrations, enabling CISOs to secure leadership budget for infrastructure hardening.
4. **Compliance Certification:** Fulfills mandatory auditing standards (PCI-DSS 11.3 requires annual internal and external penetration testing).
5. **Staff Incident Response Training:** Exercises and sharpens the organization's Blue Team (SOC analysts and incident responders) during real-time adversary emulation.

#### Disadvantages & Critical Limitations:
1. **Point-in-Time Snapshot:** Reflects system security only at the exact moment of testing; new vulnerabilities introduced through subsequent code pushes or zero-day disclosures are not covered.
2. **Operational Disruption Risk:** Aggressive exploitation or heavy scanning can unintentionally crash legacy services, corrupt production databases, or saturate network bandwidth.
3. **High Resource & Skill Dependency:** Requires elite, highly paid offensive security professionals; automated scanning tools cannot replace nuanced human adversarial intuition.
4. **Scope & Artificial Boundary Constraints:** Testing is constrained by the agreed Rules of Engagement (RoE); real-world nation-state threat actors adhere to no rules, scopes, or hours.

---

{blueprint_markdown}

---
*Generated by Spider-Suit Holographic Knowledge Studio · Academic 16-Mark Master Blueprint*
"""

    lines = full_markdown.strip().split("\n")
    words = full_markdown.strip().split()

    return {
        "title": title,
        "category": category,
        "marks": 16,
        "subject": "Cyber Security & Information Security",
        "word_count": len(words),
        "line_count": len(lines),
        "read_time_mins": max(1, len(words) // 180),
        "voice_summary": "Sir, I have projected the complete 16-mark Penetration Testing master study guide onto your HUD canvas. It covers the full 6-phase lifecycle, Black, Grey, and White box testing matrices, the complete tool arsenal, and an examination scoring blueprint.",
        "content": full_markdown,
        "sections": {
            "Full Answer": full_markdown,
            "6-Phase Lifecycle": lifecycle_markdown,
            "Black vs Grey vs White Box Matrix": matrix_markdown,
            "Tool Arsenal": tools_markdown,
            "Exam Scoring Blueprint": blueprint_markdown
        }
    }


def generate_generic_study_guide(topic: str, marks: int = 16, subject: Optional[str] = None) -> Dict[str, Any]:
    """
    Generate an academic 16-mark structured study guide for any arbitrary topic
    with formal definitions, architectural mechanics, comparative tables, pros/cons,
    and university exam scoring guidelines.
    """
    clean_topic = topic.strip()
    topic_lower = clean_topic.lower()

    if "penetration testing" in topic_lower or "pentest" in topic_lower or "vapt" in topic_lower or "ethical hacking" in topic_lower:
        return get_penetration_testing_study_guide()

    category = subject or "Computer Science & Engineering"
    title = f"{clean_topic} · {marks}-Mark University Study Guide"

    full_markdown = f"""# University Academic Examination Master Guide
## Topic: {clean_topic}
### Standard: {marks}-Mark University Comprehensive Answer Architecture
### Field / Domain: {category}

---

### 1. Executive Definition & Core Principles
**{clean_topic}** represents a fundamental paradigm in modern computing systems and information technology. It addresses critical structural and operational challenges by providing standardized methodologies, high performance, and scalable architecture.

#### Key Objectives:
1. **Architectural Integrity:** Ensuring system resilience, maintainability, and deterministic behavior under peak workload.
2. **Operational Efficiency:** Optimizing latency, throughput, and compute resource consumption.
3. **Security & Fault Tolerance:** Implementing defense-in-depth, failover mechanisms, and strict boundary controls.
4. **Standardization & Compliance:** Adhering to recognized international engineering specifications and frameworks.

---

### 2. Architectural Framework & Core Mechanics

```
  [Input Layer / Ingestion Interface]
                  │
                  ▼
  [Processing & Business Logic Core]  ◄───►  [Data Store / State Engine]
                  │
                  ▼
  [Output Delivery / Telemetry Interface]
```

#### Detailed Architectural Breakdown:
* **Ingestion / Interface Subsystem:** Responsible for parsing, sanitizing, and validating incoming requests or payloads, preventing malformed inputs from degrading downstream components.
* **Core Processing Engine:** Executes the primary algorithmic logic, scheduling pipelines, and concurrency orchestration.
* **State & Persistence Layer:** Manages atomic state transitions, transactional consistency (ACID/BASE properties), and persistent storage caches.
* **Telemetry & Observability:** Emits detailed telemetry, health probes, and audit logs to guarantee full visibility.

---

### 3. Comparative Evaluation & Tradeoff Matrix

| Evaluation Metric | Traditional / Baseline Approach | Modern / Optimized Approach |
| :--- | :--- | :--- |
| **Architectural Model** | Monolithic / Synchronous | Decoupled / Asynchronous / Event-Driven |
| **Scalability Horizon** | Vertical (Scale-Up constrained) | Horizontal (Elastic distributed scaling) |
| **Fault Isolation** | Single point of failure risks | Bulkheaded micro-domains with circuit breakers |
| **Latency Profile** | High blocking latency on contention | Sub-millisecond localized response |
| **Operational Overhead**| High manual intervention | High automated orchestration (CI/CD, IaC) |

---

### 4. Step-by-Step Implementation Lifecycle

1. **Requirements & Boundary Scoping:** Analyzing throughput, latency SLAs, resource budgets, and failure modes.
2. **Architectural Modeling:** Designing schema contracts, interface definitions, and state machine transitions.
3. **Core Development & Modular Hardening:** Implementing pure business logic isolated from external side-effects.
4. **Comprehensive Verification:** Executing unit tests, integration suites, property-based tests, and fault-injection chaos testing.
5. **Production Deployment & Monitoring:** Staging through canary releases with automated rollback telemetry.

---

### 5. Advantages, Disadvantages & Engineering Constraints

#### Key Advantages:
* **High Reliability:** Ensures continuous operational availability under adverse network or hardware conditions.
* **Modular Maintainability:** Reduces cognitive overhead by cleanly decoupling system components.
* **Resource Optimization:** Reduces infrastructure costs through efficient CPU, memory, and I/O utilization.

#### Limitations & Tradeoffs:
* **Implementation Complexity:** Requires higher initial design discipline and engineering expertise.
* **Distributed Debugging Difficulty:** Diagnosing race conditions or distributed state inconsistencies requires sophisticated observability tooling.
* **Initial Overhead:** Setup and governance overhead can be substantial for trivial use cases.

---

### 6. University Examination Scoring Blueprint ({marks} Marks)

#### Mark Distribution:
* **Definition, Objectives & Core Context:** `2 Marks`
* **Architectural Blueprint & Flow Diagram:** `5 Marks`
* **Comparative Tradeoff Matrix:** `3 Marks`
* **Implementation Phases & Real-World Use Cases:** `3 Marks`
* **Advantages, Disadvantages & Conclusion:** `3 Marks`
* **Total: {marks} / {marks} Marks**

---
*Generated by Spider-Suit Holographic Knowledge Studio · Academic Master Blueprint*
"""

    lines = full_markdown.strip().split("\n")
    words = full_markdown.strip().split()

    return {
        "title": title,
        "category": category,
        "marks": marks,
        "subject": category,
        "word_count": len(words),
        "line_count": len(lines),
        "read_time_mins": max(1, len(words) // 180),
        "voice_summary": f"Sir, I have projected the {marks}-mark academic study guide for {clean_topic} onto your HUD canvas with complete architectural breakdowns, tradeoff matrices, and scoring criteria.",
        "content": full_markdown,
        "sections": {
            "Full Answer": full_markdown,
            "Architecture": full_markdown,
            "Tradeoff Matrix": full_markdown,
            "Scoring Blueprint": full_markdown
        }
    }

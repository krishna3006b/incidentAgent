# Security Policy & Threat Model

IncidentPilot takes security seriously. As an autonomous production investigation and remediation agent, maintaining strict isolation, deterministic verification, and human oversight is fundamental to its design.

---

## 🛡️ Supported Versions

| Version | Supported          | Security Maintenance Status |
| ------- | ------------------ | --------------------------- |
| 1.0.x   | :white_check_mark: | Active                      |
| < 1.0.0 | :x:                | Deprecated                  |

---

## 🚨 Reporting a Vulnerability

If you discover a security vulnerability within IncidentPilot, please follow responsible disclosure guidelines:

1. **Do NOT open a public GitHub issue.**
2. Email your findings directly to `security@krishnavarshney.in` or use [GitHub Private Vulnerability Reporting](https://github.com/krishna3006b/incidentAgent/security/advisories/new).
3. Include:
   - Detailed description of the vulnerability.
   - Steps to reproduce or proof-of-concept (PoC).
   - Potential impact.
   - Any suggested mitigations.

### Response & Disclosure Timeline
- **Initial Acknowledgement:** Within **48 hours**.
- **Assessment & Triage:** Within **5 business days**.
- **Fix & Patch Release:** Within **14 to 30 days** depending on severity.
- **Public Disclosure:** Coordinated after patch availability (standard 90-day responsible disclosure window).

---

## 🔐 Threat Modeling & Security Architecture

```mermaid
flowchart TD
    subgraph External["Untrusted External Boundary"]
        A[Slack Alert / Webhook]
        G[GitHub Webhook]
        S[Sandbox Callback]
    end

    subgraph Auth["Authentication & Verification Layer"]
        H1[HMAC-SHA256 & Timestamp Verification]
        H2[Secret Matching]
    end

    subgraph Agent["Bounded Agent Core (FastAPI / LangGraph)"]
        O[Orchestrator]
        P[Prompt Injection Sanitization]
        CB[Circuit Breakers: Token & Budget Caps]
    end

    subgraph Execution["Isolated Execution Boundary"]
        SANDBOX[Ephemeral GitHub Actions Runner / Docker Sandbox]
    end

    subgraph Human["Human Governance Boundary"]
        PR[GitHub Pull Request]
        MERGE[Human Code Review & Merge]
    end

    A -->|X-Slack-Signature| H1
    G -->|X-Hub-Signature-256| H1
    S -->|X-Sandbox-Secret| H2

    H1 --> P
    H2 --> O
    P --> O
    O --> CB
    CB -->|Candidate Patch| SANDBOX
    SANDBOX -->|PASS| PR
    PR --> MERGE
```

---

## 🛡️ Security Guardrails & Principles

### 1. Zero Hardcoded Secrets & Environment Isolation
- All API keys, database connection strings, and webhook secrets are loaded exclusively through environment variables managed by Pydantic V2 `BaseSettings`.
- Development defaults (e.g. `.env.example`) contain explicit placeholders and fail closed in production environments when secrets are absent.

### 2. Strict Webhook Authentication (HMAC-SHA256)
- Every incoming webhook from Slack and GitHub is cryptographically verified against its shared HMAC secret before processing.
- Replay attacks are prevented by validating request timestamps within a 5-minute threshold.

### 3. Ephemeral Sandbox Execution
- Candidate code fixes and patches are **never** executed inside the core backend server process.
- All code compilation and test suite runs execute strictly inside isolated, ephemeral GitHub Actions runners.

### 4. Human-in-the-Loop Governance
- IncidentPilot never merges code or deploys to production autonomously.
- Its final output is strictly a reviewable GitHub Pull Request requiring authorized human approval.

### 5. Circuit Breakers & Financial Safety Caps
- Execution complexity is bounded to prevent infinite LLM loops or runaway costs:
  - `MAX_INCIDENT_BUDGET_USD`: Hard cost limit per investigation ($5.00 default).
  - `MAX_AGENT_STEPS`: Max 15 state transitions per LangGraph cycle.
  - `MAX_FIX_ATTEMPTS`: Max 3 automated repair iterations upon sandbox failure.

### 6. Dependency Auditing & Supply Chain Security
- Automated dependency vulnerability scanning (`pip-audit`) is enforced in CI on every push.
- Weekly automated Dependabot security updates monitor third-party packages.

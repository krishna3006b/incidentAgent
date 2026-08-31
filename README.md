<div align="center">
  <img src="logo.svg" alt="IncidentPilot Logo" width="120" />
  <h1>IncidentPilot 🚨</h1>
  <p><strong>Autonomous AI Production Incident Investigation & Remediation Agent</strong></p>
  <p>
    <a href="#-quickstart"><img src="https://img.shields.io/badge/quickstart-2_min-brightgreen" alt="Quickstart" /></a>
    <a href="#-architecture"><img src="https://img.shields.io/badge/architecture-knowledge_first-blue" alt="Architecture" /></a>
    <a href="#-test-coverage--quality-gates"><img src="https://img.shields.io/badge/coverage-85%25%2B-success" alt="Coverage" /></a>
    <a href="SECURITY.md"><img src="https://img.shields.io/badge/security-hardened-orange" alt="Security" /></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green" alt="License" /></a>
  </p>
  <p><em>Status: End-to-end incident investigation → knowledge retrieval → patch generation → sandbox verification → pull request workflow operational.</em></p>
</div>

---

IncidentPilot turns production alerts into evidence-backed, tested GitHub pull requests. Instead of naively querying an LLM with massive raw repository dumps, IncidentPilot builds repository knowledge beforehand (AST symbols, dependencies, semantic code embeddings, and past resolution memory), constructs a bounded evidence packet for each incident, generates candidate fixes, verifies them through sandboxed execution, and keeps human engineers in the loop.

---

## 🎥 Demo & Live Instances

**Live Deployments:**
- 🕵️‍♂️ **IncidentPilot Dashboard:** [https://incident-pilot.krishnavarshney.in/](https://incident-pilot.krishnavarshney.in/)
- 🛒 **Target App (Simulated Production Environment):** [https://orders-app.krishnavarshney.in/](https://orders-app.krishnavarshney.in/)

https://github.com/user-attachments/assets/a5bab596-6554-41c4-9c07-03ce7c2d2826

---

## 🌟 What Makes IncidentPilot Different?

Most coding agents start with an incident prompt and blindly search the repository on demand. IncidentPilot employs a **Knowledge-First Architecture**:

1. **Pre-Indexed Code Intelligence:** Uses Tree-sitter AST extraction and dense vector embeddings to index repository symbols, call graphs, and runbooks *before* an incident occurs.
2. **Bounded Evidence Packets:** Assembles only the relevant stack traces, git diffs, recent deployment metadata, and related symbols into a compact, evidence-ranked context window.
3. **Deterministic Sandbox Verification:** Candidate patches are asynchronously tested in isolated GitHub Actions runners. Pull requests are opened **only** when tests explicitly pass.
4. **Human-in-the-Loop Governance:** The agent never autonomously merges or deploys to production without human review.

---

## ⚡ Architecture & Pipeline Lifecycle

```mermaid
flowchart TD
    subgraph Ingestion["1. Alert Ingestion & Authentication"]
        A[Production Alert / Slack / Datadog] -->|HMAC Verified| B[FastAPI Webhook Receiver]
    end

    subgraph Knowledge["2. Knowledge-First Retrieval"]
        K1[Tree-sitter AST Symbols] --> EP[Bounded Evidence Packet]
        K2[Semantic Code Embeddings] --> EP
        K3[Git / Deployment History] --> EP
        K4[Historical Resolution Memory] --> EP
        B --> EP
    end

    subgraph Agent["3. LangGraph Orchestrator"]
        EP --> DIAG[Diagnosis Node]
        DIAG --> FIX[Patch Generator Node]
        FIX --> CB{Circuit Breakers: Budget & Step Limits}
    end

    subgraph Sandbox["4. Isolated Sandbox Verification"]
        CB -->|Candidate Patch| SB[GitHub Actions Ephemeral Runner]
        SB --> ST{Sandbox Verdict}
        ST -->|PASS| PR[Create GitHub Pull Request]
        ST -->|FAIL / Retry < 3| FIX
        ST -->|FAIL / Max Retries| FAILED[Fail Closed & Alert On-Call]
    end

    subgraph Review["5. Human Review & Resolution"]
        PR --> HUMAN[Engineer Code Review & Merge]
        HUMAN --> MEM[Persist to Incident Resolution Memory]
    end
```

---

## 🚀 Quickstart (Fresh Clone to Running in 2 Minutes)

### 1. Prerequisites
- Python 3.11 or 3.12
- Git

### 2. Clone and Setup Environment
```bash
git clone https://github.com/krishna3006b/incidentAgent.git
cd incidentAgent

# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install dependencies (including testing & quality tools)
pip install -r requirements.txt
```

### 3. Configure Environment Variables
```bash
cp .env.example .env
```
*(For local testing and offline verification, the test suite executes without requiring live API keys).*

### 4. Run the Full Test Suite (Offline & Account-Free)
```bash
python -m pytest --cov=app --cov-report=term-missing --cov-fail-under=80
```

### 5. Start the API Server
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
API Documentation will be live at:
- **Swagger UI:** [http://localhost:8000/docs](http://localhost:8000/docs)
- **Health Check:** [http://localhost:8000/api/v1/health](http://localhost:8000/api/v1/health)
- **Metrics:** [http://localhost:8000/api/v1/metrics](http://localhost:8000/api/v1/metrics)

---

## ⚙️ Environment Variables Reference

| Variable | Type | Default | Description |
|---|---|---|---|
| `PROJECT_NAME` | `string` | `IncidentPilot API` | Application title |
| `ENVIRONMENT` | `string` | `development` | Deployment tier (`development`, `staging`, `production`) |
| `LOG_LEVEL` | `string` | `INFO` | Logging verbosity (`DEBUG`, `INFO`, `WARNING`, `ERROR`) |
| `LOG_JSON_FORMAT` | `bool` | `false` | Enable structured JSON logging for production |
| `GROQ_API_KEY` | `string` | *None* | Groq API key for Llama 3.3 70B inference |
| `SUPABASE_URL` | `string` | *None* | Supabase project URL for state & vector storage |
| `SUPABASE_KEY` | `string` | *None* | Supabase service role or anon key |
| `REDIS_URL` | `string` | `redis://localhost:6379` | Redis connection URL for caching |
| `GITHUB_TOKEN` | `string` | *None* | GitHub access token for automated PR generation |
| `GITHUB_WEBHOOK_SECRET` | `string` | *None* | HMAC-SHA256 secret for webhook validation |
| `SLACK_SIGNING_SECRET` | `string` | *None* | Slack signing secret for alert verification |
| `ENFORCE_WEBHOOK_SECRETS` | `bool` | `true` | Enforce cryptographic signature verification |
| `MAX_INCIDENT_BUDGET_USD` | `float` | `5.00` | Hard spending cap per incident investigation |
| `MAX_AGENT_STEPS` | `int` | `15` | Maximum LangGraph orchestrator state transitions |
| `MAX_FIX_ATTEMPTS` | `int` | `3` | Maximum automated repair iterations upon test failure |

---

## 🧪 Test Coverage & Quality Gates

IncidentPilot enforces strict code quality, branch coverage, and security auditing in CI:

```bash
# 1. Run all unit and integration tests with coverage enforcement
python -m pytest --cov=app --cov-report=term-missing --cov-fail-under=80

# 2. Run Ruff linter and formatting validation
ruff check app tests
ruff format --check app tests

# 3. Static type analysis
mypy app

# 4. Dependency security vulnerability scan
pip-audit
```

---

## 🔐 Security & Threat Modeling

IncidentPilot is built with security guardrails at every layer:
- **HMAC-SHA256 Webhook Authentication:** All incoming alerts and callbacks from Slack, GitHub, and Sandbox runners are cryptographically verified with timestamp replay protection.
- **Zero Host Code Execution:** Generated code fixes are strictly executed inside ephemeral, isolated GitHub Actions runners.
- **Financial Circuit Breakers:** Dollar caps and execution step limits prevent runaway costs.
- **Human Approval Requirement:** Changes are delivered as GitHub PRs and never merged automatically.

For detailed vulnerability disclosure policies and our threat model, read our [`SECURITY.md`](SECURITY.md).

---

## 🐳 Docker Deployment

Run with Docker Compose:
```bash
docker-compose up -d --build
```

---

## 🤝 Contributing

We welcome community contributions! Please read [`CONTRIBUTING.md`](CONTRIBUTING.md) for development workflows and PR checklists.

---

## 📄 License

Distributed under the MIT License. See [`LICENSE`](LICENSE) for more information.

**Author:** Krishna Varshney • [hi@krishnavarshney.in](mailto:hi@krishnavarshney.in) • [krishnavarshney.in](https://krishnavarshney.in)

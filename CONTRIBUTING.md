# Contributing to IncidentPilot

Thank you for your interest in contributing to IncidentPilot! We welcome pull requests, bug reports, and architectural improvements.

---

## 🛠️ Local Development Setup

### 1. Prerequisites
- Python 3.11+
- Git
- Virtual environment tool (`venv` or `uv`)

### 2. Clone & Install
```bash
git clone https://github.com/krishna3006b/incidentAgent.git
cd incidentAgent

# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies in editable mode with dev tools
pip install -r requirements.txt
```

### 3. Setup Pre-Commit Hooks
```bash
pre-commit install
```

---

## 🧪 Running Tests & Quality Checks

All tests are designed to execute **100% offline and account-free** using mock fixtures.

```bash
# Run test suite
python -m pytest

# Run tests with branch coverage report
python -m pytest --cov=app --cov-report=term-missing --cov-fail-under=80

# Lint and check code formatting
ruff check app tests
ruff format --check app tests

# Run static type checking
mypy app

# Run dependency vulnerability audit
pip-audit
```

---

## 🌿 Branching & Commit Conventions

1. **Branch Names:**
   - `feat/feature-name` for new capabilities.
   - `fix/bug-name` for bug fixes.
   - `docs/documentation-update` for documentation changes.
   - `refactor/cleanup` for code restructuring.

2. **Commit Messages:** Follow [Conventional Commits](https://www.conventionalcommits.org/):
   - `feat(agent): add multi-modal log parsing node`
   - `fix(webhooks): validate timestamp drift on slack payloads`
   - `docs: update quickstart guide with offline test instructions`

---

## 📋 Pull Request Checklist

Before opening a PR, ensure:
- [ ] `pytest` passes with `>= 80%` test coverage.
- [ ] `ruff check .` passes without errors or warnings.
- [ ] `mypy app` passes with no type errors.
- [ ] `pip-audit` shows zero unpatched vulnerabilities.
- [ ] All new functions and API endpoints include descriptive docstrings and type annotations.

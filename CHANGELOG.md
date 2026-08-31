# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [1.0.0] - 2026-08-31

### Added
- **Core Architecture:** LangGraph multi-stage orchestrator (Collector, Knowledge Service, Diagnoser, Patch Generator, Verifier, Reporter).
- **Knowledge-First Retrieval:** Tree-sitter AST symbol extraction and fast semantic code embeddings across Python, JavaScript, TypeScript, and Java.
- **Structured Logging:** JSON and colored terminal log formatters with request correlation IDs and incident tracking metadata.
- **Monitoring Endpoints:** `/health` readiness check and `/metrics` operational metrics endpoint.
- **Security & Threat Model:** Formal `SECURITY.md` detailing HMAC-SHA256 signature verification, replay protection, and sandboxed runner isolation.
- **CI/CD Workflows:** GitHub Actions multi-matrix CI pipeline testing Python 3.11 and 3.12 with automated Ruff linting, Mypy type-checking, Pytest coverage enforcement, and Pip-Audit dependency vulnerability scanning.
- **Automated Dependabot:** Weekly dependency vulnerability and upgrade monitoring.
- **Containerization:** Multi-stage production `Dockerfile` with non-root security context and `docker-compose.yml`.
- **Offline Test Suite:** 100% account-free, isolated pytest test suite covering API routes, webhook security, configuration, and agent nodes.

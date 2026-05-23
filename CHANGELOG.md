# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] — 2026-05-23

### Added
- Initial release.
- `instrument()` API for LangGraph / LangChain Runnables.
- `AgentOpsCallbackHandler` emitting OpenTelemetry spans for LLM, tool, and chain steps.
- Token cost calculator with 15+ models (OpenAI, Anthropic, Google, Meta, Mistral).
- Loop detection heuristic (threshold = 3 identical tool calls).
- Docker Compose stack: OTel Collector + Grafana Tempo + Grafana.
- Example research agent.
- Grafana dashboard JSON model.
- Quickstart docs.

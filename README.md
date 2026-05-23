# AgentOps Cookbook

> **Vendor-neutral, OpenTelemetry-native observability for LLM agents.**
> One decorator, full trace of every step, token cost, and latency. No vendor lock-in.

[![PyPI](https://img.shields.io/badge/pypi-coming--soon-yellow)](https://pypi.org/project/agentops-cookbook/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/)

---

## The Problem

You shipped an LLM agent. In production, it:

- 🐛 Loops on the same tool 50 times and burns $200 in tokens
- 🐛 Spikes to 45-second p95 latency once a day with no clue why
- 🐛 Picks GPT-4 when GPT-4o-mini would work, tripling your bill
- 🐛 Gives wrong answers to 1% of users — you can't tell which 1% or why

Existing tools (LangSmith, Langfuse, Arize) lock you into proprietary backends. Enterprise teams want **OpenTelemetry** so they can ship traces to Datadog, Grafana, Jaeger, or whatever their org already runs.

## The Solution

```python
from agentops_cookbook import instrument

# Your existing LangGraph agent — no rewrites needed
graph = build_my_agent()

# Add observability with one line
instrument(graph, service_name="my-agent")

# Run normally
result = graph.invoke({"input": "Find me a flight to Goa"})
```

You now get OpenTelemetry traces for every:

- Agent step (start, end, status, error)
- LLM call (model, input tokens, output tokens, **cost in $**, latency)
- Tool call (name, args, result, duration)
- Loop detection (same tool + similar args called >3 times → warning span)

Point at any OTel backend (Tempo, Jaeger, Datadog, Honeycomb, New Relic, etc.) and explore.

## Quickstart (5 minutes)

```bash
# Install
pip install agentops-cookbook

# Run the demo stack (OTel Collector + Tempo + Grafana)
docker compose up -d

# Run the example agent
python examples/research_agent.py

# Open Grafana → see your traces
open http://localhost:3000
```

See [docs/quickstart.md](docs/quickstart.md) for the full walkthrough.

## What's Included

| Component | Status |
|-----------|--------|
| LangGraph instrumentation | ✅ Week 1 |
| CrewAI instrumentation | 🚧 Week 2 |
| AutoGen instrumentation | 🚧 Week 2 |
| Token cost calculation (15+ models) | ✅ |
| Loop detection heuristic | ✅ |
| Grafana dashboard (JSON model) | ✅ |
| Docker Compose demo stack | ✅ |
| OpenTelemetry GenAI semconv (draft) | ✅ |

## Why OpenTelemetry?

| Approach | Vendor Lock-in | Self-Hosted | Enterprise Adoption |
|----------|---------------|-------------|---------------------|
| LangSmith | ✗ LangChain only | ✗ SaaS-only | Low |
| Langfuse | ✗ Langfuse backend | ✓ | Medium |
| Arize Phoenix | ✗ Arize backend | ✓ | Medium |
| **AgentOps Cookbook** | **✅ None — OTel standard** | **✅ Any OTel backend** | **High (already deployed)** |

## Recipes

- [Catching infinite agent loops in production](docs/recipes/loop-detection.md) (coming Week 2)
- [Token cost attribution per user](docs/recipes/cost-attribution.md) (coming Week 2)
- [p95 latency across multi-step plans](docs/recipes/latency-analysis.md) (coming Week 2)

## License

MIT — see [LICENSE](LICENSE).

## Author

Built by [Rajkishor Yadav](https://linkedin.com/in/rajkishoryadav) — Principal AI Architect, Hyderabad.

Born out of repeated pain shipping agent systems at production scale.

# Quickstart

Get from zero to a live agent trace in **5 minutes**.

## Prerequisites

- Python 3.10+
- Docker Desktop (for the OTel stack)
- An OpenAI API key (or swap in any LangChain-compatible LLM)

## 1. Install

```bash
git clone https://github.com/rajky1976/agentops-cookbook.git
cd agentops-cookbook

python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate

pip install -e ".[examples]"
```

## 2. Start the observability stack

```bash
docker compose up -d
```

This launches:
- **OTel Collector** on `:4317` (gRPC) and `:4318` (HTTP) — receives your traces
- **Tempo** on `:3200` — stores traces
- **Grafana** on `:3000` — visualizes them (no login needed, anonymous admin)

## 3. Run the demo agent

```bash
export OPENAI_API_KEY=sk-...
python examples/research_agent.py
```

You should see:

```
=== Final answer ===
17 * 23 + 42 = 433. OpenTelemetry GenAI semconv is the draft standard for...

Traces exported to OTLP. Open Grafana at http://localhost:3000
```

## 4. Explore in Grafana

Open <http://localhost:3000> → `Dashboards` → `AgentOps` → `AgentOps Overview`.

You will see:
- **Recent Agent Runs** — every full agent invocation as a trace tree
- **LLM Calls — Cost & Tokens** — per-call model, input/output tokens, $ cost
- **🚨 Detected Agent Loops** — any tool that was called > 3 times with similar args

Click any trace row → see the full step-by-step waterfall.

## 5. Instrument your own agent

```python
from agentops_cookbook import instrument

graph = build_my_langgraph_agent()
graph = instrument(graph, service_name="my-production-agent")

graph.invoke({"messages": [...]})
```

That's it. Point at your existing OTel-compatible backend (Tempo, Jaeger, Datadog, Honeycomb, New Relic) by setting:

```bash
export OTEL_EXPORTER_OTLP_ENDPOINT=https://your-backend.example.com
```

## Next Steps

- [Loop Detection Recipe](recipes/loop-detection.md) — coming Week 2
- [Cost Attribution per User](recipes/cost-attribution.md) — coming Week 2
- [p95 Latency Analysis](recipes/latency-analysis.md) — coming Week 2

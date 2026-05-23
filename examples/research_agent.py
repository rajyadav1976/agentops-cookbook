"""Minimal LangGraph research agent demo with AgentOps instrumentation.

Requirements:
    pip install -e ".[examples]"

Set OPENAI_API_KEY in your env, then:
    docker compose up -d            # start OTel stack
    python examples/research_agent.py
    open http://localhost:3000      # explore traces in Grafana
"""

from __future__ import annotations

import os
from typing import TypedDict

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode

from agentops_cookbook import instrument


class AgentState(TypedDict):
    messages: list


@tool
def web_search(query: str) -> str:
    """Search the web. (Stub for demo — replace with real provider.)"""
    return f"Top result for '{query}': example.com — Lorem ipsum dolor sit amet."


@tool
def calculator(expression: str) -> str:
    """Evaluate a simple math expression."""
    try:
        # Demo only — never eval() user input in production
        return str(eval(expression, {"__builtins__": {}}, {}))  # noqa: S307
    except Exception as e:
        return f"error: {e}"


def build_agent() -> StateGraph:
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    tools = [web_search, calculator]
    llm_with_tools = llm.bind_tools(tools)

    def call_model(state: AgentState) -> dict:
        response = llm_with_tools.invoke(state["messages"])
        return {"messages": state["messages"] + [response]}

    def should_continue(state: AgentState) -> str:
        last = state["messages"][-1]
        if getattr(last, "tool_calls", None):
            return "tools"
        return END

    workflow = StateGraph(AgentState)
    workflow.add_node("agent", call_model)
    workflow.add_node("tools", ToolNode(tools))
    workflow.add_edge(START, "agent")
    workflow.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    workflow.add_edge("tools", "agent")

    return workflow.compile()


def main() -> None:
    if not os.getenv("OPENAI_API_KEY"):
        raise SystemExit("Set OPENAI_API_KEY in your environment.")

    graph = build_agent()
    graph = instrument(graph, service_name="research-agent-demo")

    result = graph.invoke({
        "messages": [
            SystemMessage(content="You are a research assistant. Use tools when helpful."),
            HumanMessage(content="What is 17 * 23 + 42, and search the web for 'OpenTelemetry GenAI'."),
        ]
    })

    print("\n=== Final answer ===")
    print(result["messages"][-1].content)
    print("\nTraces exported to OTLP. Open Grafana at http://localhost:3000")


if __name__ == "__main__":
    main()

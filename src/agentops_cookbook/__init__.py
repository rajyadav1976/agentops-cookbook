"""AgentOps Cookbook — vendor-neutral OTel observability for LLM agents."""

from agentops_cookbook.instrument import instrument
from agentops_cookbook.pricing import calculate_cost

__version__ = "0.1.0"
__all__ = ["instrument", "calculate_cost"]

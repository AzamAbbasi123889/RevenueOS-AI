from __future__ import annotations

from typing import Any, Callable

from .catalog import AGENT_CATALOG


def build_langgraph(handlers: dict[str, Callable[[dict], dict]]):
    """Build a bounded linear agent graph from caller-supplied handlers.

    Provider and graph dependencies are deliberately lazy so the API can run in free
    local mode without installing LangGraph. The graph contains no implicit retry loop.
    """
    try:
        from langgraph.graph import END, START, StateGraph
    except ImportError as exc:
        raise RuntimeError("Install the 'ai' optional dependency to execute LangGraph agents") from exc

    keys = [spec.key for spec in AGENT_CATALOG if spec.key in handlers]
    if not keys or keys[0] != "supervisor":
        raise ValueError("A supervisor handler is required")
    graph = StateGraph(dict)
    for key in keys:
        handler = handlers[key]
        graph.add_node(key, lambda state, fn=handler: fn(state))
    graph.add_edge(START, keys[0])
    for left, right in zip(keys, keys[1:]):
        graph.add_edge(left, right)
    graph.add_edge(keys[-1], END)
    return graph.compile()

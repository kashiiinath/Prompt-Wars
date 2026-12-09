from functools import lru_cache

from app.tools.document_tools import register_document_tools
from app.tools.registry import ToolRegistry, ToolRuntimeContext, ToolExecutionResult
from app.tools.research_tools import register_research_tools
from app.tools.task_tools import register_task_tools
from app.tools.utility_tools import register_utility_tools


@lru_cache(maxsize=1)
def get_tool_registry() -> ToolRegistry:
    registry = ToolRegistry()
    register_research_tools(registry)
    register_task_tools(registry)
    register_document_tools(registry)
    register_utility_tools(registry)
    return registry


__all__ = [
    "ToolExecutionResult",
    "ToolRegistry",
    "ToolRuntimeContext",
    "get_tool_registry",
]


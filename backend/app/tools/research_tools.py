from __future__ import annotations

import asyncio
from typing import Any
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

from app.config import settings
from app.tools.registry import RegisteredTool, ToolRegistry, ToolRuntimeContext


class SearchResearchInput(BaseModel):
    query: str = Field(..., min_length=3, max_length=500)


class CompileResearchSummaryInput(BaseModel):
    topic: str = Field(..., min_length=2, max_length=200)
    findings: str = Field(..., min_length=10)
    sources: list[dict[str, str]] = Field(default_factory=list)


async def _google_search_research(args: dict[str, Any], ctx: ToolRuntimeContext) -> dict[str, Any]:
    if not settings.is_gemini_configured:
        raise RuntimeError("GOOGLE_API_KEY is not configured; cannot run Google Search grounding.")

    client = genai.Client(api_key=settings.google_api_key)
    query = args["query"]

    def _call(with_search: bool = True):
        cfg = types.GenerateContentConfig(
            tools=[types.Tool(google_search=types.GoogleSearch())] if with_search else None,
            temperature=0.2,
        )
        return client.models.generate_content(
            model=settings.gemini_model,
            contents=(
                "Research the following topic thoroughly and provide concrete, actionable facts, "
                "best practices, numbers, and potential pitfalls:\n\n"
                f"{query}"
            ),
            config=cfg,
        )

    grounding_fallback = False
    try:
        response = await asyncio.to_thread(_call, True)
    except Exception as exc:
        if "429" in str(exc) or "RESOURCE_EXHAUSTED" in str(exc):
            grounding_fallback = True
            response = await asyncio.to_thread(_call, False)
        else:
            raise
    sources: list[dict[str, str]] = []
    if response.candidates:
        gm = getattr(response.candidates[0], "grounding_metadata", None)
        if gm and getattr(gm, "grounding_chunks", None):
            for chunk in gm.grounding_chunks:
                web = getattr(chunk, "web", None)
                if web and getattr(web, "uri", None):
                    sources.append(
                        {
                            "title": getattr(web, "title", None) or web.uri,
                            "url": web.uri,
                        }
                    )

    return {
        "query": query,
        "summary": response.text or "",
        "sources": sources,
        "grounding_fallback": grounding_fallback,
    }


async def _compile_research_summary(args: dict[str, Any], ctx: ToolRuntimeContext) -> dict[str, Any]:
    return {
        "topic": args["topic"],
        "findings": args["findings"],
        "sources": args.get("sources", []),
        "source_count": len(args.get("sources", [])),
    }


def register_research_tools(registry: ToolRegistry) -> None:
    registry.register(
        RegisteredTool(
            name="google_search_research",
            description="Run a live Google Search grounded research query via Gemini and extract facts + source URLs.",
            category="research",
            input_schema=SearchResearchInput,
            handler=_google_search_research,
        )
    )
    registry.register(
        RegisteredTool(
            name="compile_research_summary",
            description="Compile structured research findings and verified source links.",
            category="research",
            input_schema=CompileResearchSummaryInput,
            handler=_compile_research_summary,
        )
    )


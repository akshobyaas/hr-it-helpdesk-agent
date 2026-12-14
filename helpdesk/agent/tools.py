"""Agent tools: the RAG search tool (local) and the Postgres tools (loaded from the MCP server)."""
from __future__ import annotations

import asyncio
import logging

from langchain_core.tools import BaseTool, tool
from langchain_mcp_adapters.client import MultiServerMCPClient

from helpdesk.config import settings
from helpdesk.guardrails.injection import detect_injection
from helpdesk.rag.retriever import search

log = logging.getLogger(__name__)


@tool(response_format="content_and_artifact")
async def search_policies(query: str) -> tuple[str, list[str]]:
    """Search Northwind's HR and IT policy documents (leave, WFH/hybrid, expenses,
    passwords/MFA, VPN, laptops/equipment, onboarding/offboarding). Use this for ANY
    policy or how-to question. Returns numbered excerpts with their source document and
    section, which you must cite."""
    hits = await asyncio.to_thread(search, query)
    # Indirect-injection defence: drop any retrieved chunk that contains instructions.
    safe = [h for h in hits if not detect_injection(h.content)]
    if len(safe) < len(hits):
        log.warning("Dropped %d retrieved chunk(s) that looked like prompt injection", len(hits) - len(safe))
    if not safe:
        return "NO_RELEVANT_POLICY_FOUND: the HR/IT policy documents do not cover this.", []
    blocks = [
        f"[{i}] source: {h.citation} (relevance {h.score:.2f})\n{h.content}"
        for i, h in enumerate(safe, 1)
    ]
    return "\n\n".join(blocks), [h.citation for h in safe]


async def load_mcp_tools() -> list[BaseTool]:
    client = MultiServerMCPClient(
        {"hr_it_db": {"url": settings.mcp_url, "transport": "streamable_http"}}
    )
    # Retry briefly: under docker-compose the MCP server may still be starting.
    for attempt in range(10):
        try:
            return await client.get_tools()
        except Exception as exc:
            log.info("MCP server not ready (%s), retrying...", exc)
            await asyncio.sleep(2)
    raise RuntimeError(f"Could not connect to MCP server at {settings.mcp_url}")

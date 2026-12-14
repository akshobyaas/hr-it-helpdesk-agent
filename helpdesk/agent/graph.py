"""The helpdesk agent as an explicit LangGraph state machine.

    START -> input_guard --(blocked)--> END
                 |
                 v
               agent <--> tools        (search_policies + MCP Postgres tools)
                 |
                 v
            output_guard -> END

Guardrails are graph nodes rather than prompt text, so they run on every turn no matter
what the LLM decides, and the voice path goes through exactly the same nodes.
"""
from __future__ import annotations

import secrets
from datetime import date
from typing import Annotated, Any, TypedDict

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from helpdesk.agent.prompts import SYSTEM_PROMPT
from helpdesk.agent.tools import load_mcp_tools, search_policies
from helpdesk.config import settings
from helpdesk.guardrails import check_input, check_output

MAX_HISTORY_TURNS = 6


class HelpdeskState(TypedDict, total=False):
    messages: Annotated[list[AnyMessage], add_messages]
    guard: dict[str, Any]
    final_answer: str
    sources: list[str]


def _trim_history(messages: list[AnyMessage]) -> list[AnyMessage]:
    """Keep the last N user turns; always cut at a HumanMessage so tool calls stay paired."""
    human_idx = [i for i, m in enumerate(messages) if isinstance(m, HumanMessage)]
    if len(human_idx) <= MAX_HISTORY_TURNS:
        return messages
    return messages[human_idx[-MAX_HISTORY_TURNS]:]


def _current_turn(messages: list[AnyMessage]) -> list[AnyMessage]:
    for i in range(len(messages) - 1, -1, -1):
        if isinstance(messages[i], HumanMessage):
            return messages[i:]
    return messages


async def build_graph(llm=None, tools=None, checkpointer=None):
    tools = tools if tools is not None else [search_policies, *await load_mcp_tools()]
    if llm is not None:
        llm_with_tools = llm.bind_tools(tools)
    else:
        # Primary model, then fallbacks if it is overloaded / rate-limited / retired.
        bound = [
            ChatGoogleGenerativeAI(
                model=m, temperature=0, google_api_key=settings.google_api_key,
                max_retries=1, timeout=settings.llm_timeout_s,
            ).bind_tools(tools)
            for m in dict.fromkeys([settings.llm_model, *settings.llm_fallback_models])
        ]
        llm_with_tools = bound[0].with_fallbacks(bound[1:]) if len(bound) > 1 else bound[0]
    canary = f"NW-{secrets.token_hex(6)}"

    async def input_guard(state: HelpdeskState) -> dict:
        human = state["messages"][-1]
        check = await check_input(human.text)
        guard = {
            "blocked": not check.allowed,
            "reason": check.blocked_reason,
            "pii_redacted": check.pii_found,
            "injection_rules": check.injection_rules,
            "classifier": check.verdict.model_dump() if check.verdict else None,
        }
        if check.allowed:
            # Replace the user's message (same id) with the PII-redacted version.
            return {"messages": [HumanMessage(id=human.id, content=check.sanitized)],
                    "guard": guard, "sources": [], "final_answer": ""}
        # Don't keep attack text in the conversation history where it could act later.
        kept = "[message removed by guardrails]" if check.blocked_reason == "prompt_injection" else check.sanitized
        return {
            "messages": [HumanMessage(id=human.id, content=kept), AIMessage(content=check.refusal)],
            "guard": guard, "sources": [], "final_answer": check.refusal,
        }

    async def agent(state: HelpdeskState) -> dict:
        system = SystemMessage(SYSTEM_PROMPT.format(today=date.today().isoformat(), canary=canary))
        response = await llm_with_tools.ainvoke([system, *_trim_history(state["messages"])])
        return {"messages": [response]}

    async def output_guard(state: HelpdeskState) -> dict:
        last = state["messages"][-1]
        result = check_output(last.text, canary)

        sources: list[str] = []
        for m in _current_turn(state["messages"]):
            if isinstance(m, ToolMessage):
                if m.name == "search_policies" and m.artifact:
                    sources.extend(m.artifact)
                elif m.name != "search_policies":
                    sources.append(f"HR database (MCP: {m.name})")
        guard = {**state.get("guard", {}), "output_pii_redacted": result.pii_found,
                 "output_prompt_leak": result.leaked_prompt}
        return {
            "messages": [AIMessage(id=last.id, content=result.text)],
            "final_answer": result.text,
            "sources": list(dict.fromkeys(sources)),  # de-duplicate, keep order
            "guard": guard,
        }

    def after_input(state: HelpdeskState) -> str:
        return END if state["guard"]["blocked"] else "agent"

    def after_agent(state: HelpdeskState) -> str:
        last = state["messages"][-1]
        return "tools" if getattr(last, "tool_calls", None) else "output_guard"

    g = StateGraph(HelpdeskState)
    g.add_node("input_guard", input_guard)
    g.add_node("agent", agent)
    g.add_node("tools", ToolNode(tools, handle_tool_errors=True))
    g.add_node("output_guard", output_guard)
    g.add_edge(START, "input_guard")
    g.add_conditional_edges("input_guard", after_input, ["agent", END])
    g.add_conditional_edges("agent", after_agent, ["tools", "output_guard"])
    g.add_edge("tools", "agent")
    g.add_edge("output_guard", END)
    return g.compile(checkpointer=checkpointer or InMemorySaver())


async def ask(graph, message: str, thread_id: str = "default") -> dict[str, Any]:
    """Run one user turn and return a JSON-friendly result."""
    state = await graph.ainvoke(
        {"messages": [HumanMessage(content=message)]},
        config={"configurable": {"thread_id": thread_id}, "recursion_limit": 16},
    )
    tool_calls = [
        tc["name"]
        for m in _current_turn(state["messages"])
        if isinstance(m, AIMessage)
        for tc in (m.tool_calls or [])
    ]
    return {
        "answer": state.get("final_answer", ""),
        "sources": state.get("sources", []),
        "tool_calls": tool_calls,
        "guard": state.get("guard", {}),
    }

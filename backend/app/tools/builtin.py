"""Built-in tools available to the agents.

`web_search` calls an external search API when configured (SERPER/Tavily etc.).
Because the reference environment is network-restricted, it degrades gracefully
to a clear, non-fabricated message so the agent never invents results.
"""
from __future__ import annotations

import ast
import datetime as dt
import operator as op
import os

import httpx

from app.core.logging import get_logger
from app.tools.registry import tool

logger = get_logger(__name__)

# ---- safe arithmetic evaluator -------------------------------------------------
_OPS = {
    ast.Add: op.add,
    ast.Sub: op.sub,
    ast.Mult: op.mul,
    ast.Div: op.truediv,
    ast.Pow: op.pow,
    ast.Mod: op.mod,
    ast.USub: op.neg,
}


def _safe_eval(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_safe_eval(node.left), _safe_eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_safe_eval(node.operand))
    raise ValueError("Unsupported expression")


@tool(
    name="calculator",
    description="Evaluate a basic arithmetic expression (+ - * / ** %).",
    parameters={
        "type": "object",
        "properties": {"expression": {"type": "string"}},
        "required": ["expression"],
    },
)
async def calculator(expression: str) -> str:
    try:
        return str(_safe_eval(ast.parse(expression, mode="eval").body))
    except Exception as exc:
        return f"[calculator error] {exc}"


@tool(
    name="current_datetime",
    description="Get the current UTC date and time.",
    parameters={"type": "object", "properties": {}},
)
async def current_datetime() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


@tool(
    name="web_search",
    description="Search the public web for up-to-date information on a topic.",
    parameters={
        "type": "object",
        "properties": {
            "query": {"type": "string"},
            "num_results": {"type": "integer", "default": 5},
        },
        "required": ["query"],
    },
)
async def web_search(query: str, num_results: int = 5) -> str:
    api_key = os.getenv("SERPER_API_KEY", "")
    if not api_key:
        return (
            "[web_search unavailable] No search API key configured. "
            "Set SERPER_API_KEY to enable live web search. "
            f"Query was: {query!r}"
        )
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.post(
                "https://google.serper.dev/search",
                headers={"X-API-KEY": api_key, "Content-Type": "application/json"},
                json={"q": query, "num": num_results},
            )
            resp.raise_for_status()
            data = resp.json()
    except httpx.HTTPError as exc:
        return f"[web_search error] {exc}"

    lines: list[str] = []
    for item in data.get("organic", [])[:num_results]:
        lines.append(f"- {item.get('title')}: {item.get('snippet')} ({item.get('link')})")
    return "\n".join(lines) or "[web_search] no results"

"""Unit tests for the Aether backend.

Run from the backend/ directory after installing requirements:
    pytest -q
"""
import asyncio

import pytest


# ---------------------------------------------------------------- tools
def test_tool_registry_dispatch():
    from app.tools.registry import Tool, ToolRegistry

    reg = ToolRegistry()

    async def add(a: int, b: int) -> str:
        return str(a + b)

    reg.register(Tool("add", "adds two numbers", {"type": "object"}, add))
    assert asyncio.run(reg.dispatch("add", {"a": 2, "b": 40})) == "42"
    assert "unknown tool" in asyncio.run(reg.dispatch("missing", {}))
    assert reg.schemas()[0]["function"]["name"] == "add"


def test_builtin_calculator():
    from app.tools.builtin import calculator

    assert asyncio.run(calculator("2 ** 8 + 1")) == "257.0"
    assert "error" in asyncio.run(calculator("__import__('os')"))


# ---------------------------------------------------------------- planner
@pytest.mark.parametrize(
    "raw,expected",
    [
        ('{"steps":[{"executor":"coding","task":"x"}]}', "coding"),
        ("```json\n{\"steps\":[{\"executor\":\"research\",\"task\":\"y\"}]}\n```", "research"),
        ("totally not json", "answer"),
    ],
)
def test_planner_parse(raw, expected):
    from app.agents.planner import PlannerAgent

    assert PlannerAgent._parse(raw)["steps"][0]["executor"] == expected


# ---------------------------------------------------------------- security
def test_jwt_roundtrip():
    from app.core.security import (
        ACCESS,
        create_access_token,
        decode_token,
        hash_password,
        verify_password,
    )

    token = create_access_token("user-123")
    payload = decode_token(token, expected_type=ACCESS)
    assert payload["sub"] == "user-123"

    hashed = hash_password("supersecret")
    assert verify_password("supersecret", hashed)
    assert not verify_password("wrong", hashed)


def test_jwt_rejects_tampered_token():
    from app.core.security import decode_token

    with pytest.raises(ValueError):
        decode_token("not.a.jwt")


# ---------------------------------------------------------------- encryption
def test_encryption_roundtrip():
    from app.core.encryption import decrypt, encrypt

    secret = "sk-test-1234567890"
    token = encrypt(secret)
    assert token != secret
    assert decrypt(token) == secret


# ---------------------------------------------------------------- RAG
def test_chunking_overlap():
    from app.rag.chunking import chunk_text

    text = " ".join(f"w{i}" for i in range(2000))
    chunks = chunk_text(text, chunk_size=800, overlap=120)
    assert len(chunks) >= 2
    assert all(c.strip() for c in chunks)


def test_vector_store_cosine(tmp_path):
    from app.rag.vector_store import NumpyVectorStore

    store = NumpyVectorStore(path=str(tmp_path))
    store.add("ns", [[1.0, 0.0], [0.0, 1.0]], ["x-axis", "y-axis"])
    results = store.search("ns", [0.9, 0.1], top_k=1)
    assert results[0][0].text == "x-axis"
    assert results[0][1] > 0.9


def test_local_embeddings_deterministic():
    from app.llm.embeddings import _local_embed

    a = _local_embed("hello world")
    b = _local_embed("hello world")
    assert a == b
    assert len(a) == 256

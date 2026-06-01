# Architecture

Aether AI is split into a stateless-ish API backend (multi-agent orchestration,
RAG, memory) and a thin Android client that renders chat and streams responses.

```
┌──────────────────────────────────────────────────────────────┐
│                        Android (Compose)                       │
│  AuthScreen ─► ChatScreen ─► ChatViewModel                     │
│        │             │              │                          │
│   AuthRepository   ChatRepository   │                          │
│        │             │   │          │                          │
│   ApiService (Retrofit)  ChatSocket (OkHttp WebSocket)         │
│        │             │                                         │
│   AuthInterceptor + TokenAuthenticator (JWT refresh)           │
│   SecureStorage (EncryptedSharedPreferences / Keystore)        │
└───────────────�────────────────────────────┬───────────────────┘
                │ REST /api/v1                │ WS /ws/chat?token=
                ▼                             ▼
┌──────────────────────────────────────────────────────────────┐
│                       FastAPI backend                          │
│  Routers: auth · chat · documents · keys · ws                  │
│       │            │            │          │                   │
│   JWT auth     chat_service   RAG ingest   per-user keys (enc) │
│                     │                                          │
│                Orchestrator                                    │
│        ┌────────────┼─────────────┬──────────────┐            │
│     Planner      Research       Coding        Memory          │
│        │            │ (tools)       │             │           │
│        │       ToolRegistry         │        MemoryManager     │
│        │      (web_search, calc)    │      short/long/prefs    │
│        └──────────► Synthesis ◄──────┘                         │
│                       │                                        │
│      LLM factory ─► OpenAI / Anthropic / Gemini / Ollama       │
│      RAG: embeddings ─► VectorStore (cosine, swappable)        │
│      DB: SQLAlchemy (SQLite dev / Postgres prod)               │
└──────────────────────────────────────────────────────────────┘
```

## Request lifecycle (one chat turn)

1. Client sends a message (REST `POST /api/v1/chat` or WS `/ws/chat`).
2. `chat_service.build_orchestrator` resolves the provider + (decrypted) key.
3. `Orchestrator.handle`:
   - **recall** long-term memories + preferences for the user
   - **retrieve** relevant document chunks (RAG) for grounding
   - **plan** the task into steps (Planner agent → JSON)
   - **route** each step to Research / Coding / Memory / direct answer
   - **synthesize** one coherent Markdown reply
   - **persist** any durable facts (Memory agent)
4. The reply + a reasoning trace are stored and returned. Over WS the reasoning
   steps and answer tokens are streamed for a live "thinking" effect.

## Key design choices

- **Provider abstraction** isolates each LLM SDK behind `LLMProvider`; SDKs are
  imported lazily so a missing optional dependency never breaks startup.
- **Swappable vector store**: the bundled `NumpyVectorStore` (JSON + cosine) keeps
  the project dependency-light and offline-capable. Replace with Chroma/Qdrant/
  pgvector by implementing the same `add`/`search` interface.
- **Secrets**: provider API keys are encrypted with Fernet before they touch the
  database; on Android, tokens live only in `EncryptedSharedPreferences`.
- **Manual DI on Android** (`ServiceLocator`) avoids annotation-processor overhead
  for the foundation; migrate to Hilt as the surface grows.

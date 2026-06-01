# Roadmap & Status

This repo is a **production-grade foundation**, not a finished commercial product.
Below is an honest map of what is implemented vs. what remains.

## Implemented (runnable)

- ✅ FastAPI backend: REST + WebSocket, JWT auth (access/refresh), rate limiting, CORS
- ✅ Multi-agent orchestration: Planner → Research / Coding / Memory → Synthesis
- ✅ Tool-calling registry (calculator, datetime, web_search)
- ✅ Multi-provider LLM layer: OpenAI, Anthropic, Gemini, Ollama (+ streaming)
- ✅ RAG: PDF/DOCX/TXT ingestion, chunking, embeddings, cosine retrieval
- ✅ Memory: short-term window, long-term vector memory, user preferences
- ✅ Encryption of provider keys (Fernet); encrypted token storage on Android
- ✅ SQLAlchemy schema + portable SQL DDL
- ✅ Android app: Compose Material 3, dark/light, Claude-style chat, Markdown +
     code highlighting, file upload, voice input (STT) + TTS, WS streaming UI

## Partial / simplified (clear upgrade paths)

- ⚠️ **Token streaming**: the WebSocket streams the *final* answer word-by-word
  after agents finish. For true per-token streaming from the model, stream the
  synthesis step directly via `provider.stream(...)`.
- ⚠️ **Vector store**: bundled brute-force JSON store. Swap for Chroma/Qdrant/
  pgvector at scale (same `add`/`search` interface).
- ⚠️ **Tool calling**: implemented for OpenAI-compatible providers; Anthropic/
  Gemini native tool schemas can be added in their providers.
- ⚠️ **Agent loop**: single plan→execute→synthesize pass. Add iterative
  re-planning / reflection for harder tasks.

## Not yet built (next steps)

- ⬜ Push notifications (FCM) + background task automation/scheduling
- ⬜ Chat export to PDF (server-side render) and share sheet on device
- ⬜ Conversation list / history drawer UI on Android (API already exists)
- ⬜ Offline cache layer (Room) for messages
- ⬜ Hilt migration, full test suite + CI, Dockerfile/compose for deploy
- ⬜ Per-provider model pickers and streaming token relay end-to-end

## Suggested next milestone

1. End-to-end true token streaming (backend `provider.stream` → WS → UI).
2. Room-backed offline cache + history drawer.
3. Dockerfile + docker-compose (api + postgres + qdrant) for one-command deploy.

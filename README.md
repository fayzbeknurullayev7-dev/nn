# Aether AI — Claude-style Android AI Agent

Production-grade, multi-agent AI assistant for Android, backed by a FastAPI
multi-agent orchestration server with RAG, long/short-term memory, tool calling,
and multi-provider LLM support (OpenAI, Anthropic Claude, Google Gemini, Ollama).

## Monorepo layout

```
aether-ai/
├── backend/                # FastAPI multi-agent server (Python 3.11+)
│   ├── app/
│   │   ├── agents/         # Orchestrator, Planner, Research, Coding, Memory agents
│   │   ├── api/            # REST + WebSocket routers
│   │   ├── core/           # config, security, encryption, logging
│   │   ├── db/             # SQLAlchemy models, session, schema DDL
│   │   ├── llm/            # provider abstraction (OpenAI/Claude/Gemini/Ollama)
│   │   ├── memory/         # short-term, long-term, preferences
│   │   ├── rag/            # embeddings, vector store, ingestion, retrieval
│   │   ├── schemas/        # Pydantic request/response models
│   │   ├── services/       # chat orchestration service
│   │   └── tools/          # tool-calling registry (web search, code, files...)
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
├── android/                # Android Studio project (Kotlin + Jetpack Compose)
│   ├── app/src/main/java/com/aether/ai/
│   │   ├── data/           # network (Retrofit/OkHttp WS), secure storage, repo
│   │   ├── domain/         # models
│   │   └── ui/             # Compose screens, theme (Material3), components
│   ├── build.gradle.kts
│   └── settings.gradle.kts
└── docs/                   # API docs, DB schema, build & deploy guides
```

## Capabilities

| Area | What it does |
|------|--------------|
| Chat | Streaming chat over REST + WebSocket |
| Memory | Short-term (window), long-term (vector), conversation history, user prefs |
| Files | Ingest PDF / DOCX / TXT into RAG |
| Vision | Image analysis (multimodal-capable providers) |
| Voice | Android STT (input) + TTS (output) |
| Web | Tool-calling web search |
| Agentic | Planner → Research/Coding/Memory sub-agents with reasoning steps |
| Code | Code generation + analysis agent |
| Security | JWT auth, Fernet-encrypted API keys, EncryptedSharedPreferences, rate limiting |

## Quick start

```bash
# Backend
cd backend
cp .env.example .env          # fill in secrets + provider API keys
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Android
# Open ./android in Android Studio (Giraffe+), set BASE_URL in local.properties,
# then Build > Build Bundle(s)/APK(s) > Build APK(s).
```

See [`docs/`](docs/) for full API reference, DB schema, and APK build steps.

## Status / scope

This repository is a **complete, runnable foundation**. The backend runs end to end
once dependencies and at least one provider key are configured. Some advanced pieces
(production vector DB, full streaming token relay to Android, push notifications)
are implemented as clean, swappable interfaces ready to extend. See
[`docs/ROADMAP.md`](docs/ROADMAP.md).

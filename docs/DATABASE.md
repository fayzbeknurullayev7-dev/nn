# Database Schema

The ORM in [`backend/app/db/models.py`](../backend/app/db/models.py) is the
source of truth. A portable DDL mirror lives in
[`backend/app/db/schema.sql`](../backend/app/db/schema.sql).

Default engine is SQLite (`sqlite+aiosqlite`). For production set
`DATABASE_URL` to PostgreSQL (`postgresql+psycopg://…`) and run Alembic.

## Tables

| Table | Purpose | Key columns |
|-------|---------|-------------|
| `users` | accounts | `id` (uuid pk), `email` (unique), `hashed_password` (bcrypt) |
| `provider_keys` | per-user LLM keys | `provider`, `encrypted_key` (Fernet), FK `user_id` |
| `user_preferences` | long-term key/value prefs | `key`, `value`, FK `user_id` |
| `conversations` | chat threads | `title`, `provider`, `model`, FK `user_id` |
| `messages` | turns within a conversation | `role`, `content`, `meta_json` (reasoning/tool trace), FK `conversation_id` |
| `documents` | ingested files for RAG | `filename`, `mime_type`, `num_chunks`, FK `user_id` |
| `memory_items` | long-term semantic memory | `kind`, `content`, `importance`, FK `user_id` |

## Relationships

```
users 1───* provider_keys
users 1───* user_preferences
users 1───* conversations 1───* messages
users 1───* documents
users 1───* memory_items
```

All child rows cascade-delete with their `user` (and messages with their
`conversation`).

## Vector data

Embeddings are **not** stored in the relational DB. They live in the vector
store (`VECTOR_STORE_PATH`, default `./data/vectors`), namespaced per user:
- `"<user_id>"` — document chunks
- `"mem::<user_id>"` — long-term memory embeddings

`memory_items` keeps a relational copy of memory text/metadata; the vector store
holds the embedding for similarity search. Swap `NumpyVectorStore` for a managed
vector DB without touching the relational schema.

## Migrations

Dev convenience: tables are auto-created on startup via `init_db()`.
Production: use Alembic.

```bash
cd backend
alembic init alembic            # one-time
# set sqlalchemy.url / import Base.metadata in alembic/env.py
alembic revision --autogenerate -m "init"
alembic upgrade head
```

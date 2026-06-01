"""Pytest fixtures and safe test environment defaults."""
import os

# Ensure deterministic, offline-safe settings before app imports.
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-please-change")
os.environ.setdefault("ENCRYPTION_KEY", "")  # dev ephemeral Fernet key
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./test_aether.db")
os.environ.setdefault("ENVIRONMENT", "development")
os.environ.setdefault("EMBEDDING_PROVIDER", "local")  # force local hash embeddings

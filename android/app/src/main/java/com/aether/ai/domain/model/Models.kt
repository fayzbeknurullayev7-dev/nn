package com.aether.ai.domain.model

/** UI-facing domain models (decoupled from network DTOs). */

enum class Role { USER, ASSISTANT, SYSTEM }

data class ReasoningStep(
    val agent: String,
    val thought: String,
    val action: String? = null,
    val observation: String? = null,
)

data class ChatMessage(
    val id: String,
    val role: Role,
    val content: String,
    val reasoning: List<ReasoningStep> = emptyList(),
    val isStreaming: Boolean = false,
)

data class Conversation(
    val id: String,
    val title: String,
    val provider: String,
    val model: String,
    val updatedAt: String,
)

data class AuthTokens(
    val accessToken: String,
    val refreshToken: String,
)

package com.aether.ai.data.remote.dto

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

@Serializable
data class RegisterRequest(
    val email: String,
    val password: String,
    @SerialName("display_name") val displayName: String = "",
)

@Serializable
data class LoginRequest(val email: String, val password: String)

@Serializable
data class TokenResponse(
    @SerialName("access_token") val accessToken: String,
    @SerialName("refresh_token") val refreshToken: String,
    @SerialName("token_type") val tokenType: String = "bearer",
)

@Serializable
data class RefreshRequest(@SerialName("refresh_token") val refreshToken: String)

@Serializable
data class UserDto(
    val id: String,
    val email: String,
    @SerialName("display_name") val displayName: String,
)

@Serializable
data class ChatRequestDto(
    @SerialName("conversation_id") val conversationId: String? = null,
    val message: String,
    val provider: String? = null,
    val model: String? = null,
    @SerialName("use_rag") val useRag: Boolean = true,
    @SerialName("use_agents") val useAgents: Boolean = true,
    @SerialName("image_urls") val imageUrls: List<String> = emptyList(),
)

@Serializable
data class ReasoningStepDto(
    val agent: String,
    val thought: String,
    val action: String? = null,
    val observation: String? = null,
)

@Serializable
data class ChatResponseDto(
    @SerialName("conversation_id") val conversationId: String,
    @SerialName("message_id") val messageId: String,
    val content: String,
    val reasoning: List<ReasoningStepDto> = emptyList(),
    val provider: String,
    val model: String,
)

@Serializable
data class ConversationDto(
    val id: String,
    val title: String,
    val provider: String,
    val model: String,
    @SerialName("created_at") val createdAt: String,
    @SerialName("updated_at") val updatedAt: String,
)

@Serializable
data class MessageDto(
    val id: String,
    val role: String,
    val content: String,
    @SerialName("created_at") val createdAt: String,
)

@Serializable
data class SetKeyRequest(val provider: String, @SerialName("api_key") val apiKey: String)

@Serializable
data class UploadResponseDto(
    @SerialName("document_id") val documentId: String,
    val filename: String,
    val chunks: Int,
)

package com.aether.ai.data.repository

import com.aether.ai.data.remote.ApiService
import com.aether.ai.data.remote.ChatSocket
import com.aether.ai.data.remote.WsEvent
import com.aether.ai.data.remote.dto.ChatRequestDto
import com.aether.ai.domain.model.ChatMessage
import com.aether.ai.domain.model.Conversation
import com.aether.ai.domain.model.ReasoningStep
import com.aether.ai.domain.model.Role
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.MultipartBody
import okhttp3.RequestBody.Companion.toRequestBody

class ChatRepository(
    private val api: ApiService,
    private val socket: ChatSocket,
) {
    /** One-shot chat over REST (used as a fallback / non-streaming path). */
    suspend fun send(
        message: String,
        conversationId: String?,
        provider: String?,
        model: String?,
        useRag: Boolean,
        useAgents: Boolean,
    ): Result<ChatMessage> = withContext(Dispatchers.IO) {
        runCatching {
            val resp = api.chat(
                ChatRequestDto(
                    conversationId = conversationId,
                    message = message,
                    provider = provider,
                    model = model,
                    useRag = useRag,
                    useAgents = useAgents,
                )
            )
            ChatMessage(
                id = resp.messageId,
                role = Role.ASSISTANT,
                content = resp.content,
                reasoning = resp.reasoning.map {
                    ReasoningStep(it.agent, it.thought, it.action, it.observation)
                },
            )
        }
    }

    /** Streaming chat over WebSocket. */
    fun stream(
        message: String,
        conversationId: String?,
        provider: String?,
        model: String?,
        useRag: Boolean,
        useAgents: Boolean,
    ): Flow<WsEvent> =
        socket.connect(message, conversationId, provider, model, useRag, useAgents)

    suspend fun conversations(): List<Conversation> = withContext(Dispatchers.IO) {
        api.conversations().map {
            Conversation(it.id, it.title, it.provider, it.model, it.updatedAt)
        }
    }

    suspend fun messages(conversationId: String): List<ChatMessage> =
        withContext(Dispatchers.IO) {
            api.messages(conversationId).map {
                ChatMessage(
                    id = it.id,
                    role = when (it.role) {
                        "assistant" -> Role.ASSISTANT
                        "system" -> Role.SYSTEM
                        else -> Role.USER
                    },
                    content = it.content,
                )
            }
        }

    suspend fun uploadDocument(
        filename: String,
        mimeType: String,
        bytes: ByteArray,
    ): Result<Int> = withContext(Dispatchers.IO) {
        runCatching {
            val body = bytes.toRequestBody(
                mimeType.toMediaTypeOrNull() ?: "application/octet-stream".toMediaTypeOrNull()
            )
            val part = MultipartBody.Part.createFormData("file", filename, body)
            val resp = api.uploadDocument(part)
            resp.chunks
        }
    }
}

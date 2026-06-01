package com.aether.ai.ui.chat

import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewModelScope
import com.aether.ai.data.remote.WsEvent
import com.aether.ai.data.repository.ChatRepository
import com.aether.ai.domain.model.ChatMessage
import com.aether.ai.domain.model.ReasoningStep
import com.aether.ai.domain.model.Role
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.catch
import kotlinx.coroutines.flow.onEach
import kotlinx.coroutines.flow.launchIn
import kotlinx.coroutines.launch
import java.util.UUID

data class ChatUiState(
    val messages: List<ChatMessage> = emptyList(),
    val conversationId: String? = null,
    val provider: String? = null,
    val model: String? = null,
    val isStreaming: Boolean = false,
    val notice: String? = null,
    val error: String? = null,
)

class ChatViewModel(private val repo: ChatRepository) : ViewModel() {

    private val _state = MutableStateFlow(ChatUiState())
    val state: StateFlow<ChatUiState> = _state.asStateFlow()

    fun setProvider(provider: String?, model: String?) {
        _state.value = _state.value.copy(provider = provider, model = model)
    }

    fun uploadDocument(filename: String, mimeType: String, bytes: ByteArray) {
        viewModelScope.launch {
            repo.uploadDocument(filename, mimeType, bytes)
                .onSuccess { chunks ->
                    _state.value = _state.value.copy(
                        notice = "Indexed \"$filename\" ($chunks chunks) for retrieval.",
                    )
                }
                .onFailure {
                    _state.value = _state.value.copy(error = it.message ?: "Upload failed")
                }
        }
    }

    fun clearNotice() {
        _state.value = _state.value.copy(notice = null, error = null)
    }

    fun newConversation() {
        _state.value = ChatUiState(provider = _state.value.provider, model = _state.value.model)
    }

    fun send(text: String, useRag: Boolean = true, useAgents: Boolean = true) {
        val trimmed = text.trim()
        if (trimmed.isEmpty() || _state.value.isStreaming) return

        val userMsg = ChatMessage(UUID.randomUUID().toString(), Role.USER, trimmed)
        val assistantId = UUID.randomUUID().toString()
        val assistantMsg = ChatMessage(assistantId, Role.ASSISTANT, "", isStreaming = true)

        _state.value = _state.value.copy(
            messages = _state.value.messages + userMsg + assistantMsg,
            isStreaming = true,
            error = null,
        )

        val s = _state.value
        repo.stream(trimmed, s.conversationId, s.provider, s.model, useRag, useAgents)
            .onEach { event -> handleEvent(assistantId, event) }
            .catch { e -> finalizeError(assistantId, e.message ?: "Connection error") }
            .launchIn(viewModelScope)
    }

    private fun handleEvent(assistantId: String, event: WsEvent) {
        when (event) {
            is WsEvent.Step -> updateMessage(assistantId) {
                it.copy(reasoning = it.reasoning + ReasoningStep(event.agent, event.thought))
            }
            is WsEvent.Token -> updateMessage(assistantId) {
                it.copy(content = it.content + event.text)
            }
            is WsEvent.Done -> {
                _state.value = _state.value.copy(
                    conversationId = event.conversationId,
                    isStreaming = false,
                )
                updateMessage(assistantId) {
                    it.copy(content = event.content, isStreaming = false)
                }
            }
            is WsEvent.Error -> finalizeError(assistantId, event.message)
        }
    }

    private fun finalizeError(assistantId: String, message: String) {
        _state.value = _state.value.copy(isStreaming = false, error = message)
        updateMessage(assistantId) {
            it.copy(
                content = it.content.ifBlank { "⚠️ $message" },
                isStreaming = false,
            )
        }
    }

    private fun updateMessage(id: String, transform: (ChatMessage) -> ChatMessage) {
        _state.value = _state.value.copy(
            messages = _state.value.messages.map { if (it.id == id) transform(it) else it },
        )
    }

    class Factory(private val repo: ChatRepository) : ViewModelProvider.Factory {
        @Suppress("UNCHECKED_CAST")
        override fun <T : ViewModel> create(modelClass: Class<T>): T =
            ChatViewModel(repo) as T
    }
}

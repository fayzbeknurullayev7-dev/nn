package com.aether.ai.data.remote

import com.aether.ai.BuildConfig
import com.aether.ai.data.local.SecureStorage
import kotlinx.coroutines.channels.awaitClose
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.callbackFlow
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import kotlinx.serialization.json.put
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.Response
import okhttp3.WebSocket
import okhttp3.WebSocketListener

/** Streaming event emitted by the chat WebSocket. */
sealed interface WsEvent {
    data class Step(val agent: String, val thought: String) : WsEvent
    data class Token(val text: String) : WsEvent
    data class Done(val conversationId: String, val messageId: String, val content: String) : WsEvent
    data class Error(val message: String) : WsEvent
}

/**
 * Real-time chat over WebSocket. Emits [WsEvent]s as a cold Flow; the socket is
 * opened when collection begins and closed when collection stops.
 */
class ChatSocket(
    private val storage: SecureStorage,
    private val json: Json = NetworkModule.json,
) {
    private val client = OkHttpClient()

    fun connect(
        message: String,
        conversationId: String?,
        provider: String?,
        model: String?,
        useRag: Boolean = true,
        useAgents: Boolean = true,
    ): Flow<WsEvent> = callbackFlow {
        val token = storage.accessToken
        if (token == null) {
            trySend(WsEvent.Error("Not authenticated"))
            close()
            return@callbackFlow
        }

        val url = "${BuildConfig.WS_URL}?token=$token"
        val request = Request.Builder().url(url).build()

        val payload: JsonObject = buildJsonObject {
            put("message", message)
            conversationId?.let { put("conversation_id", it) }
            provider?.let { put("provider", it) }
            model?.let { put("model", it) }
            put("use_rag", useRag)
            put("use_agents", useAgents)
        }

        val listener = object : WebSocketListener() {
            override fun onOpen(webSocket: WebSocket, response: Response) {
                webSocket.send(json.encodeToString(JsonObject.serializer(), payload))
            }

            override fun onMessage(webSocket: WebSocket, text: String) {
                val obj = runCatching { json.parseToJsonElement(text).jsonObject }.getOrNull()
                    ?: return
                when (obj["type"]?.jsonPrimitive?.content) {
                    "step" -> {
                        val data = obj["data"]?.jsonObject
                        trySend(
                            WsEvent.Step(
                                agent = data?.get("agent")?.jsonPrimitive?.content ?: "",
                                thought = data?.get("thought")?.jsonPrimitive?.content ?: "",
                            )
                        )
                    }
                    "token" -> trySend(
                        WsEvent.Token(obj["data"]?.jsonPrimitive?.content ?: "")
                    )
                    "done" -> {
                        val data = obj["data"]?.jsonObject
                        trySend(
                            WsEvent.Done(
                                conversationId = data?.get("conversation_id")?.jsonPrimitive?.content ?: "",
                                messageId = data?.get("message_id")?.jsonPrimitive?.content ?: "",
                                content = data?.get("content")?.jsonPrimitive?.content ?: "",
                            )
                        )
                        close()
                    }
                    "error" -> {
                        trySend(WsEvent.Error(obj["data"]?.jsonPrimitive?.content ?: "error"))
                        close()
                    }
                }
            }

            override fun onFailure(webSocket: WebSocket, t: Throwable, response: Response?) {
                trySend(WsEvent.Error(t.message ?: "WebSocket failure"))
                close()
            }
        }

        val socket = client.newWebSocket(request, listener)
        awaitClose { socket.close(1000, "client closed") }
    }
}

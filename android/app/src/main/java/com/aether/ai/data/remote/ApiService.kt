package com.aether.ai.data.remote

import com.aether.ai.data.remote.dto.ChatRequestDto
import com.aether.ai.data.remote.dto.ChatResponseDto
import com.aether.ai.data.remote.dto.ConversationDto
import com.aether.ai.data.remote.dto.LoginRequest
import com.aether.ai.data.remote.dto.MessageDto
import com.aether.ai.data.remote.dto.RefreshRequest
import com.aether.ai.data.remote.dto.RegisterRequest
import com.aether.ai.data.remote.dto.SetKeyRequest
import com.aether.ai.data.remote.dto.TokenResponse
import com.aether.ai.data.remote.dto.UploadResponseDto
import com.aether.ai.data.remote.dto.UserDto
import okhttp3.MultipartBody
import retrofit2.http.Body
import retrofit2.http.DELETE
import retrofit2.http.GET
import retrofit2.http.Multipart
import retrofit2.http.POST
import retrofit2.http.PUT
import retrofit2.http.Part
import retrofit2.http.Path

interface ApiService {

    @POST("api/v1/auth/register")
    suspend fun register(@Body body: RegisterRequest): TokenResponse

    @POST("api/v1/auth/login")
    suspend fun login(@Body body: LoginRequest): TokenResponse

    @POST("api/v1/auth/refresh")
    suspend fun refresh(@Body body: RefreshRequest): TokenResponse

    @GET("api/v1/auth/me")
    suspend fun me(): UserDto

    @POST("api/v1/chat")
    suspend fun chat(@Body body: ChatRequestDto): ChatResponseDto

    @GET("api/v1/conversations")
    suspend fun conversations(): List<ConversationDto>

    @GET("api/v1/conversations/{id}/messages")
    suspend fun messages(@Path("id") conversationId: String): List<MessageDto>

    @DELETE("api/v1/conversations/{id}")
    suspend fun deleteConversation(@Path("id") conversationId: String)

    @Multipart
    @POST("api/v1/documents/upload")
    suspend fun uploadDocument(@Part file: MultipartBody.Part): UploadResponseDto

    @PUT("api/v1/keys")
    suspend fun setProviderKey(@Body body: SetKeyRequest): Map<String, String>
}

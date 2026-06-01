package com.aether.ai.data.remote

import com.aether.ai.data.local.SecureStorage
import com.aether.ai.data.remote.dto.RefreshRequest
import kotlinx.serialization.json.Json
import okhttp3.Authenticator
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import okhttp3.Response
import okhttp3.Route
import com.aether.ai.data.remote.dto.TokenResponse

/**
 * On a 401, attempts a single token refresh using the stored refresh token,
 * then retries the original request with the new access token.
 */
class TokenAuthenticator(
    private val storage: SecureStorage,
    private val baseUrl: String,
    private val json: Json,
) : Authenticator {

    private val client = OkHttpClient()

    override fun authenticate(route: Route?, response: Response): Request? {
        if (responseCount(response) >= 2) return null // avoid infinite loops
        val refresh = storage.refreshToken ?: return null

        val body = json.encodeToString(RefreshRequest.serializer(), RefreshRequest(refresh))
            .toRequestBody("application/json".toMediaType())
        val req = Request.Builder()
            .url("${baseUrl.trimEnd('/')}/api/v1/auth/refresh")
            .post(body)
            .build()

        client.newCall(req).execute().use { resp ->
            if (!resp.isSuccessful) {
                storage.clear()
                return null
            }
            val tokens = json.decodeFromString(
                TokenResponse.serializer(),
                resp.body?.string() ?: return null,
            )
            storage.saveTokens(tokens.accessToken, tokens.refreshToken)
            return response.request.newBuilder()
                .header("Authorization", "Bearer ${tokens.accessToken}")
                .build()
        }
    }

    private fun responseCount(response: Response): Int {
        var prior = response.priorResponse
        var count = 1
        while (prior != null) {
            count++
            prior = prior.priorResponse
        }
        return count
    }
}

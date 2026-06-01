package com.aether.ai.data.repository

import com.aether.ai.data.local.SecureStorage
import com.aether.ai.data.remote.ApiService
import com.aether.ai.data.remote.dto.LoginRequest
import com.aether.ai.data.remote.dto.RegisterRequest
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

class AuthRepository(
    private val api: ApiService,
    private val storage: SecureStorage,
) {
    val isLoggedIn: Boolean get() = storage.isLoggedIn

    suspend fun login(email: String, password: String): Result<Unit> =
        withContext(Dispatchers.IO) {
            runCatching {
                val tokens = api.login(LoginRequest(email, password))
                storage.saveTokens(tokens.accessToken, tokens.refreshToken)
            }
        }

    suspend fun register(email: String, password: String, name: String): Result<Unit> =
        withContext(Dispatchers.IO) {
            runCatching {
                val tokens = api.register(RegisterRequest(email, password, name))
                storage.saveTokens(tokens.accessToken, tokens.refreshToken)
            }
        }

    fun logout() = storage.clear()
}

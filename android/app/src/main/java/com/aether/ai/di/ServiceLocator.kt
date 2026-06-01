package com.aether.ai.di

import android.content.Context
import com.aether.ai.data.local.SecureStorage
import com.aether.ai.data.remote.ApiService
import com.aether.ai.data.remote.ChatSocket
import com.aether.ai.data.remote.NetworkModule
import com.aether.ai.data.repository.AuthRepository
import com.aether.ai.data.repository.ChatRepository

/**
 * Lightweight manual dependency container. Kept intentionally simple and free
 * of annotation processors; swap for Hilt/Koin as the app grows.
 */
class ServiceLocator(context: Context) {

    val secureStorage: SecureStorage by lazy { SecureStorage(context.applicationContext) }

    private val apiService: ApiService by lazy {
        NetworkModule.apiService(NetworkModule.okHttpClient(secureStorage))
    }

    private val chatSocket: ChatSocket by lazy { ChatSocket(secureStorage) }

    val authRepository: AuthRepository by lazy {
        AuthRepository(apiService, secureStorage)
    }

    val chatRepository: ChatRepository by lazy {
        ChatRepository(apiService, chatSocket)
    }
}

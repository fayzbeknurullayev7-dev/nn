package com.aether.ai.data.remote

import com.aether.ai.data.local.SecureStorage
import okhttp3.Interceptor
import okhttp3.Response

/** Attaches the bearer access token to every outgoing request. */
class AuthInterceptor(private val storage: SecureStorage) : Interceptor {
    override fun intercept(chain: Interceptor.Chain): Response {
        val original = chain.request()
        val token = storage.accessToken
        val request = if (token != null && original.header("Authorization") == null) {
            original.newBuilder()
                .addHeader("Authorization", "Bearer $token")
                .build()
        } else {
            original
        }
        return chain.proceed(request)
    }
}

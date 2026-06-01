package com.aether.ai

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import com.aether.ai.ui.auth.AuthScreen
import com.aether.ai.ui.chat.ChatScreen
import com.aether.ai.ui.theme.AetherTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        val locator = (application as AetherApp).locator

        setContent {
            AetherTheme {
                val navController = rememberNavController()
                val start = if (locator.authRepository.isLoggedIn) "chat" else "auth"

                NavHost(navController = navController, startDestination = start) {
                    composable("auth") {
                        AuthScreen(
                            authRepository = locator.authRepository,
                            onAuthenticated = {
                                navController.navigate("chat") {
                                    popUpTo("auth") { inclusive = true }
                                }
                            },
                        )
                    }
                    composable("chat") {
                        ChatScreen(
                            chatRepository = locator.chatRepository,
                            onLogout = {
                                locator.authRepository.logout()
                                navController.navigate("auth") {
                                    popUpTo("chat") { inclusive = true }
                                }
                            },
                        )
                    }
                }
            }
        }
    }
}

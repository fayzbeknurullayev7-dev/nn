package com.aether.ai.ui.auth

import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewModelScope
import com.aether.ai.data.repository.AuthRepository
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

data class AuthUiState(
    val isRegister: Boolean = false,
    val loading: Boolean = false,
    val error: String? = null,
)

class AuthViewModel(private val repo: AuthRepository) : ViewModel() {

    private val _state = MutableStateFlow(AuthUiState())
    val state: StateFlow<AuthUiState> = _state.asStateFlow()

    fun toggleMode() {
        _state.value = _state.value.copy(isRegister = !_state.value.isRegister, error = null)
    }

    fun submit(email: String, password: String, name: String, onSuccess: () -> Unit) {
        if (email.isBlank() || password.length < 8) {
            _state.value = _state.value.copy(error = "Enter a valid email and 8+ char password")
            return
        }
        _state.value = _state.value.copy(loading = true, error = null)
        viewModelScope.launch {
            val result = if (_state.value.isRegister) {
                repo.register(email, password, name)
            } else {
                repo.login(email, password)
            }
            result
                .onSuccess {
                    _state.value = _state.value.copy(loading = false)
                    onSuccess()
                }
                .onFailure {
                    _state.value = _state.value.copy(
                        loading = false,
                        error = it.message ?: "Authentication failed",
                    )
                }
        }
    }

    class Factory(private val repo: AuthRepository) : ViewModelProvider.Factory {
        @Suppress("UNCHECKED_CAST")
        override fun <T : ViewModel> create(modelClass: Class<T>): T =
            AuthViewModel(repo) as T
    }
}

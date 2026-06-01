package com.aether.ai

import android.app.Application
import com.aether.ai.di.ServiceLocator

class AetherApp : Application() {
    lateinit var locator: ServiceLocator
        private set

    override fun onCreate() {
        super.onCreate()
        locator = ServiceLocator(this)
    }
}

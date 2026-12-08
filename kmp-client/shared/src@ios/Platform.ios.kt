package com.roadslug.app

import io.ktor.client.HttpClient
import io.ktor.client.engine.darwin.Darwin
import platform.UIKit.UIDevice

class IOSPlatform : Platform {
    override val name: String = UIDevice.currentDevice.systemName() + " " + UIDevice.currentDevice.systemVersion
}

actual fun getPlatform(): Platform = IOSPlatform()

actual fun apiBaseUrl(): String = "http://localhost:8000"

actual fun createRoadslugHttpClient(): HttpClient = HttpClient(Darwin) {
    expectSuccess = false
}

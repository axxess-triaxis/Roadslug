package com.roadslug.app

import io.ktor.client.HttpClient
import io.ktor.client.engine.cio.CIO

class JVMPlatform : Platform {
    override val name: String = "Java ${System.getProperty("java.version")}"
}

actual fun getPlatform(): Platform = JVMPlatform()

actual fun apiBaseUrl(): String = "http://127.0.0.1:8000"

actual fun createRoadslugHttpClient(): HttpClient = HttpClient(CIO) {
    expectSuccess = false
}

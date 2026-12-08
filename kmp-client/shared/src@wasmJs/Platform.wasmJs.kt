package com.roadslug.app

import io.ktor.client.HttpClient
import io.ktor.client.engine.js.Js

class WasmPlatform : Platform {
    override val name: String = "Web with Kotlin/Wasm"
}

actual fun getPlatform(): Platform = WasmPlatform()

actual fun apiBaseUrl(): String = "http://127.0.0.1:8000"

actual fun createRoadslugHttpClient(): HttpClient = HttpClient(Js) {
    expectSuccess = false
}

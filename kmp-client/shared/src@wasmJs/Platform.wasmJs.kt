package com.roadslug.app

class WasmPlatform : Platform {
    override val name: String = "Web with Kotlin/Wasm"
}

actual fun getPlatform(): Platform = WasmPlatform()

actual fun apiBaseUrl(): String = "http://127.0.0.1:8000"

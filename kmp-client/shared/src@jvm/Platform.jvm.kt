package com.roadslug.app

class JVMPlatform : Platform {
    override val name: String = "Java ${System.getProperty("java.version")}"
}

actual fun getPlatform(): Platform = JVMPlatform()

actual fun apiBaseUrl(): String = "http://127.0.0.1:8000"

package com.roadslug.app

import io.ktor.client.HttpClient

interface Platform {
    val name: String
}

expect fun getPlatform(): Platform

expect fun apiBaseUrl(): String

expect fun createRoadslugHttpClient(): HttpClient

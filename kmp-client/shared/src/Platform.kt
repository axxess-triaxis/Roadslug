package com.roadslug.app

interface Platform {
    val name: String
}

expect fun getPlatform(): Platform

expect fun apiBaseUrl(): String

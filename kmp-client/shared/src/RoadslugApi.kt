package com.roadslug.app

import io.ktor.client.HttpClient
import io.ktor.client.engine.cio.CIO
import io.ktor.client.request.post
import io.ktor.client.request.setBody
import io.ktor.client.statement.bodyAsText
import io.ktor.http.ContentType
import io.ktor.http.contentType
import io.ktor.http.isSuccess
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.contentOrNull
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import kotlinx.serialization.json.put

object RoadslugApi {
    private val client = HttpClient(CIO) {
        expectSuccess = false
    }

    suspend fun analyze(username: String, roleDescription: String): JsonObject {
        val response = client.post("${apiBaseUrl().trimEnd('/')}/api/analyze/") {
            contentType(ContentType.Application.Json)
            setBody(
                buildJsonObject {
                    put("github_username", username)
                    put("role_description", roleDescription)
                }.toString(),
            )
        }
        val payload = Json.parseToJsonElement(response.bodyAsText()).jsonObject
        if (!response.status.isSuccess()) {
            val message = payload["error"]?.jsonPrimitive?.contentOrNull
            throw IllegalStateException(message ?: "Analysis failed (${response.status.value}).")
        }
        return payload
    }
}

package com.roadslug.app

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeContentPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.launch
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import kotlinx.serialization.json.contentOrNull

private val ink = Color(0xFF142820)
private val green = Color(0xFF14785A)
private val canvas = Color(0xFFF7F8F5)
private val border = Color(0xFFE2E7E1)
private val muted = Color(0xFF5C6B61)

@Composable
fun App() {
    var username by remember { mutableStateOf("") }
    var roleDescription by remember { mutableStateOf("") }
    var result by remember { mutableStateOf<JsonObject?>(null) }
    var error by remember { mutableStateOf<String?>(null) }
    var loading by remember { mutableStateOf(false) }
    val scope = rememberCoroutineScope()

    MaterialTheme(
        colorScheme = lightColorScheme(
            primary = green,
            onPrimary = Color.White,
            background = canvas,
            surface = Color.White,
            onSurface = ink,
        ),
    ) {
        Column(
            modifier = Modifier
                .fillMaxSize()
                .background(canvas)
                .safeContentPadding()
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 24.dp, vertical = 28.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Column(
                modifier = Modifier.fillMaxWidth().padding(bottom = 24.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                Text(
                    text = "ROADSLUG",
                    color = green,
                    style = MaterialTheme.typography.labelLarge,
                    fontWeight = FontWeight.Bold,
                )
                Text(
                    text = "Turn role requirements into proof of work.",
                    color = ink,
                    style = MaterialTheme.typography.headlineMedium,
                    fontWeight = FontWeight.Bold,
                )
                Text(
                    text = "Compare a role you provide with public GitHub project descriptions, topics, and READMEs.",
                    color = muted,
                    style = MaterialTheme.typography.bodyLarge,
                )
            }

            Card(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(20.dp),
                colors = CardDefaults.cardColors(containerColor = Color.White),
                elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
            ) {
                Column(
                    modifier = Modifier.padding(20.dp),
                    verticalArrangement = Arrangement.spacedBy(14.dp),
                ) {
                    OutlinedTextField(
                        value = username,
                        onValueChange = { username = it.take(39) },
                        modifier = Modifier.fillMaxWidth(),
                        label = { Text("Public GitHub username") },
                        placeholder = { Text("octocat") },
                        singleLine = true,
                    )
                    OutlinedTextField(
                        value = roleDescription,
                        onValueChange = { roleDescription = it.take(6000) },
                        modifier = Modifier.fillMaxWidth(),
                        label = { Text("Role description") },
                        placeholder = { Text("Paste the skills and responsibilities to compare…") },
                        minLines = 5,
                        maxLines = 9,
                    )
                    Button(
                        onClick = {
                            scope.launch {
                                loading = true
                                error = null
                                result = null
                                try {
                                    result = RoadslugApi.analyze(
                                        username.trim(),
                                        roleDescription.trim(),
                                    )
                                } catch (failure: Exception) {
                                    error = failure.message ?: "Analysis could not be completed."
                                } finally {
                                    loading = false
                                }
                            }
                        },
                        enabled = !loading &&
                            username.isNotBlank() &&
                            roleDescription.trim().length >= 30,
                        modifier = Modifier.fillMaxWidth(),
                    ) {
                        if (loading) {
                            CircularProgressIndicator(
                                modifier = Modifier.size(18.dp),
                                color = Color.White,
                                strokeWidth = 2.dp,
                            )
                            Spacer(Modifier.size(10.dp))
                        }
                        Text(if (loading) "Checking public evidence…" else "Find evidence and gaps")
                    }
                    Text(
                        text = "Only public repositories are checked. The API stores role descriptions and results; do not submit confidential text.",
                        color = muted,
                        style = MaterialTheme.typography.bodySmall,
                    )
                }
            }

            error?.let { message ->
                Spacer(Modifier.height(18.dp))
                MessageCard(message = message)
            }
            result?.let { analysis ->
                Spacer(Modifier.height(28.dp))
                AnalysisResults(analysis)
            }

            Spacer(Modifier.height(24.dp))
            Text(
                text = "A text match is a weak signal, not proof of proficiency. No public match means no evidence was found in the sample—not that a skill is missing.",
                color = muted,
                style = MaterialTheme.typography.bodySmall,
            )
        }
    }
}

@Composable
private fun AnalysisResults(result: JsonObject) {
    val profile = result["profile"]?.asObject()
    val username = profile?.text("username") ?: "GitHub profile"
    val reviewed = profile?.text("repositories_reviewed") ?: "0"
    val evidenceFound = result.text("evidence_found") ?: "0"
    val assessed = result.text("role_skills_assessed") ?: "0"
    val assessments = result["assessments"].asArray()

    Column(
        modifier = Modifier.fillMaxWidth(),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Text(
            text = "Evidence snapshot",
            color = ink,
            style = MaterialTheme.typography.headlineSmall,
            fontWeight = FontWeight.Bold,
        )
        Text(
            text = "@$username · $reviewed repositories reviewed · $evidenceFound of $assessed role skills with text signals",
            color = muted,
            style = MaterialTheme.typography.bodyMedium,
        )

        if (assessments.isEmpty()) {
            MessageCard(
                message = "No role skills matched this MVP's catalog. That's a catalog limitation, not a judgment about the role.",
            )
        }
        assessments.forEach { item ->
            item.asObject()?.let { assessment -> SkillAssessment(assessment) }
        }

        result["limitations"].asArray().forEach { limitation ->
            Text(
                text = "• ${limitation.asText()}",
                color = muted,
                style = MaterialTheme.typography.bodySmall,
            )
        }
    }
}

@Composable
private fun SkillAssessment(assessment: JsonObject) {
    val found = assessment.text("status") == "evidence_found"
    val evidence = assessment["evidence"].asArray()
    val challenge = assessment["challenge"]?.asObject()
    Card(
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(containerColor = Color.White),
        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp),
    ) {
        Column(
            modifier = Modifier.padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Text(
                text = assessment.text("skill") ?: "Skill",
                color = ink,
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.SemiBold,
            )
            Text(
                text = if (found) "Text signal found · low confidence"
                else "No public evidence found · very low confidence",
                color = if (found) green else Color(0xFF765A16),
                style = MaterialTheme.typography.labelMedium,
                fontWeight = FontWeight.SemiBold,
            )
            evidence.forEach { entry ->
                val item = entry.asObject() ?: return@forEach
                Surface(
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(10.dp),
                    color = canvas,
                    border = androidx.compose.foundation.BorderStroke(1.dp, border),
                ) {
                    Column(
                        modifier = Modifier.padding(12.dp),
                        verticalArrangement = Arrangement.spacedBy(5.dp),
                    ) {
                        Text(
                            text = "${item.text("repository") ?: "Repository"} · ${item.text("source") ?: "Source"}",
                            color = ink,
                            fontWeight = FontWeight.SemiBold,
                            style = MaterialTheme.typography.labelLarge,
                        )
                        Text(
                            text = item.text("excerpt") ?: "",
                            color = muted,
                            style = MaterialTheme.typography.bodyMedium,
                        )
                        Text(
                            text = item.text("url") ?: "",
                            color = green,
                            style = MaterialTheme.typography.bodySmall,
                        )
                    }
                }
            }
            if (challenge != null) {
                Text(
                    text = "Build-to-proof idea: ${challenge.text("title") ?: "Try a focused project"}",
                    color = ink,
                    fontWeight = FontWeight.SemiBold,
                )
                Text(
                    text = challenge.text("outcome") ?: "",
                    color = muted,
                    style = MaterialTheme.typography.bodyMedium,
                )
            }
        }
    }
}

@Composable
private fun MessageCard(message: String) {
    Card(
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(14.dp),
        colors = CardDefaults.cardColors(containerColor = Color.White),
    ) {
        Text(
            text = message,
            modifier = Modifier.padding(16.dp),
            color = Color(0xFF8A312A),
            style = MaterialTheme.typography.bodyMedium,
        )
    }
}

private fun JsonObject.text(key: String): String? =
    this[key]?.jsonPrimitive?.contentOrNull

private fun JsonElement?.asObject(): JsonObject? =
    (this as? JsonObject)

private fun JsonElement?.asArray(): JsonArray =
    this as? JsonArray ?: JsonArray(emptyList())

private fun JsonElement.asText(): String =
    jsonPrimitive.contentOrNull ?: toString()

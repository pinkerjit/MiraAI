package ai.mira.mobile

import android.content.Context
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Send
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

private data class ChatMessage(val role: String, val content: String)

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { MiraApp(applicationContext) }
    }
}

@Composable
private fun MiraApp(context: Context) {
    val prefs = remember { context.getSharedPreferences("mira_android", Context.MODE_PRIVATE) }
    var server by remember { mutableStateOf(prefs.getString("server", "") ?: "") }
    var draft by remember { mutableStateOf("") }
    var messages by remember { mutableStateOf(loadMessages(prefs)) }
    var busy by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf<String?>(null) }
    val scope = rememberCoroutineScope()

    MaterialTheme(colorScheme = darkColorScheme(
        primary = Color(0xFFB8A7FF),
        background = Color(0xFF101116),
        surface = Color(0xFF191B23)
    )) {
        Surface(Modifier.fillMaxSize(), color = MaterialTheme.colorScheme.background) {
            Column(Modifier.fillMaxSize().padding(16.dp)) {
                Text("Mira AI", style = MaterialTheme.typography.headlineMedium, color = Color.White)
                Text("Your private AI assistant", color = Color.LightGray)
                Spacer(Modifier.height(12.dp))
                OutlinedTextField(
                    value = server,
                    onValueChange = { server = it.trim(); prefs.edit().putString("server", server).apply() },
                    label = { Text("Mira server HTTPS URL") },
                    placeholder = { Text("https://your-mira-server.example") },
                    singleLine = true,
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Uri),
                    modifier = Modifier.fillMaxWidth()
                )
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End) {
                    TextButton(onClick = {
                        messages = emptyList()
                        prefs.edit().remove("messages").apply()
                        error = null
                    }) { Text("New chat") }
                }
                LazyColumn(
                    modifier = Modifier.weight(1f).fillMaxWidth(),
                    verticalArrangement = Arrangement.spacedBy(10.dp),
                    reverseLayout = false
                ) {
                    items(messages) { message ->
                        val mine = message.role == "user"
                        Row(Modifier.fillMaxWidth(), horizontalArrangement = if (mine) Arrangement.End else Arrangement.Start) {
                            Surface(
                                color = if (mine) Color(0xFF5546A5) else Color(0xFF252833),
                                shape = RoundedCornerShape(18.dp),
                                modifier = Modifier.widthIn(max = 320.dp)
                            ) {
                                Text(message.content, color = Color.White, modifier = Modifier.padding(14.dp))
                            }
                        }
                    }
                    if (busy) item { Text("Mira is thinking…", color = Color.LightGray) }
                }
                error?.let { Text(it, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall) }
                Spacer(Modifier.height(8.dp))
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedTextField(
                        value = draft,
                        onValueChange = { draft = it },
                        modifier = Modifier.weight(1f),
                        placeholder = { Text("Message Mira…") },
                        maxLines = 5
                    )
                    IconButton(
                        enabled = !busy && draft.isNotBlank(),
                        onClick = {
                            val text = draft.trim()
                            draft = ""
                            scope.launch {
                                busy = true
                                error = null
                                val updated = messages + ChatMessage("user", text)
                                messages = updated
                                saveMessages(prefs, updated)
                                try {
                                    val answer = withContext(Dispatchers.IO) { sendMessage(server, updated) }
                                    messages = updated + ChatMessage("assistant", answer)
                                    saveMessages(prefs, messages)
                                } catch (e: Exception) {
                                    error = e.message ?: "Could not connect to Mira."
                                } finally { busy = false }
                            }
                        }
                    ) { Icon(Icons.Default.Send, contentDescription = "Send message", tint = Color.White) }
                }
                Text("Connect to your own Mira server. HTTPS is required.", color = Color.Gray, style = MaterialTheme.typography.labelSmall)
            }
        }
    }
}

private fun sendMessage(serverAddress: String, messages: List<ChatMessage>): String {
    val base = serverAddress.trim().trimEnd('/')
    require(base.startsWith("https://", ignoreCase = true)) {
        "Enter a valid HTTPS address for your Mira server."
    }
    val payload = JSONObject().apply {
        put("messages", JSONArray().apply {
            messages.forEach { put(JSONObject().put("role", it.role).put("content", it.content)) }
        })
        put("language", "auto")
        put("web_search", false)
        put("memory", "")
        put("personality", "warm")
    }
    val connection = (URL("$base/api/chat").openConnection() as HttpURLConnection).apply {
        requestMethod = "POST"
        connectTimeout = 15_000
        readTimeout = 180_000
        doOutput = true
        setRequestProperty("Content-Type", "application/json; charset=utf-8")
    }
    try {
        connection.outputStream.use { it.write(payload.toString().toByteArray(Charsets.UTF_8)) }
        val code = connection.responseCode
        val stream = if (code in 200..299) connection.inputStream else connection.errorStream
        val body = stream?.bufferedReader()?.use { it.readText() }.orEmpty()
        if (code !in 200..299) {
            val detail = runCatching { JSONObject(body).optString("detail") }.getOrNull()
            throw IllegalStateException(detail?.takeIf { it.isNotBlank() } ?: "Mira server returned HTTP $code.")
        }
        return JSONObject(body).optString("reply").takeIf { it.isNotBlank() }
            ?: throw IllegalStateException("Mira returned an empty response.")
    } finally {
        connection.disconnect()
    }
}

private fun loadMessages(prefs: android.content.SharedPreferences): List<ChatMessage> =
    runCatching {
        val array = JSONArray(prefs.getString("messages", "[]"))
        (0 until array.length()).mapNotNull { index ->
            val item = array.optJSONObject(index) ?: return@mapNotNull null
            val role = item.optString("role")
            val content = item.optString("content")
            if (role in listOf("user", "assistant") && content.isNotBlank()) ChatMessage(role, content) else null
        }.takeLast(100)
    }.getOrDefault(emptyList())

private fun saveMessages(prefs: android.content.SharedPreferences, messages: List<ChatMessage>) {
    val array = JSONArray()
    messages.takeLast(100).forEach { array.put(JSONObject().put("role", it.role).put("content", it.content)) }
    prefs.edit().putString("messages", array.toString()).apply()
}

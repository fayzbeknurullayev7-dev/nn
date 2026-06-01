package com.aether.ai.ui.components

import androidx.compose.foundation.background
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ContentCopy
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/** Minimal, language-agnostic syntax highlighter for fenced code blocks. */
private val Keywords = setOf(
    "fun", "val", "var", "class", "object", "interface", "return", "if", "else",
    "for", "while", "when", "import", "package", "private", "public", "suspend",
    "def", "lambda", "from", "as", "with", "try", "except", "finally", "raise",
    "const", "let", "function", "async", "await", "new", "void", "int", "float",
    "String", "Boolean", "true", "false", "null", "None", "True", "False", "this",
)

private val KeywordColor = Color(0xFFC586C0)
private val StringColor = Color(0xFFCE9178)
private val CommentColor = Color(0xFF6A9955)
private val NumberColor = Color(0xFFB5CEA8)
private val DefaultCodeColor = Color(0xFFD4D4D4)

private fun highlight(code: String): AnnotatedString = buildAnnotatedString {
    code.lines().forEachIndexed { index, line ->
        if (index > 0) append("\n")
        val trimmed = line.trimStart()
        if (trimmed.startsWith("//") || trimmed.startsWith("#")) {
            withStyle(SpanStyle(color = CommentColor)) { append(line) }
            return@forEachIndexed
        }
        var i = 0
        val n = line.length
        while (i < n) {
            val c = line[i]
            when {
                c == '"' || c == '\'' -> {
                    val end = line.indexOf(c, i + 1).let { if (it == -1) n - 1 else it }
                    withStyle(SpanStyle(color = StringColor)) {
                        append(line.substring(i, (end + 1).coerceAtMost(n)))
                    }
                    i = end + 1
                }
                c.isLetter() || c == '_' -> {
                    var j = i
                    while (j < n && (line[j].isLetterOrDigit() || line[j] == '_')) j++
                    val word = line.substring(i, j)
                    val style = if (word in Keywords) {
                        SpanStyle(color = KeywordColor)
                    } else {
                        SpanStyle(color = DefaultCodeColor)
                    }
                    withStyle(style) { append(word) }
                    i = j
                }
                c.isDigit() -> {
                    var j = i
                    while (j < n && (line[j].isDigit() || line[j] == '.')) j++
                    withStyle(SpanStyle(color = NumberColor)) { append(line.substring(i, j)) }
                    i = j
                }
                else -> {
                    withStyle(SpanStyle(color = DefaultCodeColor)) { append(c.toString()) }
                    i++
                }
            }
        }
    }
}

@Composable
fun CodeBlock(language: String, code: String, modifier: Modifier = Modifier) {
    val clipboard = LocalClipboardManager.current
    Column(
        modifier = modifier
            .fillMaxWidth()
            .background(Color(0xFF0B0D10), RoundedCornerShape(10.dp))
            .padding(start = 12.dp, end = 4.dp, top = 4.dp, bottom = 12.dp),
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text(
                text = language.ifBlank { "code" },
                color = Color(0xFF8A8F98),
                fontSize = 12.sp,
            )
            IconButton(onClick = { clipboard.setText(AnnotatedString(code)) }) {
                Icon(
                    Icons.Default.ContentCopy,
                    contentDescription = "Copy code",
                    tint = Color(0xFF8A8F98),
                )
            }
        }
        Text(
            text = highlight(code.trimEnd()),
            fontFamily = FontFamily.Monospace,
            fontSize = 13.sp,
            lineHeight = 19.sp,
            modifier = Modifier.horizontalScroll(rememberScrollState()),
        )
    }
}

package com.axiomaticroute.homescreen

import android.annotation.SuppressLint
import android.content.Context
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebView
import android.webkit.WebViewClient
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.coroutines.withContext
import kotlinx.coroutines.withTimeout
import org.json.JSONObject
import org.json.JSONTokener
import kotlin.coroutines.resume

/** Her place in every game, plus the chosen town and news pages, as one file that can be moved to another phone or a newly installed app. */
data class Saved(val games: Map<String, String>, val town: String?, val news: List<Source>, val songs: String? = null) {
    fun json(): String = JSONObject().put("app", "moms-phone").put("games", JSONObject(games)).put("town", town ?: JSONObject.NULL).put("songs", songs ?: JSONObject.NULL)
        .put("news", org.json.JSONArray(news.map { JSONObject().put("name", it.name).put("url", it.url) })).toString()

    companion object {
        fun of(s: String): Saved {
            val o = JSONObject(s); require(o.optString("app") == "moms-phone") { "another kind of file" }
            val g = o.getJSONObject("games"); val n = o.optJSONArray("news")
            return Saved(g.keys().asSequence().associateWith { g.getString(it) }, if (o.isNull("town")) null else o.optString("town"),
                n?.let { (0 until it.length()).map { i -> it.getJSONObject(i) }.map { e -> Source(e.getString("name"), e.getString("url")) } }.orEmpty().filter { it.url.startsWith("https://") }, if (o.isNull("songs")) null else o.optString("songs"))
        }
    }
}

/** Runs a line of script on an empty page that shares the games' storage, and gives back its text. */
@SuppressLint("SetJavaScriptEnabled")
private suspend fun inGameStorage(ctx: Context, script: String): String = withContext(Dispatchers.Main) {
    val w = WebView(ctx)
    try {
        withTimeout(20_000) {
            suspendCancellableCoroutine<Unit> { c ->
                w.settings.javaScriptEnabled = true; w.settings.domStorageEnabled = true
                w.webViewClient = object : WebViewClient() {
                    override fun shouldInterceptRequest(v: WebView, r: WebResourceRequest) = WebResourceResponse("text/html", "utf-8", "<!DOCTYPE html><title>-</title>".byteInputStream())
                    override fun onPageFinished(v: WebView, url: String) { if (c.isActive) c.resume(Unit) }
                }
                w.loadUrl("https://$GAME_HOST/storage.html")
            }
            suspendCancellableCoroutine { c -> w.evaluateJavascript(script) { if (c.isActive) c.resume(it) } }
        }.let { JSONTokener(it).nextValue() as String } // the answer arrives as a quoted string
    } finally { w.destroy() }
}

suspend fun readGames(ctx: Context): Map<String, String> = JSONObject(inGameStorage(ctx, "JSON.stringify(Object.fromEntries(Object.entries(localStorage)))")).let { o -> o.keys().asSequence().associateWith { o.getString(it) } }

suspend fun writeGames(ctx: Context, games: Map<String, String>) {
    val r = inGameStorage(ctx, "(()=>{const g=JSON.parse(${JSONObject.quote(JSONObject(games).toString())});localStorage.clear();for(const k in g)localStorage.setItem(k,g[k]);return 'done'})()")
    check(r == "done")
}

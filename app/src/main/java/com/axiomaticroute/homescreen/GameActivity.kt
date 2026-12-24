package com.axiomaticroute.homescreen

import android.annotation.SuppressLint
import android.app.Activity
import android.os.Bundle
import android.view.ViewGroup
import android.webkit.RenderProcessGoneDetail
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.FrameLayout
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat

const val GAME_HOST = "moms-phone.invalid" // never a real site; every request is answered from the phone

fun mimeOf(path: String) = when (path.substringAfterLast('.').lowercase()) {
    "html" -> "text/html"; "js" -> "text/javascript"; "css" -> "text/css"; "json" -> "application/json"; "svg" -> "image/svg+xml"
    "png" -> "image/png"; "jpg", "jpeg" -> "image/jpeg"; "webp" -> "image/webp"; "woff2" -> "font/woff2"; "mp3" -> "audio/mpeg"; "wav" -> "audio/wav"
    else -> "application/octet-stream"
}

/** Shows one game full screen. Games run from files on the phone and cannot reach the internet or the rest of the app. */
class GameActivity : Activity() {
    private var web: WebView? = null

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val page = intent.getStringExtra("page") ?: return finish()
        val content = Content(applicationContext); val photos = Photos(applicationContext)
        val box = FrameLayout(this).apply { setBackgroundColor(getColor(R.color.pine)) }
        val w = WebView(this).also { web = it }
        w.setBackgroundColor(getColor(R.color.pine))
        w.settings.apply {
            javaScriptEnabled = true; domStorageEnabled = true
            allowFileAccess = false; allowContentAccess = false
            mediaPlaybackRequiresUserGesture = true
            textZoom = 100 // games size their own text; a large system font would push the tiles off the screen
        }
        w.isLongClickable = false; w.setOnLongClickListener { true }; w.isHapticFeedbackEnabled = false
        w.webViewClient = object : WebViewClient() {
            override fun shouldInterceptRequest(v: WebView, r: WebResourceRequest): WebResourceResponse {
                val path = r.url.path.orEmpty().trimStart('/')
                val file = if (r.url.host == GAME_HOST) runCatching { if (path.startsWith("photos/")) photos.open(path.removePrefix("photos/")) else content.open(path) }.getOrNull() else null
                return if (file != null) WebResourceResponse(mimeOf(path), if (mimeOf(path).startsWith("text")) "utf-8" else null, file)
                else WebResourceResponse("text/plain", "utf-8", 404, "Not found", emptyMap(), "".byteInputStream())
            }
            override fun shouldOverrideUrlLoading(v: WebView, r: WebResourceRequest): Boolean {
                if (r.url.host == GAME_HOST && r.url.path != "/exit") return false
                if (r.url.path == "/exit") finish()
                return true
            }
            override fun onRenderProcessGone(v: WebView, d: RenderProcessGoneDetail): Boolean { finish(); return true }
        }
        box.addView(w, FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        ViewCompat.setOnApplyWindowInsetsListener(box) { b, i ->
            val s = i.getInsets(WindowInsetsCompat.Type.systemBars() or WindowInsetsCompat.Type.displayCutout())
            b.setPadding(s.left, s.top, s.right, s.bottom); WindowInsetsCompat.CONSUMED
        }
        setContentView(box)
        w.loadUrl("https://$GAME_HOST/$page")
    }

    override fun onPause() { web?.onPause(); super.onPause() }
    override fun onResume() { super.onResume(); web?.onResume() }
    override fun onDestroy() { web?.let { (it.parent as? ViewGroup)?.removeView(it); it.destroy() }; web = null; super.onDestroy() }
}

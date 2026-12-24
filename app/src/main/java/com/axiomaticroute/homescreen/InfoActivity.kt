package com.axiomaticroute.homescreen

import android.annotation.SuppressLint
import android.os.Bundle
import android.text.format.DateUtils
import android.webkit.CookieManager
import android.webkit.WebResourceRequest
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicText
import androidx.compose.foundation.text.TextAutoSize
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.lifecycle.lifecycleScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.text.SimpleDateFormat
import java.util.Locale

private val Ivory = Color(0xFFFFFDF4)

@Composable
fun Words(s: String, size: TextUnit = 18.sp, bold: Boolean = false, color: Color = Dark, modifier: Modifier = Modifier) =
    Text(s, modifier, color = color, fontFamily = Clear, fontWeight = if (bold) FontWeight.Bold else FontWeight.Normal, fontSize = size, lineHeight = size * 1.28f)

@Composable
private fun Card(onClick: (() -> Unit)? = null, color: Color = Ivory, content: @Composable ColumnScope.() -> Unit) = Column(
    Modifier.fillMaxWidth().clip(RoundedCornerShape(24.dp)).background(color).then(if (onClick != null) Modifier.clickable(role = Role.Button, onClick = onClick) else Modifier).padding(18.dp, 14.dp), content = content)

/** The weather and the news: two calm pages with a big Home button. No ads, and nothing to install. */
abstract class InfoActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge(SystemBarStyle.dark(0), SystemBarStyle.dark(0))
        setContent { Column(Modifier.fillMaxSize().background(Pine).safeDrawingPadding().padding(horizontal = 14.dp)) { Page() } }
    }

    @Composable abstract fun ColumnScope.Page()

    @Composable
    protected fun Top(title: String, back: String = "Home", onBack: () -> Unit = { finish() }) = Row(Modifier.fillMaxWidth().padding(top = 6.dp, bottom = 10.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.SpaceBetween) {
        Key(Modifier.size(118.dp, 60.dp), onBack) { Text(back, color = Dark, fontFamily = Round, fontWeight = FontWeight.ExtraBold, fontSize = 22.sp) }
        BasicText(title, Modifier.padding(start = 12.dp), maxLines = 1, style = TextStyle(color = Color.White, fontFamily = Round, fontWeight = FontWeight.ExtraBold), autoSize = TextAutoSize.StepBased(17.sp, 28.sp, 1.sp))
    }
}

class WeatherActivity : InfoActivity() {
    private val weather by lazy { Weather(applicationContext) }
    private var now by mutableStateOf<Forecast?>(null)
    private var alerts by mutableStateOf<List<Alert>>(emptyList())
    private var note by mutableStateOf("")

    override fun onStart() {
        super.onStart()
        show()
        lifecycleScope.launch {
            if (!weather.stale()) return@launch
            note = "Getting the latest…"
            val ok = withContext(Dispatchers.IO) { runCatching { weather.update() }.isSuccess }
            show()
            if (!ok) note = if (now == null) "The weather can’t be reached right now. Please try again in a little while." else "Couldn’t get the latest. " + note
        }
    }

    private fun show() {
        now = weather.last(12 * 3600_000L); alerts = weather.alerts()
        note = if (now == null) "" else "Updated " + DateUtils.getRelativeTimeSpanString(weather.fetched, System.currentTimeMillis(), DateUtils.MINUTE_IN_MILLIS).toString().lowercase().replace("0 minutes ago", "just now")
    }

    private fun clock(iso: String) = runCatching { SimpleDateFormat("h a", Locale.US).format(SimpleDateFormat("yyyy-MM-dd'T'HH:mm", Locale.US).parse(iso)!!) }.getOrDefault("")
    private fun weekday(iso: String) = runCatching { SimpleDateFormat("EEEE", Locale.US).format(SimpleDateFormat("yyyy-MM-dd", Locale.US).parse(iso)!!) }.getOrDefault("")

    @Composable
    override fun ColumnScope.Page() {
        Top("Weather")
        LazyColumn(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(12.dp), contentPadding = PaddingValues(bottom = 18.dp)) {
            items(alerts) { a ->
                var open by remember(a) { mutableStateOf(false) }
                Card({ open = !open }, if (a.severe) Color(0xFFFFD0C4) else Color(0xFFFFEFB5)) {
                    Words("⚠️ " + a.event, 24.sp, true); Words(a.headline)
                    if (open) { Words(a.text, modifier = Modifier.padding(top = 10.dp)); if (a.advice.isNotEmpty()) Words(a.advice, bold = true, modifier = Modifier.padding(top = 10.dp)) }
                    else Words("Tap to read more", bold = true, modifier = Modifier.padding(top = 4.dp))
                }
            }
            now?.let { f ->
                item { Card {
                    Words(weather.place?.name.orEmpty(), 22.sp, true)
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text(skyPicture(f.code, f.day), fontSize = 64.sp)
                        Text("${f.temp}°", color = Dark, fontFamily = Round, fontWeight = FontWeight.ExtraBold, fontSize = 76.sp, modifier = Modifier.padding(start = 14.dp))
                    }
                    Words(skyWords(f.code), 24.sp, true); Words("Feels like ${f.feels}°. Wind ${f.wind} mph.", 19.sp)
                } }
                item { Card {
                    Words("Next hours", 20.sp, true)
                    LazyRow(horizontalArrangement = Arrangement.spacedBy(20.dp), contentPadding = PaddingValues(top = 8.dp)) { items(f.hours.drop(1)) { h -> Column(horizontalAlignment = Alignment.CenterHorizontally) {
                        Words(clock(h.time), 17.sp); Text(skyPicture(h.code, h.day), fontSize = 32.sp); Words("${h.temp}°", 22.sp, true); Words(if (h.rain >= 10) "💧${h.rain}%" else " ", 16.sp)
                    } } }
                } }
                item { Card {
                    f.days.forEachIndexed { i, d -> Row(Modifier.fillMaxWidth().padding(vertical = 7.dp), verticalAlignment = Alignment.CenterVertically) {
                        Column(Modifier.weight(1f)) { Words(if (i == 0) "Today" else weekday(d.date), 20.sp, true); Words(skyWords(d.code) + if (d.rain >= 10) ", ${d.rain}% rain" else "", 16.sp) }
                        Text(skyPicture(d.code, true), fontSize = 32.sp)
                        Words("${d.high}°", 23.sp, true, modifier = Modifier.padding(start = 14.dp)); Words("${d.low}°", 23.sp, modifier = Modifier.padding(start = 10.dp))
                    } }
                } }
            }
            item { Words(note.ifEmpty { if (weather.place == null) "Family can choose a town in the settings on the home screen." else "" }, 18.sp, color = Color.White) }
            if (now != null) item { Words((if (weather.alertsKnown) "Alerts come from the National Weather Service. " else "Weather alerts can’t be checked right now. ") + "This page only checks while you are using it, so keep your phone’s emergency alerts on. Forecast by Open-Meteo.com.", 16.sp, color = Color.White) }
        }
    }
}

class NewsActivity : InfoActivity() {
    private val news by lazy { News(applicationContext) }
    private var stories by mutableStateOf<List<Story>?>(null)
    private var busy by mutableStateOf(true)
    private var reading by mutableStateOf<Story?>(null)

    override fun onCreate(savedInstanceState: Bundle?) { super.onCreate(savedInstanceState); load() }
    private fun load() { busy = true; lifecycleScope.launch { stories = withContext(Dispatchers.IO) { news.load() } ?: stories; busy = false } }

    @Composable
    override fun ColumnScope.Page() {
        val list = rememberLazyListState()
        val s = reading
        BackHandler(s != null) { reading = null }
        if (s != null) { Top(s.source, "Back") { reading = null }; Article(s.link, Modifier.weight(1f).fillMaxWidth().padding(bottom = 10.dp).clip(RoundedCornerShape(18.dp))); return }
        Top("News")
        LazyColumn(Modifier.weight(1f), list, verticalArrangement = Arrangement.spacedBy(12.dp), contentPadding = PaddingValues(bottom = 18.dp)) {
            val all = stories
            if (news.sources.isEmpty()) item { Words("Family can choose news pages in the settings on the home screen.", 20.sp, color = Color.White) }
            else if (all == null) item { if (busy) Words("Getting the news…", 20.sp, color = Color.White) else Card(::load) { Words("The news can’t be reached right now.", 20.sp, true); Words("Tap here to try again.") } }
            else items(all) { t -> Card({ reading = t }) {
                Words(t.title, 21.sp, true)
                if (t.summary.isNotEmpty() && t.summary != t.title) Words(t.summary, 17.sp, modifier = Modifier.padding(top = 4.dp))
                Words(t.source + if (t.time > 0) ", " + DateUtils.getRelativeTimeSpanString(t.time, System.currentTimeMillis(), DateUtils.MINUTE_IN_MILLIS).toString().lowercase(Locale.US) else "", 16.sp, color = Color(0xFF1C6B5D), modifier = Modifier.padding(top = 6.dp))
            } }
        }
    }

    /** The station's own page with scripts off, so there are no pop-ups, no videos starting by themselves and almost no ads. It cannot wander to other sites. */
    @SuppressLint("SetJavaScriptEnabled")
    @Composable
    private fun Article(url: String, modifier: Modifier) = AndroidView({ ctx -> WebView(ctx).apply {
        setBackgroundColor(android.graphics.Color.WHITE)
        settings.apply { javaScriptEnabled = false; domStorageEnabled = false; allowFileAccess = false; allowContentAccess = false; mediaPlaybackRequiresUserGesture = true; textZoom = 118; setGeolocationEnabled(false); setSupportMultipleWindows(false) }
        CookieManager.getInstance().setAcceptCookie(false)
        val home = android.net.Uri.parse(url).host.orEmpty().removePrefix("www.")
        webViewClient = object : WebViewClient() {
            override fun shouldOverrideUrlLoading(v: WebView, r: WebResourceRequest) = !(r.url.scheme == "https" && r.url.host.orEmpty().removePrefix("www.") == home)
            override fun onRenderProcessGone(v: WebView, d: android.webkit.RenderProcessGoneDetail): Boolean { reading = null; return true }
        }
        setDownloadListener { _, _, _, _, _ -> }
        loadUrl(url)
    } }, modifier, onRelease = { it.destroy() })
}

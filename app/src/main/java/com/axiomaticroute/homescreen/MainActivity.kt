package com.axiomaticroute.homescreen

import android.content.ActivityNotFoundException
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.graphics.BitmapFactory
import android.os.Bundle
import android.provider.MediaStore
import android.provider.Telephony
import android.telecom.TelecomManager
import android.text.format.DateFormat
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.SystemBarStyle
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicText
import androidx.compose.foundation.text.TextAutoSize
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.scale
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.PlatformTextStyle
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.LineHeightStyle
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.graphics.drawable.toBitmap
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.lifecycleScope
import androidx.lifecycle.repeatOnLifecycle
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.util.Calendar
import java.util.Date
import java.util.Locale

/** What the weather line under the clock shows. */
data class Sky(val now: Forecast?, val warning: String?)

/** A tile that can really be opened on this phone, with its picture. */
class Ready(val tile: Tile, val open: Intent, val icon: ImageBitmap?, val fresh: Boolean = false)

fun launchIntent(ctx: Context, t: Tile): Intent? {
    val pm = ctx.packageManager
    fun app(pkg: String?) = pkg?.let { pm.getLaunchIntentForPackage(it) }
    return when (t.kind) {
        Kind.APP -> app(t.pkg)
        Kind.GAME -> Intent(ctx, GameActivity::class.java).putExtra("page", t.page)
        Kind.PHONE -> app(ctx.getSystemService(TelecomManager::class.java)?.defaultDialerPackage) ?: Intent(Intent.ACTION_DIAL).takeIf { it.resolveActivity(pm) != null }
        Kind.MESSAGES -> app(Telephony.Sms.getDefaultSmsPackage(ctx))
        Kind.NEWS -> Intent(ctx, NewsActivity::class.java).takeIf { News(ctx).sources.isNotEmpty() } // shown once the family has chosen news pages
        Kind.SONGS -> Intent(ctx, SongsActivity::class.java).takeIf { Songs(ctx).folder != null } // shown once the family has chosen a folder of songs
        Kind.CAMERA -> Intent(MediaStore.INTENT_ACTION_STILL_IMAGE_CAMERA).let { i -> i.resolveActivity(pm)?.let { app(it.packageName) ?: i } }
    }
}

fun loadTiles(ctx: Context, content: Content): List<Ready> = content.layout().mapNotNull { t ->
    val i = launchIntent(ctx, t) ?: return@mapNotNull null
    val icon = runCatching {
        if (t.icon.isNotEmpty()) content.open(t.icon).use { BitmapFactory.decodeStream(it) }.asImageBitmap()
        else (i.component?.packageName ?: i.`package` ?: i.resolveActivity(ctx.packageManager)?.packageName)!!.let { ctx.packageManager.getApplicationIcon(it).toBitmap(192, 192).asImageBitmap() }
    }.getOrNull()
    if (t.kind == Kind.SONGS) Songs(ctx).let { s -> Ready(t.copy(label = s.name), i, icon, s.list().any { it.fresh }) } else Ready(t, i, icon)
}.let { all -> val gone = all.map { it.tile.replaces }.filter { it.isNotEmpty() }; all.filter { it.tile.label !in gone } }

fun sceneAt(hour: Int) = when (hour) {
    in 5..11 -> R.drawable.scene_meadow
    in 12..16 -> R.drawable.scene_seaside
    in 17..19 -> R.drawable.scene_lavender
    else -> R.drawable.scene_moonlit
}

class MainActivity : ComponentActivity() {
    private val content by lazy { Content(applicationContext) }
    private val weather by lazy { Weather(applicationContext) }
    private val songs by lazy { Songs(applicationContext) }
    private var fetching = false
    private var tiles by mutableStateOf<List<Ready>>(emptyList())
    private var sky by mutableStateOf<Sky?>(null)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge(SystemBarStyle.dark(0), SystemBarStyle.dark(0))
        setContent {
            BackHandler { /* this is the home screen: there is nowhere further back to go */ }
            Home(tiles, sky, ::open, { startActivity(Intent(this, WeatherActivity::class.java)) }) { startActivity(Intent(this, SettingsActivity::class.java)) }
        }
        lifecycleScope.launch { repeatOnLifecycle(Lifecycle.State.RESUMED) {
            while (true) {
                look()
                if (weather.place != null && weather.stale()) { withContext(Dispatchers.IO) { runCatching { weather.update() } }; look() }
                delay(5 * 60_000L)
            }
        } }
    }

    override fun onResume() {
        super.onResume()
        refresh()
        val since = System.currentTimeMillis() - content.lastCheck
        if (since !in 0..SIX_HOURS) lifecycleScope.launch {
            // No internet is normal; she keeps what she has and it tries again next time
            if (withContext(Dispatchers.IO) { runCatching { content.update() }.getOrDefault(false) }) refresh()
        }
        if (songs.folder != null && songs.stale(HALF_HOUR) && !fetching) lifecycleScope.launch {
            fetching = true
            withContext(Dispatchers.IO) { runCatching { songs.sync() } }
            fetching = false; refresh()
        }
    }

    private fun look() {
        val p = weather.place
        sky = if (p == null) null else Sky(weather.last(), weather.alerts().firstOrNull { it.severe }?.event)
    }

    private fun refresh() { lifecycleScope.launch { tiles = withContext(Dispatchers.IO) { loadTiles(this@MainActivity, content) } } }

    private fun open(r: Ready) = try {
        startActivity(r.open)
    } catch (e: ActivityNotFoundException) {
        Toast.makeText(this, "${r.tile.label} could not be opened", Toast.LENGTH_LONG).show(); refresh()
    }

    companion object { const val SIX_HOURS = 6 * 3600_000L; const val HALF_HOUR = 1800_000L }
}

/** The time now, updated by the system each minute and whenever the clock or time zone is changed. */
@Composable
fun now(): Date {
    val ctx = LocalContext.current
    var t by remember { mutableStateOf(Date()) }
    DisposableEffect(ctx) {
        val r = object : BroadcastReceiver() { override fun onReceive(c: Context, i: Intent) { t = Date() } }
        ctx.registerReceiver(r, IntentFilter(Intent.ACTION_TIME_TICK).apply { addAction(Intent.ACTION_TIME_CHANGED); addAction(Intent.ACTION_TIMEZONE_CHANGED) })
        t = Date()
        onDispose { ctx.unregisterReceiver(r) }
    }
    return t
}

@Composable
fun Home(tiles: List<Ready>, sky: Sky?, open: (Ready) -> Unit, weather: () -> Unit, settings: () -> Unit) {
    val ctx = LocalContext.current
    val t = now()
    Box(Modifier.fillMaxSize()) {
        Image(painterResource(sceneAt(Calendar.getInstance().apply { time = t }.get(Calendar.HOUR_OF_DAY))), null, Modifier.fillMaxSize(), contentScale = ContentScale.Crop)
        Column(Modifier.fillMaxSize().safeDrawingPadding().padding(horizontal = 14.dp)) {
            Box(Modifier.fillMaxWidth().padding(top = 4.dp, bottom = 12.dp)) {
                Column(
                    Modifier.fillMaxWidth().clip(RoundedCornerShape(28.dp)).background(Pine.copy(alpha = .86f)).padding(top = 8.dp, bottom = if (sky == null) 8.dp else 0.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                ) {
                    Text(DateFormat.getTimeFormat(ctx).format(t), color = Color.White, fontFamily = Round, fontWeight = FontWeight.ExtraBold, fontSize = 60.sp, lineHeight = 58.sp, maxLines = 1,
                        style = TextStyle(platformStyle = PlatformTextStyle(includeFontPadding = false), lineHeightStyle = LineHeightStyle(LineHeightStyle.Alignment.Center, LineHeightStyle.Trim.Both)))
                    Text(DateFormat.format(DateFormat.getBestDateTimePattern(Locale.getDefault(), "EEEEMMMMd"), t).toString(), color = Color.White, fontFamily = Clear, fontWeight = FontWeight.Bold, fontSize = 23.sp, lineHeight = 28.sp, textAlign = TextAlign.Center)
                    sky?.let { SkyLine(it, weather) }
                }
                Box(
                    Modifier.align(Alignment.TopEnd).size(52.dp).clip(CircleShape).clickable(role = Role.Button, onClick = settings).semantics { contentDescription = "Settings, for family" },
                    contentAlignment = Alignment.Center,
                ) { Image(painterResource(R.drawable.ic_gear), null, Modifier.size(24.dp), alpha = .75f) }
            }
            val rows = remember(tiles) { rows(tiles.map { it.tile }) }
            val by = remember(tiles) { tiles.associateBy { it.tile } }
            BoxWithConstraints(Modifier.weight(1f)) {
                val gap = 12.dp
                val h = if (rows.isEmpty()) 0.dp else ((maxHeight - gap * rows.size) / rows.size).coerceIn(84.dp, 190.dp)
                Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(gap)) {
                    for (row in rows) Row(Modifier.fillMaxWidth().height(h), horizontalArrangement = Arrangement.spacedBy(gap)) {
                        for (tile in row) by[tile]?.let { r -> Key(Modifier.weight(1f).fillMaxHeight(), { open(r) }) {
                            Face(r, row.size == 1, h < 124.dp)
                            if (r.fresh) Text("New", Modifier.align(Alignment.TopStart).padding(5.dp).clip(RoundedCornerShape(12.dp)).background(Color(0xFFC92F4B)).padding(horizontal = 9.dp), color = Color.White, fontFamily = Clear, fontWeight = FontWeight.Bold, fontSize = 14.sp)
                        } }
                    }
                }
            }
        }
    }
}

@Composable
private fun SkyLine(s: Sky, open: () -> Unit) = Row(
    Modifier.fillMaxWidth().background(if (s.warning != null) Color(0xFFFFD0C4) else Color.White.copy(alpha = .12f)).clickable(role = Role.Button, onClick = open).heightIn(min = 48.dp).padding(horizontal = 14.dp, vertical = 4.dp),
    verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp, Alignment.CenterHorizontally),
) {
    val f = s.now
    val ink = if (s.warning != null) Dark else Color.White
    Text(if (s.warning != null) "⚠️" else if (f != null) skyPicture(f.code, f.day) else "🌤️", fontSize = 26.sp)
    if (s.warning == null && f != null) Text("${f.temp}°", color = ink, fontFamily = Round, fontWeight = FontWeight.ExtraBold, fontSize = 29.sp)
    BasicText(s.warning ?: f?.let { skyWords(it.code) } ?: "Weather", maxLines = 1, style = TextStyle(color = ink, fontFamily = Clear, fontWeight = FontWeight.Bold), autoSize = TextAutoSize.StepBased(16.sp, 22.sp, 1.sp))
}

@Composable
private fun Face(r: Ready, wide: Boolean, low: Boolean) {
    val label = @Composable { size: Int ->
        BasicText(r.tile.label, maxLines = if (r.tile.kind == Kind.SONGS) 2 else 1, style = TextStyle(color = Dark, fontFamily = Round, fontWeight = FontWeight.ExtraBold, textAlign = TextAlign.Center), autoSize = TextAutoSize.StepBased(15.sp, size.sp, 1.sp))
    }
    if (wide) Row(Modifier.padding(horizontal = 20.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(20.dp)) {
        r.icon?.let { Image(it, null, Modifier.size(if (low) 60.dp else 78.dp)) }
        label(if (low) 32 else 36)
    } else if (low) Row(Modifier.fillMaxSize().padding(horizontal = 10.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp, Alignment.CenterHorizontally)) {
        r.icon?.let { Image(it, null, Modifier.size(48.dp)) }
        label(23)
    } else Column(Modifier.fillMaxSize().padding(8.dp), horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.Center) {
        r.icon?.let { Image(it, null, Modifier.weight(1f, fill = false).sizeIn(maxHeight = 92.dp).aspectRatio(1f).scale(if (r.tile.icon.isNotEmpty()) 1.3f else 1f)) } // game pictures have clear edges
        label(26)
    }
}

package com.axiomaticroute.homescreen

import android.content.ComponentName
import android.graphics.BitmapFactory
import android.media.AudioManager
import android.os.Bundle
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.lifecycleScope
import androidx.media3.common.Player
import androidx.media3.session.MediaController
import androidx.media3.session.SessionToken
import com.google.common.util.concurrent.ListenableFuture
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

private enum class Sign { PLAY, PAUSE, BACK, NEXT }

@Composable
private fun Mark(s: Sign, size: Dp, color: Color = Dark) = Canvas(Modifier.size(size)) {
    val w = this.size.width; val h = this.size.height
    fun tri(x0: Float, x1: Float) = drawPath(Path().apply { moveTo(x0, h * .1f); lineTo(x1, h * .5f); lineTo(x0, h * .9f); close() }, color)
    fun bar(x: Float) = drawRoundRect(color, Offset(x, h * .1f), Size(w * .2f, h * .8f), CornerRadius(w * .05f))
    when (s) { Sign.PLAY -> tri(w * .2f, w * .92f); Sign.PAUSE -> { bar(w * .2f); bar(w * .6f) }; Sign.NEXT -> { tri(w * .08f, w * .7f); bar(w * .72f) }; Sign.BACK -> { tri(w * .92f, w * .3f); bar(w * .08f) } }
}

/** Songs made for her: tap one, or one big button for all of them. */
class SongsActivity : InfoActivity() {
    private val songs by lazy { Songs(applicationContext) }
    private var list by mutableStateOf<List<Song>>(emptyList())
    private var title by mutableStateOf("")
    private var note by mutableStateOf("")
    private var player by mutableStateOf<Player?>(null)
    private var current by mutableStateOf<String?>(null)
    private var playing by mutableStateOf(false)
    private var connecting: ListenableFuture<MediaController>? = null

    override fun onCreate(savedInstanceState: Bundle?) { super.onCreate(savedInstanceState); volumeControlStream = AudioManager.STREAM_MUSIC; title = songs.name }

    override fun onStart() {
        super.onStart()
        val f = MediaController.Builder(this, SessionToken(this, ComponentName(this, SongService::class.java))).buildAsync(); connecting = f
        f.addListener({ runCatching { f.get() }.onSuccess { c ->
            if (connecting !== f) return@onSuccess
            player = c; see(c)
            c.addListener(object : Player.Listener { override fun onEvents(p: Player, e: Player.Events) { see(p); reload() } })
        } }, mainExecutor)
        lifecycleScope.launch {
            show()
            if (!songs.stale(60_000L)) return@launch
            if (list.isEmpty()) note = "Getting the songs…"
            val ok = withContext(Dispatchers.IO) { runCatching { songs.sync { _, _ -> reload() } }.isSuccess }
            show(); note = if (list.isNotEmpty()) "" else if (ok) "New songs will show up here by themselves." else "The songs can’t be reached right now. Please try again in a little while."
        }
    }

    override fun onStop() { connecting?.let { MediaController.releaseFuture(it) }; connecting = null; player = null; super.onStop() }

    private fun see(p: Player) { current = p.currentMediaItem?.mediaId; playing = p.playWhenReady && p.playbackState != Player.STATE_ENDED && p.playbackState != Player.STATE_IDLE }
    private suspend fun show() { list = withContext(Dispatchers.IO) { songs.list() }; title = songs.name }
    private fun reload() { lifecycleScope.launch { show() } }

    private fun play(at: Int) { player?.run { setMediaItems(list.map { SongService.item(it, title) }, at, 0); prepare(); play() } }
    private fun toggle() { player?.run { if (playing) pause() else { if (playbackState == Player.STATE_ENDED) seekTo(0, 0); prepare(); play() } } }

    @Composable
    private fun Cover(s: Song, size: Dp) {
        val pic by produceState<ImageBitmap?>(null, s.id, s.art) { value = withContext(Dispatchers.IO) { s.art?.let { runCatching { BitmapFactory.decodeFile(it.path).asImageBitmap() }.getOrNull() } } }
        Box(Modifier.size(size).clip(RoundedCornerShape(size / 5)).background(Pine), contentAlignment = Alignment.Center) {
            pic?.let { Image(it, null, Modifier.fillMaxSize(), contentScale = ContentScale.Crop) } ?: Text("♪", color = Sun, fontSize = (size.value * .55f).sp, fontWeight = FontWeight.Bold)
        }
    }

    @Composable
    override fun ColumnScope.Page() {
        Top(title)
        LazyColumn(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(12.dp), contentPadding = PaddingValues(bottom = 14.dp)) {
            if (list.size > 1) item { Key(Modifier.fillMaxWidth().height(78.dp), { play(0) }) { Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(14.dp)) {
                Mark(Sign.PLAY, 34.dp); Text("Play them all", color = Dark, fontFamily = Round, fontWeight = FontWeight.ExtraBold, fontSize = 28.sp)
            } } }
            if (note.isNotEmpty()) item { Words(note, 20.sp, color = Color.White) }
            items(list, { it.id }) { s ->
                val on = s.id == current
                Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(24.dp)).background(if (on) Color(0xFFFFE9A6) else Color(0xFFFFFDF4)).clickable(role = Role.Button) { if (on) toggle() else play(list.indexOf(s)) }.padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
                    Cover(s, 68.dp)
                    Column(Modifier.weight(1f).padding(horizontal = 14.dp)) {
                        Words(s.title, 22.sp, true)
                        if (on) Words(if (playing) "Playing now" else "Paused", 17.sp)
                        else if (s.fresh) Text("New", Modifier.padding(top = 4.dp).clip(RoundedCornerShape(12.dp)).background(Color(0xFFC92F4B)).padding(horizontal = 12.dp, vertical = 2.dp), color = Color.White, fontFamily = Clear, fontWeight = FontWeight.Bold, fontSize = 16.sp)
                    }
                    Mark(if (on && playing) Sign.PAUSE else Sign.PLAY, 30.dp)
                }
            }
        }
        val now = list.find { it.id == current }
        if (now != null) Bar(now)
    }

    @Composable
    private fun Bar(s: Song) = Column(Modifier.fillMaxWidth().padding(bottom = 10.dp).clip(RoundedCornerShape(28.dp)).background(Dark).padding(14.dp), horizontalAlignment = Alignment.CenterHorizontally) {
        var part by remember(s.id) { mutableFloatStateOf(0f) }
        LaunchedEffect(s.id, playing, player) { while (true) { player?.let { if (it.duration > 0) part = (it.currentPosition.toFloat() / it.duration).coerceIn(0f, 1f) }; if (!playing) break; delay(500) } }
        Text(s.title, color = Color.White, fontFamily = Round, fontWeight = FontWeight.ExtraBold, fontSize = 22.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
        Box(Modifier.padding(vertical = 10.dp).fillMaxWidth().height(8.dp).clip(RoundedCornerShape(4.dp)).background(Color.White.copy(alpha = .25f))) { Box(Modifier.fillMaxWidth(part).fillMaxHeight().background(Sun)) }
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(18.dp)) {
            Button("Song before", Sign.BACK, 76.dp) { player?.seekToPrevious() }
            Button(if (playing) "Pause" else "Play", if (playing) Sign.PAUSE else Sign.PLAY, 104.dp, ::toggle)
            Button("Next song", Sign.NEXT, 76.dp) { player?.seekToNext() }
        }
    }

    @Composable
    private fun Button(name: String, s: Sign, w: Dp, tap: () -> Unit) = Key(Modifier.size(w, 72.dp).semantics { contentDescription = name }, tap) { Mark(s, 36.dp) }
}

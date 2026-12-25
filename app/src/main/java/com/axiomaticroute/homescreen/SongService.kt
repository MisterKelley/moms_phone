package com.axiomaticroute.homescreen

import android.app.PendingIntent
import android.content.Intent
import android.net.Uri
import androidx.media3.common.AudioAttributes
import androidx.media3.common.C
import androidx.media3.common.MediaItem
import androidx.media3.common.MediaMetadata
import androidx.media3.common.Player
import androidx.media3.exoplayer.ExoPlayer
import androidx.media3.session.MediaSession
import androidx.media3.session.MediaSessionService
import com.google.common.util.concurrent.Futures
import com.google.common.util.concurrent.ListenableFuture
import kotlin.concurrent.thread

/** Keeps the music going with the screen off, with buttons on the lock screen. */
class SongService : MediaSessionService() {
    private var session: MediaSession? = null

    override fun onCreate() {
        super.onCreate()
        val songs = Songs(applicationContext)
        val player = ExoPlayer.Builder(this)
            .setAudioAttributes(AudioAttributes.Builder().setUsage(C.USAGE_MEDIA).setContentType(C.AUDIO_CONTENT_TYPE_MUSIC).build(), true) // stops for phone calls
            .setHandleAudioBecomingNoisy(true).setWakeMode(C.WAKE_MODE_LOCAL).build()
        player.addListener(object : Player.Listener {
            override fun onIsPlayingChanged(isPlaying: Boolean) { if (isPlaying) heard() }
            override fun onMediaItemTransition(item: MediaItem?, reason: Int) { if (player.isPlaying) heard() }
            override fun onPlayerError(error: androidx.media3.common.PlaybackException) { if (player.hasNextMediaItem()) { player.seekToNextMediaItem(); player.prepare(); player.play() } }
            private fun heard() { player.currentMediaItem?.mediaId?.let { id -> thread { songs.played(id) } } }
        })
        session = MediaSession.Builder(this, player)
            .setSessionActivity(PendingIntent.getActivity(this, 0, Intent(this, SongsActivity::class.java), PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT))
            .setCallback(object : MediaSession.Callback {
                // the page only names songs; the files are filled in here
                override fun onAddMediaItems(s: MediaSession, c: MediaSession.ControllerInfo, items: List<MediaItem>): ListenableFuture<List<MediaItem>> {
                    val by = songs.list().associateBy { it.id }
                    return Futures.immediateFuture(items.mapNotNull { i -> by[i.mediaId]?.let { item(it, songs.name) } })
                }
            }).build()
    }

    override fun onGetSession(controllerInfo: MediaSession.ControllerInfo) = session

    override fun onDestroy() { session?.run { player.release(); release() }; session = null; super.onDestroy() }

    companion object {
        fun item(s: Song, from: String): MediaItem = MediaItem.Builder().setMediaId(s.id).setUri(Uri.fromFile(s.file))
            .setMediaMetadata(MediaMetadata.Builder().setTitle(s.title).setArtist(s.album.ifEmpty { from }).setAlbumTitle(s.album.ifEmpty { null }).setArtworkUri(s.art?.let { Uri.fromFile(it) }).build()).build()
    }
}

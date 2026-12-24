package com.axiomaticroute.homescreen

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.media.MediaMetadataRetriever
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL

data class Remote(val id: String, val name: String)
data class Song(val id: String, val title: String, val file: File, val art: File?, val fresh: Boolean)

/** The id in a shared folder's link, or null when it is some other link. */
fun folderId(link: String): String? = Regex("drive\\.google\\.com/\\S*?(?:folders/|[?&]id=)([\\w-]{15,})").find(link)?.groupValues?.get(1)

/** Reads the plain list Google shows of a shared folder: its name and its music. */
fun parseFolder(html: String): Pair<String, List<Remote>> {
    require("flip-entries" in html) { "not a shared folder" }
    val name = plain(Regex("<title>(.*?)</title>", RegexOption.DOT_MATCHES_ALL).find(html)?.groupValues?.get(1).orEmpty())
    val files = html.split("<div class=\"flip-entry\"").drop(1).mapNotNull { e ->
        val id = Regex("/file/d/([\\w-]{15,})").find(e)?.groupValues?.get(1) ?: return@mapNotNull null
        val n = plain(Regex("flip-entry-title\">(.*?)</div>", RegexOption.DOT_MATCHES_ALL).find(e)?.groupValues?.get(1).orEmpty())
        Remote(id, n).takeIf { "audio/" in e || n.substringAfterLast('.').lowercase() in listOf("mp3", "m4a", "wav", "ogg", "flac", "aac") }
    }
    return name to files.distinctBy { it.id }
}

/** "My_new song (1).mp3" becomes "My new song". */
fun songTitle(name: String) = name.replace(Regex("\\.(mp3|m4a|wav|ogg|flac|aac)$", RegexOption.IGNORE_CASE), "").replace('_', ' ').replace(Regex("\\s*\\(\\d+\\)$"), "").replace(Regex("\\s+"), " ").trim().ifEmpty { "Song" }

/**
 * Songs from one shared Google Drive folder, kept on the phone so they play without internet.
 * The folder is chosen in Family settings and is known only to this phone.
 */
class Songs(private val ctx: Context) {
    private val prefs = ctx.getSharedPreferences("songs", Context.MODE_PRIVATE)
    private val dir = File(ctx.noBackupFilesDir, "songs") // too big for the phone's own backup, and easy to download again

    val folder: String? get() = prefs.getString("folder", null)
    val name: String get() = prefs.getString("name", "").orEmpty().ifEmpty { "My Songs" }
    fun stale(ms: Long) = System.currentTimeMillis() - prefs.getLong("checked", 0) !in 0..ms

    private fun index(): List<JSONObject> = runCatching { JSONArray(prefs.getString("list", "[]")).let { a -> (0 until a.length()).map { a.getJSONObject(it) } } }.getOrDefault(emptyList())
    private fun save(l: List<JSONObject>) { prefs.edit().putString("list", JSONArray(l).toString()).commit() }

    /** Newest arrivals first. */
    fun list(): List<Song> = index().mapNotNull { o ->
        val id = o.getString("id")
        Song(id, o.getString("title"), File(dir, id), File(dir, "$id.jpg").takeIf { it.exists() }, o.optBoolean("fresh")).takeIf { it.file.exists() }
    }

    fun played(id: String) = synchronized(lock) { save(index().map { if (it.getString("id") == id) JSONObject(it.toString()).put("fresh", false) else it }) }

    private fun look(id: String) = parseFolder(fetch("https://drive.google.com/embeddedfolderview?id=$id", 5_000_000).decodeToString())

    /** Checks the link and remembers it. Returns how many songs the folder has. Call off the main thread. */
    fun connect(link: String): Int {
        val id = requireNotNull(folderId(link)) { "not a folder link" }
        val (n, files) = look(id)
        prefs.edit().putString("folder", id).putString("name", n).remove("checked").commit()
        return files.size
    }

    /** For a saved copy: the songs themselves arrive at the next check. */
    fun remember(id: String) { if (id != folder) prefs.edit().putString("folder", id).remove("name").remove("checked").commit() }

    fun stop() = synchronized(lock) { prefs.edit().clear().commit(); dir.deleteRecursively() }

    /** Brings the phone in line with the folder. Returns true when anything changed; throws when the folder cannot be read. Call off the main thread. */
    fun sync(progress: (Int, Int) -> Unit = { _, _ -> }): Boolean = synchronized(lock) {
        val id = folder ?: return false
        val (n, files) = look(id)
        dir.mkdirs(); dir.listFiles()?.filter { it.name.endsWith(".part") }?.forEach { it.delete() }
        var changed = n != prefs.getString("name", null)
        prefs.edit().putString("name", n).commit()
        // An empty answer is more likely a hiccup than a wish to take every song away
        if (files.isEmpty()) { prefs.edit().putLong("checked", System.currentTimeMillis()).commit(); return changed }
        val names = files.associate { it.id to songTitle(it.name) }
        val before = index()
        val had = before.filter { File(dir, it.getString("id")).exists() && it.getString("id") in names }.map { JSONObject(it.toString()).put("title", names[it.getString("id")]) }
        if (had.map { it.toString() } != before.map { it.toString() }) { changed = true; save(had) }
        dir.listFiles()?.filter { it.name.removeSuffix(".jpg") !in names }?.forEach { it.delete() }
        val have = had.map { it.getString("id") }.toSet()
        val new = files.filter { it.id !in have }
        var failed: IOException? = null
        new.forEachIndexed { i, r ->
            progress(i + 1, new.size)
            try { download(r.id) } catch (e: IOException) { failed = e; return@forEachIndexed } // the rest still arrive; this one is tried again next time
            // new songs go on top, in the folder's order
            val l = index(); val at = l.count { o -> new.take(i).any { it.id == o.getString("id") } }
            save(l.take(at) + JSONObject().put("id", r.id).put("title", names[r.id]).put("fresh", true) + l.drop(at)); changed = true
        }
        failed?.let { throw it }
        prefs.edit().putLong("checked", System.currentTimeMillis()).commit()
        changed
    }

    private fun download(id: String) {
        val c = URL("https://drive.google.com/uc?export=download&id=$id").openConnection() as HttpURLConnection
        c.connectTimeout = 15_000; c.readTimeout = 30_000; c.setRequestProperty("User-Agent", "Mozilla/5.0 (Linux; Android) MomsPhone")
        val part = File(dir, "$id.part")
        try {
            if (c.responseCode != 200) throw IOException("server answered ${c.responseCode}")
            if (c.contentType.orEmpty().startsWith("text/")) throw IOException("a web page came instead of a song")
            val size = c.contentLengthLong
            if (size > MAX) throw IOException("song too large")
            var got = 0L
            c.inputStream.use { s -> part.outputStream().use { o ->
                val buf = ByteArray(65_536)
                while (true) { val n = s.read(buf); if (n < 0) break; o.write(buf, 0, n); got += n; if (got > MAX) throw IOException("song too large") }
            } }
            if (got == 0L || size >= 0 && got != size) throw IOException("song did not arrive whole")
            picture(part, File(dir, "$id.jpg"))
            if (!part.renameTo(File(dir, id))) throw IOException("could not save the song")
        } finally { c.disconnect(); part.delete() }
    }

    /** Keeps a small copy of the cover picture, when the song has one. */
    private fun picture(song: File, to: File) { runCatching {
        val r = MediaMetadataRetriever()
        try {
            r.setDataSource(song.path)
            val b = r.embeddedPicture ?: return
            val o = BitmapFactory.Options().apply { inJustDecodeBounds = true }; BitmapFactory.decodeByteArray(b, 0, b.size, o)
            var s = 1; while (minOf(o.outWidth, o.outHeight) / (s * 2) >= 400) s *= 2
            BitmapFactory.decodeByteArray(b, 0, b.size, BitmapFactory.Options().apply { inSampleSize = s })?.let { m -> to.outputStream().use { m.compress(Bitmap.CompressFormat.JPEG, 88, it) } }
        } finally { r.release() }
    } }

    companion object { private val lock = Any(); private const val MAX = 120_000_000L }
}

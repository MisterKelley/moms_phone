package com.axiomaticroute.homescreen

import android.content.Context
import org.json.JSONObject
import java.io.File
import java.io.FileNotFoundException
import java.io.IOException
import java.io.InputStream
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder
import java.security.MessageDigest

data class Manifest(val version: Int, val files: Map<String, String>)

fun parseManifest(json: String): Manifest {
    val o = JSONObject(json)
    val f = o.getJSONObject("files")
    val files = f.keys().asSequence().associateWith { f.getString(it) }
    require(files.keys.all(::safePath)) { "unsafe file name" }
    require("layout.json" in files && files.size <= 500) { "incomplete list" }
    return Manifest(o.getInt("version"), files)
}

fun sha256(b: ByteArray) = MessageDigest.getInstance("SHA-256").digest(b).joinToString("") { "%02x".format(it) }

/**
 * Tiles and games. A copy is built into the app; newer versions are downloaded to private storage.
 * A download is used only once every file has arrived and matches its checksum, so a dropped connection changes nothing.
 */
class Content(private val ctx: Context) {
    private val root = File(ctx.filesDir, "content")
    private val prefs = ctx.getSharedPreferences("content", Context.MODE_PRIVATE)
    private val builtIn by lazy { parseManifest(ctx.assets.open("manifest.json").use { it.readBytes().decodeToString() }) }

    private fun downloaded(): File? = prefs.getInt("version", 0).takeIf { it > builtIn.version }?.let { File(root, "$it") }?.takeIf { File(it, "manifest.json").exists() }
    val version: Int get() = downloaded()?.name?.toInt() ?: builtIn.version

    fun open(path: String): InputStream {
        if (!safePath(path)) throw FileNotFoundException(path)
        val d = downloaded() ?: return ctx.assets.open(path)
        return File(d, path).inputStream()
    }

    fun layout(): List<Tile> = try {
        parseLayout(open("layout.json").use { it.readBytes().decodeToString() })
    } catch (e: Exception) {
        parseLayout(ctx.assets.open("layout.json").use { it.readBytes().decodeToString() })
    }

    val lastCheck: Long get() = prefs.getLong("checked", 0)

    /** Call off the main thread. Returns true when something new is ready; throws when it cannot be fetched. */
    @Synchronized fun update(base: String = BuildConfig.CONTENT_URL): Boolean {
        val raw = fetch(base + "manifest.json", 200_000)
        val new = parseManifest(raw.decodeToString())
        prefs.edit().putLong("checked", System.currentTimeMillis()).apply()
        val current = version
        if (new.version <= current) return false
        val tmp = File(root, "tmp").apply { deleteRecursively(); mkdirs() }
        for ((path, sum) in new.files) {
            val have = runCatching { open(path).use { it.readBytes() } }.getOrNull()?.takeIf { sha256(it) == sum }
            val bytes = have ?: fetch(base + path.split('/').joinToString("/") { URLEncoder.encode(it, "UTF-8").replace("+", "%20") }, 20_000_000)
            if (sha256(bytes) != sum) throw IOException("$path did not arrive intact")
            File(tmp, path).apply { parentFile!!.mkdirs() }.writeBytes(bytes)
        }
        parseLayout(File(tmp, "layout.json").readText())
        File(tmp, "manifest.json").writeBytes(raw)
        val dest = File(root, "${new.version}").apply { deleteRecursively() }
        if (!tmp.renameTo(dest)) throw IOException("could not save the update")
        prefs.edit().putInt("version", new.version).commit()
        // keep the previous version: a game may still be open from it
        root.listFiles()?.filter { it != dest && it.name != "$current" }?.forEach { it.deleteRecursively() }
        return true
    }

    /** Phones drop connections now and then, so a failed download gets two more tries. */
    private fun fetch(url: String, max: Int): ByteArray {
        for (wait in listOf(1_000L, 3_000L)) try { return fetchOnce(url, max) } catch (e: IOException) { Thread.sleep(wait) }
        return fetchOnce(url, max)
    }

    private fun fetchOnce(url: String, max: Int): ByteArray {
        val c = URL(url).openConnection() as HttpURLConnection
        c.connectTimeout = 15_000; c.readTimeout = 20_000; c.useCaches = false
        try {
            if (c.responseCode != 200) throw IOException("server answered ${c.responseCode}")
            val out = java.io.ByteArrayOutputStream()
            c.inputStream.use { s ->
                val buf = ByteArray(16_384)
                while (true) { val n = s.read(buf); if (n < 0) break; out.write(buf, 0, n); if (out.size() > max) throw IOException("file too large") }
            }
            return out.toByteArray()
        } finally { c.disconnect() }
    }
}

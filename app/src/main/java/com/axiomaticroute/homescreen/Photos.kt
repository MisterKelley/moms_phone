package com.axiomaticroute.homescreen

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Canvas
import android.graphics.ImageDecoder
import android.graphics.Matrix
import android.graphics.Paint
import android.graphics.PointF
import android.graphics.Rect
import android.media.ExifInterface
import android.media.FaceDetector
import android.net.Uri
import android.os.Build
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.io.IOException
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt

/** Part of a picture, in its own pixels. */
data class Box(val x: Float, val y: Float, val w: Float, val h: Float)

/** The largest part of a w by h picture with the given shape (width / height), centered on [faces], or a little above the middle when there are none. */
fun cropFor(w: Int, h: Int, shape: Float, faces: Box?): Box {
    val cw = min(w.toFloat(), h * shape); val ch = cw / shape
    val cx = faces?.let { it.x + it.w / 2 } ?: (w / 2f)
    val cy = faces?.let { it.y + it.h / 2 } ?: (h * .45f)
    return Box((cx - cw / 2).coerceIn(0f, w - cw), (cy - ch / 2).coerceIn(0f, h - ch), cw, ch)
}

/** A square for a small card: close enough to see the faces, but never closer than a third of the photo. */
fun squareFor(w: Int, h: Int, faces: Box?): Box {
    val all = min(w, h).toFloat()
    val side = if (faces == null) all else (max(faces.w, faces.h) * 1.7f).coerceIn(all / 3, all)
    val c = cropFor(w, h, 1f, faces)
    if (side == all) return c
    return Box((faces!!.x + faces.w / 2 - side / 2).coerceIn(0f, w - side), (faces.y + faces.h / 2 - side / 2).coerceIn(0f, h - side), side, side)
}

/**
 * Family photos for the games. Copies are kept in this app's private storage, which other apps, the phone's backup and the update server never see.
 * Games ask for them at /photos/ and have no way to send anything anywhere.
 */
class Photos(private val ctx: Context) {
    private val dir = File(ctx.noBackupFilesDir, "photos")
    private val name = Regex("photo-[0-9]+-[0-9]+")

    data class Photo(val id: String, val wide: Boolean, val small: File)

    /** Newest first. */
    fun list(): List<Photo> = dir.listFiles().orEmpty().map { it.name }.filter { it.endsWith("-face.jpg") }.map { it.removeSuffix("-face.jpg") }.mapNotNull { n ->
        val wide = File(dir, "$n-wide.jpg").exists()
        Photo(n, wide, File(dir, "$n-face.jpg")).takeIf { name.matches(n) && (wide || File(dir, "$n-tall.jpg").exists()) }
    }.sortedWith(compareByDescending<Photo> { it.id.split('-')[1].toLong() }.thenBy { it.id.split('-')[2].toInt() })

    /** What the games ask for: the list, a photo, or the close-up of its faces. */
    fun open(path: String): java.io.InputStream? {
        if (path == "list.js") return ("window.PHOTOS=" + JSONArray(list().map { JSONObject().put("id", it.id).put("wide", it.wide) }) + ";").byteInputStream()
        val n = path.removeSuffix(".jpg"); if (n == path || !name.matches(n.removeSuffix("-face"))) return null
        return (if (n.endsWith("-face")) listOf(n) else listOf("$n-tall", "$n-wide")).map { File(dir, "$it.jpg") }.firstOrNull { it.exists() }?.inputStream()
    }

    fun remove(id: String) { if (name.matches(id)) for (k in listOf("tall", "wide", "face")) File(dir, "$id-$k.jpg").delete() }

    /** Copies the chosen photos. Returns how many could be used. Call off the main thread. */
    fun add(uris: List<Uri>, progress: (Int) -> Unit): Int {
        dir.mkdirs(); val now = System.currentTimeMillis()
        return uris.withIndex().count { (i, u) -> progress(i + 1); runCatching { keep(load(u), "photo-$now-$i") }.isSuccess }
    }

    private fun keep(b: Bitmap, id: String) {
        val faces = faces(b); val wide = b.width > b.height * 1.08f
        try {
            write(b, cropFor(b.width, b.height, if (wide) 4 / 3f else 3 / 4f, faces), if (wide) 1200 else 900, if (wide) 900 else 1200, File(dir, "$id-${if (wide) "wide" else "tall"}.jpg"))
            write(b, squareFor(b.width, b.height, faces), 480, 480, File(dir, "$id-face.jpg")) // last: a photo counts once this is there
        } catch (e: Exception) { remove(id); throw e }
    }

    private fun write(b: Bitmap, from: Box, w: Int, h: Int, to: File) {
        val out = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888)
        val r = Rect(from.x.roundToInt(), from.y.roundToInt(), (from.x + from.w).roundToInt(), (from.y + from.h).roundToInt())
        Canvas(out).apply { drawColor(android.graphics.Color.WHITE); drawBitmap(b, r, Rect(0, 0, w, h), Paint(Paint.FILTER_BITMAP_FLAG)) }
        val part = File(dir, to.name + ".part")
        part.outputStream().use { if (!out.compress(Bitmap.CompressFormat.JPEG, 88, it)) throw IOException("could not save the photo") }
        if (!part.renameTo(to)) throw IOException("could not save the photo")
    }

    /** The photo the right way up, at most about 2000 pixels on its long side. */
    private fun load(u: Uri): Bitmap {
        if (Build.VERSION.SDK_INT >= 28) return ImageDecoder.decodeBitmap(ImageDecoder.createSource(ctx.contentResolver, u)) { d, info, _ ->
            val k = 2000f / max(info.size.width, info.size.height)
            if (k < 1) d.setTargetSize(max(1, (info.size.width * k).roundToInt()), max(1, (info.size.height * k).roundToInt()))
            d.allocator = ImageDecoder.ALLOCATOR_SOFTWARE
        }
        fun <T> read(f: (java.io.InputStream) -> T): T = ctx.contentResolver.openInputStream(u)!!.use(f)
        val o = BitmapFactory.Options().apply { inJustDecodeBounds = true }; read { BitmapFactory.decodeStream(it, null, o) }
        var s = 1; while (max(o.outWidth, o.outHeight) / (s * 2) >= 1600) s *= 2
        val b = read { BitmapFactory.decodeStream(it, null, BitmapFactory.Options().apply { inSampleSize = s }) } ?: throw IOException("not a photo")
        val turn = when (read { ExifInterface(it) }.getAttributeInt(ExifInterface.TAG_ORIENTATION, 1)) { 3 -> 180f; 6 -> 90f; 8 -> 270f; else -> 0f }
        return if (turn == 0f) b else Bitmap.createBitmap(b, 0, 0, b.width, b.height, Matrix().apply { postRotate(turn) }, true)
    }

    /** Where the faces are, all together, found by the phone itself. Null when none are clear. */
    private fun faces(b: Bitmap): Box? = runCatching {
        val k = min(1f, 800f / max(b.width, b.height)); val w = (b.width * k).toInt() / 2 * 2; val h = (b.height * k).toInt() // the finder wants an even width
        val small = Bitmap.createBitmap(w, h, Bitmap.Config.RGB_565).also { Canvas(it).drawBitmap(b, null, Rect(0, 0, w, h), Paint(Paint.FILTER_BITMAP_FLAG)) }
        val found = arrayOfNulls<FaceDetector.Face>(12); FaceDetector(w, h, found.size).findFaces(small, found)
        val good = found.filterNotNull().filter { it.confidence() > .45f }.map { f -> val p = PointF(); f.getMidPoint(p); val e = f.eyesDistance(); Box(p.x - e * 1.3f, p.y - e * 1.4f, e * 2.6f, e * 3.4f) }
        if (good.isEmpty()) return null
        val x = good.minOf { it.x }; val y = good.minOf { it.y }
        Box(x / k, y / k, (good.maxOf { it.x + it.w } - x) / k, (good.maxOf { it.y + it.h } - y) / k)
    }.getOrNull()
}

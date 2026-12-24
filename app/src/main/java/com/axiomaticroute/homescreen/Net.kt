package com.axiomaticroute.homescreen

import java.io.ByteArrayOutputStream
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL

/** Fetches a small file. Says only "MomsPhone" about itself, and sends no cookies. */
fun fetch(url: String, max: Int): ByteArray {
    for (wait in listOf(1_000L, 3_000L)) try { return fetchOnce(url, max) } catch (e: IOException) { Thread.sleep(wait) }
    return fetchOnce(url, max) // phones drop connections now and then, so it gets three tries
}

private fun fetchOnce(url: String, max: Int): ByteArray {
    val c = URL(url).openConnection() as HttpURLConnection
    c.connectTimeout = 15_000; c.readTimeout = 20_000; c.useCaches = false
    c.setRequestProperty("User-Agent", "Mozilla/5.0 (Linux; Android) MomsPhone")
    try {
        if (c.responseCode != 200) throw IOException("server answered ${c.responseCode}")
        val out = ByteArrayOutputStream()
        c.inputStream.use { s ->
            val buf = ByteArray(16_384)
            while (true) { val n = s.read(buf); if (n < 0) break; out.write(buf, 0, n); if (out.size() > max) throw IOException("file too large") }
        }
        return out.toByteArray()
    } finally { c.disconnect() }
}

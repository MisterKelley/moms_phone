package com.axiomaticroute.homescreen

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject
import org.w3c.dom.Element
import org.w3c.dom.Node
import java.net.URI
import java.text.SimpleDateFormat
import java.util.Locale
import javax.xml.parsers.DocumentBuilderFactory

data class Source(val name: String, val url: String)
data class Story(val title: String, val link: String, val summary: String, val time: Long, val source: String)

/** Turns feed text into plain words: no tags, no codes. */
fun plain(s: String): String = s.replace(Regex("(?s)<(script|style).*?</\\1>"), " ").replace(Regex("<[^>]*>"), " ")
    .replace(Regex("&#(x?)([0-9a-fA-F]{1,6});")) { m -> runCatching { String(Character.toChars(m.groupValues[2].toInt(if (m.groupValues[1].isEmpty()) 10 else 16))) }.getOrDefault("") }
    .replace("&nbsp;", " ").replace("&quot;", "\"").replace("&apos;", "'").replace("&rsquo;", "’").replace("&lsquo;", "‘").replace("&ldquo;", "“").replace("&rdquo;", "”").replace("&hellip;", "…").replace("&ndash;", "–").replace("&mdash;", "—").replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")
    .replace(Regex("\\s+"), " ").trim()

private fun Element.kids(name: String): List<Element> = (0 until childNodes.length).map { childNodes.item(it) }.filter { it.nodeType == Node.ELEMENT_NODE && it.nodeName.equals(name, true) }.map { it as Element }
private fun Element.text(name: String) = kids(name).firstOrNull()?.textContent?.trim().orEmpty()

fun feedTime(s: String): Long = listOf("EEE, dd MMM yyyy HH:mm:ss Z", "EEE, dd MMM yyyy HH:mm:ss zzz", "EEE, dd MMM yyyy HH:mm Z", "yyyy-MM-dd'T'HH:mm:ssXXX", "yyyy-MM-dd'T'HH:mm:ss.SSSXXX")
    .firstNotNullOfOrNull { f -> runCatching { SimpleDateFormat(f, Locale.US).parse(s.trim())?.time }.getOrNull() } ?: 0L

/** Reads an RSS or Atom feed: its name and its stories. Only https stories are kept. */
fun parseFeed(bytes: ByteArray): Pair<String, List<Story>> {
    require(!bytes.decodeToString(0, minOf(bytes.size, 2000)).contains("<!DOCTYPE", true)) { "not a feed" } // web pages, and tricks with entities
    val root = DocumentBuilderFactory.newInstance().newDocumentBuilder().parse(bytes.inputStream()).documentElement
    val head = root.kids("channel").firstOrNull() ?: root
    val name = plain(head.text("title"))
    val stories = (head.kids("item") + root.kids("item") + root.kids("entry")).distinct().mapNotNull { e ->
        val link = e.text("link").ifEmpty { e.kids("link").firstOrNull { it.getAttribute("rel").ifEmpty { "alternate" } == "alternate" }?.getAttribute("href").orEmpty() }.trim()
        val title = plain(e.text("title"))
        if (title.isEmpty() || !link.startsWith("https://")) null
        else Story(title, link, plain(e.text("description").ifEmpty { e.text("summary") }).let { if (it.length > 180) it.take(180).substringBeforeLast(' ') + "…" else it },
            feedTime(e.text("pubDate").ifEmpty { e.text("published").ifEmpty { e.text("updated") } }), name)
    }
    require(root.nodeName.lowercase() in listOf("rss", "feed", "rdf:rdf")) { "not a feed" }
    return name to stories
}

/** The feed a web page says it has. */
fun feedIn(html: String, page: String): String? = Regex("<link\\b[^>]*>", RegexOption.IGNORE_CASE).findAll(html).map { it.value }
    .firstOrNull { it.contains(Regex("application/(rss|atom)\\+xml")) }
    ?.let { Regex("href=[\"']([^\"']+)").find(it)?.groupValues?.get(1) }?.let { runCatching { URI(page).resolve(plain(it)).toString() }.getOrNull() }

/** Newest first, the same story only once, and nothing older than two weeks unless there is little else. The newest three from [first], the closest to home, go on top. */
fun mix(all: List<Story>, now: Long, first: List<Story> = emptyList()): List<Story> {
    val s = all.distinctBy { it.link.substringBefore('?') }.distinctBy { it.title.lowercase() }.sortedByDescending { it.time }
    val recent = s.filter { it.time > now - 14 * 86_400_000L }.ifEmpty { s }
    val near = first.map { it.link }.toSet()
    val top = recent.filter { it.link in near }.take(3)
    return (top + (recent - top.toSet())).take(60)
}

/** News pages the family chose. The list stays on this phone. */
class News(ctx: Context) {
    private val prefs = ctx.getSharedPreferences("news", Context.MODE_PRIVATE)
    var sources: List<Source>
        get() = runCatching { JSONArray(prefs.getString("sources", "[]")).let { a -> (0 until a.length()).map { a.getJSONObject(it) }.map { Source(it.getString("name"), it.getString("url")) } } }.getOrDefault(emptyList())
        set(v) { prefs.edit().putString("sources", JSONArray(v.map { JSONObject().put("name", it.name).put("url", it.url) }).toString()).apply() }

    /** Takes the address of a feed or of a web page that has one. */
    fun find(address: String): Source {
        var url = address.trim().let { if (it.startsWith("http://")) "https://" + it.drop(7) else if (it.startsWith("https://")) it else "https://$it" }
        var bytes = fetch(url, 3_000_000)
        val got = runCatching { parseFeed(bytes) }.getOrNull() ?: run {
            url = feedIn(bytes.decodeToString(), url)?.takeIf { it.startsWith("https://") } ?: throw IllegalArgumentException("no feed")
            bytes = fetch(url, 3_000_000); parseFeed(bytes)
        }
        require(got.second.isNotEmpty()) { "empty feed" }
        return Source(URI(url).host.removePrefix("www."), url) // feeds often call themselves just "Local"; the site's name is the station's
    }

    /** Whatever could be fetched; null when nothing could. */
    fun load(): List<Story>? {
        val got = sources.map { s -> runCatching { parseFeed(fetch(s.url, 3_000_000)).second.map { it.copy(source = s.name) } }.getOrNull() }
        return if (got.all { it == null }) null else mix(got.filterNotNull().flatten(), System.currentTimeMillis(), got.first().orEmpty())
    }
}

package com.axiomaticroute.homescreen

import org.junit.Assert.*
import org.junit.Test
import java.io.File

class LogicTest {
    private val content = File("../content")

    @Test fun shippedLayoutPutsLogosFirstAndWide() {
        val t = parseLayout(File(content, "layout.json").readText())
        assertEquals("com.logos.androidlogos", t[0].pkg); assertTrue(t[0].wide)
        assertEquals(listOf(1, 1, 2, 2, 2, 2, 1), rows(t).map { it.size })
    }
    @Test fun shippedManifestMatchesFiles() {
        val m = parseManifest(File(content, "manifest.json").readText())
        m.files.forEach { (p, sum) -> assertEquals("run tools/make_manifest.py: $p", sum, sha256(File(content, p).readBytes())) }
        parseLayout(File(content, "layout.json").readText()).filter { it.kind == Kind.GAME }.forEach { assertTrue(it.page.substringBefore('#') in m.files && it.icon in m.files) }
    }
    @Test fun unknownAndBrokenTilesAreSkipped() {
        val t = parseLayout("""{"tiles":[{"type":"hologram","label":"X"},{"type":"app","label":"No package"},{"type":"game","label":"Bad","page":"../x.html"},7,{"type":"phone","label":"Phone"}]}""")
        assertEquals(listOf(Kind.PHONE), t.map { it.kind })
    }
    @Test(expected = IllegalArgumentException::class) fun emptyLayoutIsRefused() { parseLayout("""{"tiles":[]}""") }
    @Test fun oddTileGetsItsOwnRow() {
        val a = Tile(Kind.PHONE, "a"); val w = Tile(Kind.APP, "w", "p", wide = true)
        assertEquals(listOf(listOf(a), listOf(w), listOf(a, a), listOf(a)), rows(listOf(a, w, a, a, a)))
    }
    @Test fun pathsCannotEscape() {
        listOf("../a", "/a", "a//b", "a/../b", ".hidden", "a\\b", "").forEach { assertFalse(it, safePath(it)) }
        assertTrue(safePath("games/garden-tiles/fonts/baloo-2.woff2"))
    }
    @Test(expected = IllegalArgumentException::class) fun manifestWithEscapingPathIsRefused() { parseManifest("""{"version":2,"files":{"layout.json":"x","../evil":"y"}}""") }
    @Test fun pinHashDependsOnPinAndSalt() {
        assertEquals(pinHash("1234", "s"), pinHash("1234", "s"))
        assertNotEquals(pinHash("1234", "s"), pinHash("1235", "s")); assertNotEquals(pinHash("1234", "s"), pinHash("1234", "t"))
    }
    @Test fun waitGrowsThenStops() { assertEquals(listOf(0L, 30_000L, 60_000L, 900_000L, 900_000L), listOf(4, 5, 6, 10, 99).map(::waitAfter)) }

    @Test fun weatherIsRead() {
        val f = parseForecast("""{"current":{"temperature_2m":71.6,"apparent_temperature":70.4,"weather_code":3,"wind_speed_10m":5.5,"is_day":0},"hourly":{"time":["2026-01-01T13:00"],"temperature_2m":[70.2],"precipitation_probability":[null],"weather_code":[61],"is_day":[1]},"daily":{"time":["2026-01-01"],"weather_code":[95],"temperature_2m_max":[75.5],"temperature_2m_min":[-0.4],"precipitation_probability_max":[80]}}""")
        assertEquals(72, f.temp); assertFalse(f.day); assertEquals(Hour("2026-01-01T13:00", 70, 0, 61, true), f.hours[0]); assertEquals(Day("2026-01-01", 76, 0, 80, 95), f.days[0])
    }
    @Test(expected = Exception::class) fun missingTemperatureIsNeverShownAsZero() { parseForecast("""{"current":{"weather_code":3,"wind_speed_10m":5},"hourly":{"time":[]},"daily":{"time":[]}}""") }
    @Test fun everyWeatherCodeHasWordsAndAPicture() { listOf(0, 1, 2, 3, 45, 48, 51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 71, 73, 75, 77, 80, 81, 82, 85, 86, 95, 96, 99).forEach { assertTrue("$it", skyWords(it).isNotEmpty() && skyPicture(it, true) != "🌡️") } }
    @Test fun alertsPutTheSeriousOneFirstAndSkipTests() {
        val a = parseAlerts("""{"features":[{"properties":{"status":"Actual","event":"Wind Advisory","severity":"Moderate","headline":"h","description":"a\nb","instruction":null}},{"properties":{"status":"Test","event":"Drill","severity":"Extreme"}},{"properties":{"status":"Actual","event":"Tornado Warning","severity":"Extreme","headline":"t","description":"d","instruction":"Go now"}}]}""")
        assertEquals(listOf("Tornado Warning", "Wind Advisory"), a.map { it.event }); assertEquals("a b", a[1].text); assertEquals("", a[1].advice)
    }
    @Test fun feedIsRead() {
        val (name, s) = parseFeed("""<?xml version="1.0"?><rss version="2.0"><channel><title>Example News</title>
            <item><title><![CDATA[Fair &amp; parade]]></title><link>https://example.com/a?x=1</link><description>&lt;p&gt;Big &#8217;day&#8217;&lt;/p&gt;</description><pubDate>Wed, 23 Dec 2026 12:00:00 GMT</pubDate></item>
            <item><title>Not safe</title><link>http://example.com/b</link></item></channel></rss>""".toByteArray())
        assertEquals("Example News", name); assertEquals(1, s.size); assertEquals("Fair & parade", s[0].title); assertEquals("Big ’day’", s[0].summary); assertEquals(1798027200000L, s[0].time)
    }
    @Test fun atomFeedIsRead() { assertEquals("https://example.com/x", parseFeed("""<feed><title>A</title><entry><title>T</title><link rel="alternate" href="https://example.com/x"/><updated>2026-12-23T12:00:00Z</updated></entry></feed>""".toByteArray()).second[0].link) }
    @Test fun webPageIsNotAFeed() { assertTrue(runCatching { parseFeed("<!DOCTYPE html><html></html>".toByteArray()) }.isFailure); assertTrue(runCatching { parseFeed("<html></html>".toByteArray()) }.isFailure) }
    @Test fun feedAddressIsFoundInAPage() { assertEquals("https://example.com/n.rss", feedIn("""<head><link rel="stylesheet" href="a.css"><link type="application/rss+xml" rel="alternate" href="/n.rss"></head>""", "https://example.com/news")) }
    @Test fun storiesAreNewestFirstOnceAndRecent() {
        val now = 100 * 86_400_000L; fun s(t: String, d: Int) = Story(t, "https://e.com/$t", "", now - d * 86_400_000L, "")
        assertEquals(listOf("b", "a"), mix(listOf(s("a", 2), s("b", 1), s("a", 2), s("old", 40)), now).map { it.title }); assertEquals(1, mix(listOf(s("old", 40)), now).size)
    }
    @Test fun closestNewsGoesOnTop() {
        val s = (1..6).map { Story("s$it", "https://e.com/$it", "", it * 1000L, "") }
        assertEquals(listOf("s4", "s3", "s2", "s6", "s5", "s1"), mix(s, 10_000L, s.take(4)).map { it.title })
    }
    @Test fun savedCopyComesBackTheSame() {
        val s = Saved(mapOf("solitaire-1" to "{\"n\":3,\"q\":\"it’s\"}"), Place("Town", "Area", 1.5, -2.25).json(), listOf(Source("N", "https://e.com/f")), "abc")
        assertEquals(s, Saved.of(s.json())); assertEquals(Place("Town", "Area", 1.5, -2.25), Place.of(s.town)); assertTrue(runCatching { Saved.of("{}") }.isFailure)
    }

    private fun entry(id: String, name: String, type: String, kind: String = "file/d") = """<div class="flip-entry" id="entry-$id" tabindex="0"><a href="https://drive.google.com/$kind/$id/view?usp=drive_web"><img src="https://x/type/$type"/><div class="flip-entry-title">$name</div></a></div>"""
    @Test fun songFolderIsRead() {
        val a = "a".repeat(33); val b = "b".repeat(33); val c = "c".repeat(33); val d = "d".repeat(33)
        val (n, f) = parseFolder("<html><title>Mom&#39;s songs</title><div class=\"flip-entries\">" + entry(a, "He_Lives &amp; more (1).mp3", "audio/mpeg") + entry(b, "photo.jpg", "image/jpeg") + entry(c, "Old", "x", "drive/folders") + entry(d, "Tune.WAV", "other") + "</div>")
        assertEquals("Mom's songs", n); assertEquals(listOf(a, d), f.map { it.id }); assertEquals(listOf("He Lives & more", "Tune"), f.map { songTitle(it.name) })
        assertTrue(runCatching { parseFolder("<html>Sign in</html>") }.isFailure)
    }
    @Test fun foldersInsideAreAlbums() {
        val a = "a".repeat(33); val b = "b".repeat(33); val c = "c".repeat(33)
        val html = "<div class=\"flip-entries\">" + entry(a, "Christmas &amp; more", "folder", "drive/folders") + entry(b, "Loose.mp3", "audio/mpeg") + entry(c, "Hymns", "folder", "drive/u/0/folders")
        assertEquals(listOf(a to "Christmas & more", c to "Hymns"), parseAlbums(html).map { it.id to it.name }); assertEquals(listOf(b), parseFolder(html).second.map { it.id })
        val r = inAlbum("Hymns", listOf("10 - Ten.mp3", "2 - Two.mp3", "01 One.m4a", "3.Three.mp3").mapIndexed { i, n -> Remote("$i", n) })
        assertEquals(listOf("One", "Two", "Three", "Ten"), r.map { it.title }); assertEquals(listOf(1, 2, 3, 4), r.map { it.place }); assertTrue(r.all { it.album == "Hymns" })
        assertEquals(listOf("99 Balloons", "7 Days", "2026"), listOf("99 Balloons.mp3", "7 Days.mp3", "2026.mp3").map(::trackTitle)); assertEquals("1. First", Remote("x", "1. First.mp3").title)
    }
    @Test fun albumsKeepTheirOrder() {
        fun s(id: String, album: String, place: Int) = Song(id, id, java.io.File(id), null, false, album, place)
        assertEquals(listOf("B" to listOf("b1", "b2"), "A" to listOf("a1")), albumsOf(listOf(s("x", "", 0), s("b2", "B", 2), s("a1", "A", 1), s("b1", "B", 1))).map { (n, l) -> n to l.map { it.id } })
    }
    @Test fun folderLinksAreUnderstood() {
        val id = "1IVSMG6w2IGKrkMjchSRcoCfUnXmP9xta"
        for (l in listOf("https://drive.google.com/drive/folders/$id?usp=sharing", "https://drive.google.com/drive/u/0/folders/$id", "https://drive.google.com/open?id=$id", "Look: https://drive.google.com/drive/mobile/folders/$id?usp=drive_link")) assertEquals(id, folderId(l))
        assertNull(folderId("https://example.com/folders/$id")); assertNull(folderId("hello"))
    }

    @Test fun photosAreCutAroundFacesAndStayInside() {
        assertEquals(Box(0f, 0f, 900f, 1200f), cropFor(900, 1200, .75f, null))
        assertEquals(Box(1100f, 0f, 900f, 1200f), cropFor(2000, 1200, .75f, Box(1800f, 100f, 200f, 200f))) // faces at the edge
        for (w in listOf(300, 1000, 2000)) for (h in listOf(300, 1000, 2000)) for (f in listOf(null, Box(0f, 0f, 50f, 60f), Box(w - 60f, h - 60f, 60f, 60f), Box(0f, 0f, w.toFloat(), h.toFloat())))
            for (b in listOf(cropFor(w, h, .75f, f), cropFor(w, h, 4 / 3f, f), squareFor(w, h, f))) assertTrue("$w $h $f $b", b.x >= 0 && b.y >= 0 && b.w > 0 && b.x + b.w <= w + .01f && b.y + b.h <= h + .01f)
        val s = squareFor(2000, 1500, Box(900f, 300f, 200f, 260f)); assertEquals(500f, s.w); assertEquals(1000f, s.x + s.w / 2)
    }
}

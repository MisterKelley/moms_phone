package com.axiomaticroute.homescreen

import org.junit.Assert.*
import org.junit.Test
import java.io.File

class LogicTest {
    private val content = File("../content")

    @Test fun shippedLayoutPutsLogosFirstAndWide() {
        val t = parseLayout(File(content, "layout.json").readText())
        assertEquals("com.logos.androidlogos", t[0].pkg); assertTrue(t[0].wide)
        assertEquals(listOf(1, 1, 2, 2, 2), rows(t).map { it.size })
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
}

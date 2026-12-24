package com.axiomaticroute.homescreen

import org.json.JSONObject

enum class Kind { APP, GAME, PHONE, MESSAGES, CAMERA, NEWS, SONGS }

data class Tile(val kind: Kind, val label: String, val pkg: String = "", val page: String = "", val icon: String = "", val wide: Boolean = false, val replaces: String = "")

/** Reads layout.json. Tiles this version of the app does not know are skipped, so a newer file cannot break an older app. */
fun parseLayout(json: String): List<Tile> {
    val list = JSONObject(json).getJSONArray("tiles")
    return (0 until list.length()).mapNotNull { i ->
        val o = list.optJSONObject(i) ?: return@mapNotNull null
        val kind = Kind.entries.find { it.name.equals(o.optString("type"), true) } ?: return@mapNotNull null
        val t = Tile(kind, o.optString("label"), o.optString("package"), o.optString("page"), o.optString("icon"), o.optBoolean("wide"), o.optString("replaces"))
        t.takeIf { it.label.isNotBlank() && (kind != Kind.APP || it.pkg.isNotBlank()) && (kind != Kind.GAME || safePath(it.page.substringBefore('#'))) }
    }.also { require(it.isNotEmpty()) { "layout has no tiles" } }
}

/** Two tiles to a row; a wide tile, or an odd one left over, gets the whole row. */
fun rows(tiles: List<Tile>): List<List<Tile>> {
    val out = mutableListOf<List<Tile>>()
    var held: Tile? = null
    for (t in tiles) when {
        t.wide -> { held?.let { out += listOf(it) }; held = null; out += listOf(t) }
        held != null -> { out += listOf(held!!, t); held = null }
        else -> held = t
    }
    held?.let { out += listOf(it) }
    return out
}

/** Only plain relative names, so a downloaded list can never write or read outside its own folder. */
fun safePath(p: String) = p.length in 1..200 && p.split('/').all { it.isNotEmpty() && !it.startsWith(".") && it.all { c -> c.isLetterOrDigit() || c in "-_. " } }

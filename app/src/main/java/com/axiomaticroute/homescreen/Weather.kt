package com.axiomaticroute.homescreen

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject
import java.net.URLEncoder
import java.util.Locale
import kotlin.math.roundToInt

/** A town, chosen in Family settings and kept only on this phone. */
data class Place(val name: String, val area: String, val lat: Double, val lon: Double) {
    fun json(): String = JSONObject().put("name", name).put("area", area).put("lat", lat).put("lon", lon).toString()
    companion object { fun of(s: String?) = s?.let { runCatching { JSONObject(it).let { o -> Place(o.getString("name"), o.optString("area"), o.getDouble("lat"), o.getDouble("lon")) } }.getOrNull() } }
}

data class Hour(val time: String, val temp: Int, val rain: Int, val code: Int, val day: Boolean)
data class Day(val date: String, val high: Int, val low: Int, val rain: Int, val code: Int)
data class Alert(val event: String, val headline: String, val text: String, val advice: String, val severe: Boolean)
data class Forecast(val temp: Int, val feels: Int, val wind: Int, val code: Int, val day: Boolean, val hours: List<Hour>, val days: List<Day>)

/** Weather codes of the World Meteorological Organization, in plain words. */
fun skyWords(code: Int) = when (code) {
    0 -> "Clear"; 1 -> "Mostly clear"; 2 -> "Partly cloudy"; 3 -> "Cloudy"; 45, 48 -> "Foggy"
    51, 53, 55 -> "Drizzle"; 56, 57, 66, 67 -> "Freezing rain"; 61 -> "Light rain"; 63 -> "Rain"; 65 -> "Heavy rain"
    71 -> "Light snow"; 73, 77 -> "Snow"; 75 -> "Heavy snow"; 80, 81 -> "Showers"; 82 -> "Heavy showers"; 85, 86 -> "Snow showers"
    95 -> "Thunderstorms"; 96, 99 -> "Storms with hail"; else -> ""
}

fun skyPicture(code: Int, day: Boolean) = when (code) {
    0 -> if (day) "☀️" else "🌙"; 1, 2 -> if (day) "🌤️" else "🌙"; 3 -> "☁️"; 45, 48 -> "🌫️"
    in 51..67, in 80..82 -> "🌧️"; in 71..77, 85, 86 -> "🌨️"; in 95..99 -> "⛈️"; else -> "🌡️"
}

fun parsePlaces(json: String): List<Place> {
    val a = JSONObject(json).optJSONArray("results") ?: return emptyList()
    return (0 until a.length()).map { a.getJSONObject(it) }.map { o ->
        Place(o.getString("name"), listOf(o.optString("admin2"), o.optString("admin1"), o.optString("country_code")).filter { it.isNotBlank() }.joinToString(", "), o.getDouble("latitude"), o.getDouble("longitude"))
    }
}

fun parseForecast(json: String): Forecast {
    val o = JSONObject(json); val c = o.getJSONObject("current"); val h = o.getJSONObject("hourly"); val d = o.getJSONObject("daily")
    // a missing number becomes 0 for a chance of rain, but a missing temperature must fail rather than show a wrong one
    fun JSONObject.whole(k: String, i: Int) = getJSONArray(k).getDouble(i).roundToInt()
    fun JSONObject.chance(k: String, i: Int) = getJSONArray(k).optDouble(i, 0.0).let { if (it.isNaN()) 0 else it.roundToInt() }
    fun len(a: JSONArray) = 0 until a.length()
    return Forecast(
        c.getDouble("temperature_2m").roundToInt(), c.getDouble("apparent_temperature").roundToInt(), c.getDouble("wind_speed_10m").roundToInt(), c.getInt("weather_code"), c.optInt("is_day", 1) == 1,
        len(h.getJSONArray("time")).map { Hour(h.getJSONArray("time").getString(it), h.whole("temperature_2m", it), h.chance("precipitation_probability", it), h.whole("weather_code", it), h.whole("is_day", it) == 1) },
        len(d.getJSONArray("time")).map { Day(d.getJSONArray("time").getString(it), d.whole("temperature_2m_max", it), d.whole("temperature_2m_min", it), d.chance("precipitation_probability_max", it), d.whole("weather_code", it)) },
    )
}

/** Official National Weather Service alerts, most serious first. */
fun parseAlerts(json: String): List<Alert> {
    val a = JSONObject(json).optJSONArray("features") ?: return emptyList()
    return (0 until a.length()).mapNotNull { a.getJSONObject(it).optJSONObject("properties") }.filter { it.optString("status", "Actual") == "Actual" }.map { p ->
        fun t(k: String) = if (p.isNull(k)) "" else p.optString(k).replace(Regex("(?<!\n)\n(?!\n)"), " ").trim()
        Alert(t("event"), t("headline"), t("description"), t("instruction"), p.optString("severity") in listOf("Extreme", "Severe"))
    }.filter { it.event.isNotEmpty() }.distinctBy { it.event }.sortedByDescending { it.severe }
}

class Weather(ctx: Context) {
    private val prefs = ctx.getSharedPreferences("weather", Context.MODE_PRIVATE)
    var place: Place?
        get() = Place.of(prefs.getString("place", null))
        set(p) { prefs.edit().clear().putString("place", p?.json()).apply() }
    val fetched: Long get() = prefs.getLong("at", 0)
    private fun age() = System.currentTimeMillis() - fetched
    fun stale() = age() !in 0..20 * 60_000L

    /** The last forecast, as long as it is recent enough to be worth showing. */
    fun last(maxAge: Long = 3 * 3600_000L): Forecast? = if (age() in 0..maxAge) prefs.getString("forecast", null)?.let { runCatching { parseForecast(it) }.getOrNull() } else null
    fun alerts(): List<Alert> = if (age() in 0..3600_000L) prefs.getString("alerts", null)?.let { runCatching { parseAlerts(it) }.getOrNull() }.orEmpty() else emptyList()
    val alertsKnown: Boolean get() = prefs.getString("alerts", null) != null

    /** Call off the main thread. */
    fun update() {
        val p = place ?: return
        val at = String.format(Locale.US, "latitude=%.2f&longitude=%.2f", p.lat, p.lon)
        val f = fetch("https://api.open-meteo.com/v1/forecast?$at&current=temperature_2m,apparent_temperature,weather_code,wind_speed_10m,is_day&hourly=temperature_2m,precipitation_probability,weather_code,is_day&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max&temperature_unit=fahrenheit&wind_speed_unit=mph&timezone=auto&forecast_days=7&forecast_hours=13", 200_000).decodeToString()
        parseForecast(f)
        val a = runCatching { fetch(String.format(Locale.US, "https://api.weather.gov/alerts/active?point=%.2f,%.2f", p.lat, p.lon), 2_000_000).decodeToString().also { parseAlerts(it) } }.getOrNull()
        if (place != p) return // the town was changed while this was on its way
        prefs.edit().putString("forecast", f).putString("alerts", a).putLong("at", System.currentTimeMillis()).apply()
    }

    fun search(town: String) = parsePlaces(fetch("https://geocoding-api.open-meteo.com/v1/search?count=10&language=en&format=json&name=" + URLEncoder.encode(town.substringBefore(',').trim(), "UTF-8"), 200_000).decodeToString())
}

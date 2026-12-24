package com.axiomaticroute.homescreen

import android.content.SharedPreferences
import java.security.SecureRandom
import javax.crypto.SecretKeyFactory
import javax.crypto.spec.PBEKeySpec

private fun hex(b: ByteArray) = b.joinToString("") { "%02x".format(it) }
fun pinHash(pin: String, salt: String) =
    hex(SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(PBEKeySpec(pin.toCharArray(), salt.toByteArray(), 20_000, 256)).encoded)

/** After five wrong tries in a row each further one waits: 30 s, 60 s, 120 s, up to 15 minutes. */
fun waitAfter(fails: Int): Long = if (fails < 5) 0 else minOf(30_000L shl minOf(fails - 5, 5), 900_000L)

class Pin(private val p: SharedPreferences) {
    val isSet get() = p.contains("hash")
    fun set(pin: String) {
        val salt = hex(ByteArray(16).also { SecureRandom().nextBytes(it) })
        p.edit().putString("salt", salt).putString("hash", pinHash(pin, salt)).putInt("fails", 0).commit()
    }
    /** Milliseconds left to wait. A clock that was moved back does not lock anyone out for longer. */
    fun locked(now: Long = System.currentTimeMillis()): Long {
        val w = waitAfter(p.getInt("fails", 0)); val since = now - p.getLong("last", 0)
        return if (w == 0L || since < 0) 0 else maxOf(0, w - since)
    }
    fun check(pin: String): Boolean {
        if (locked() > 0) return false
        val ok = pinHash(pin, p.getString("salt", "")!!) == p.getString("hash", null)
        p.edit().putInt("fails", if (ok) 0 else p.getInt("fails", 0) + 1).putLong("last", System.currentTimeMillis()).commit()
        return ok
    }
}

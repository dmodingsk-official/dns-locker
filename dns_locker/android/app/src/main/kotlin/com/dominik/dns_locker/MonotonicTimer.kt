package com.dominik.dns_locker

import android.content.Context
import android.os.SystemClock

object MonotonicTimer {
    private const val PREFS = "dns_locker_prefs"
    private const val KEY_CUSTOM_WINDOWS = "custom_blocked_windows"

    fun startLock(context: Context, durationMillis: Long) {
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val nowElapsed = SystemClock.elapsedRealtime()
        prefs.edit()
            .putLong("remaining_ms", durationMillis)
            .putLong("last_checkpoint_elapsed", nowElapsed)
            .putBoolean("is_locked", durationMillis > 0L)
            .apply()
    }

    fun extendLock(context: Context, extraMillis: Long): Long {
        val rem = getRemainingMillis(context)
        if (rem <= 0L || extraMillis <= 0L) return rem
        val updated = rem + extraMillis
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        prefs.edit()
            .putLong("remaining_ms", updated)
            .putLong("last_checkpoint_elapsed", SystemClock.elapsedRealtime())
            .putBoolean("is_locked", true)
            .apply()
        return updated
    }

    fun getRemainingMillis(context: Context): Long {
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        if (!prefs.getBoolean("is_locked", false)) return 0L

        val savedRem = prefs.getLong("remaining_ms", 0L)
        if (savedRem <= 0L) {
            clearLock(context)
            return 0L
        }

        val lastCheckpoint = prefs.getLong("last_checkpoint_elapsed", 0L)
        val nowElapsed = SystemClock.elapsedRealtime()

        return if (nowElapsed >= lastCheckpoint) {
            val delta = nowElapsed - lastCheckpoint
            val newRem = (savedRem - delta).coerceAtLeast(0L)
            prefs.edit()
                .putLong("remaining_ms", newRem)
                .putLong("last_checkpoint_elapsed", nowElapsed)
                .putBoolean("is_locked", newRem > 0L)
                .apply()
            newRem
        } else {
            prefs.edit()
                .putLong("last_checkpoint_elapsed", nowElapsed)
                .apply()
            savedRem
        }
    }

    fun getCustomWindows(context: Context): List<String> {
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val raw = prefs.getString(KEY_CUSTOM_WINDOWS, "") ?: ""
        return raw.split("\n")
            .map { it.trim() }
            .filter { it.isNotEmpty() }
    }

    fun setCustomWindows(context: Context, windows: List<String>) {
        val clean = windows.map { it.trim() }
            .filter { it.isNotEmpty() }
            .distinct()
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        prefs.edit()
            .putString(KEY_CUSTOM_WINDOWS, clean.joinToString("\n"))
            .apply()
    }

    fun onReboot(context: Context) {
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        if (prefs.getBoolean("is_locked", false)) {
            prefs.edit()
                .putLong("last_checkpoint_elapsed", SystemClock.elapsedRealtime())
                .apply()
        }
    }

    fun clearLock(context: Context) {
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        prefs.edit()
            .putLong("remaining_ms", 0L)
            .putBoolean("is_locked", false)
            .apply()
    }
}

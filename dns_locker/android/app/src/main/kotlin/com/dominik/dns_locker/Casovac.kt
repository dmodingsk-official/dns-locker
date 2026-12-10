package com.dominik.dns_locker

import android.content.Context
import android.os.SystemClock

object Casovac {
    private const val NASTAVENIA = "dns_locker_prefs"
    private const val KLUC_OKNA = "custom_blocked_windows"

    fun spustiZamok(context: Context, trvanieMs: Long) {
        val prefs = context.getSharedPreferences(NASTAVENIA, Context.MODE_PRIVATE)
        prefs.edit()
            .putLong("remaining_ms", trvanieMs)
            .putLong("last_checkpoint_elapsed", SystemClock.elapsedRealtime())
            .putBoolean("is_locked", trvanieMs > 0L)
            .apply()
    }

    fun predlzZamok(context: Context, navyseMs: Long): Long {
        val zostava = zistiZostavajuciCas(context)
        if (zostava <= 0L || navyseMs <= 0L) return zostava
        val novyCas = zostava + navyseMs
        val prefs = context.getSharedPreferences(NASTAVENIA, Context.MODE_PRIVATE)
        prefs.edit()
            .putLong("remaining_ms", novyCas)
            .putLong("last_checkpoint_elapsed", SystemClock.elapsedRealtime())
            .putBoolean("is_locked", true)
            .apply()
        return novyCas
    }

    fun zistiZostavajuciCas(context: Context): Long {
        val prefs = context.getSharedPreferences(NASTAVENIA, Context.MODE_PRIVATE)
        if (!prefs.getBoolean("is_locked", false)) return 0L

        val ulozene = prefs.getLong("remaining_ms", 0L)
        if (ulozene <= 0L) {
            zrusZamok(context)
            return 0L
        }

        val poslednyBod = prefs.getLong("last_checkpoint_elapsed", 0L)
        val teraz = SystemClock.elapsedRealtime()

        return if (teraz >= poslednyBod) {
            val rozdiel = teraz - poslednyBod
            val novyZostatok = (ulozene - rozdiel).coerceAtLeast(0L)
            prefs.edit()
                .putLong("remaining_ms", novyZostatok)
                .putLong("last_checkpoint_elapsed", teraz)
                .putBoolean("is_locked", novyZostatok > 0L)
                .apply()
            novyZostatok
        } else {
            prefs.edit().putLong("last_checkpoint_elapsed", teraz).apply()
            ulozene
        }
    }

    fun zoznamOkien(context: Context): List<String> {
        val surove = context.getSharedPreferences(NASTAVENIA, Context.MODE_PRIVATE).getString(KLUC_OKNA, "") ?: ""
        return surove.split("\n").map { it.trim() }.filter { it.isNotEmpty() }
    }

    fun ulozOkna(context: Context, okna: List<String>) {
        val ciste = okna.map { it.trim() }.filter { it.isNotEmpty() }.distinct()
        context.getSharedPreferences(NASTAVENIA, Context.MODE_PRIVATE)
            .edit().putString(KLUC_OKNA, ciste.joinToString("\n")).apply()
    }

    fun poRestarte(context: Context) {
        val prefs = context.getSharedPreferences(NASTAVENIA, Context.MODE_PRIVATE)
        if (prefs.getBoolean("is_locked", false)) {
            prefs.edit().putLong("last_checkpoint_elapsed", SystemClock.elapsedRealtime()).apply()
        }
    }

    fun zrusZamok(context: Context) {
        context.getSharedPreferences(NASTAVENIA, Context.MODE_PRIVATE)
            .edit().putLong("remaining_ms", 0L).putBoolean("is_locked", false).apply()
    }
}

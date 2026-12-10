package com.dominik.dns_locker

import android.accessibilityservice.AccessibilityService
import android.content.Intent
import android.os.SystemClock
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo

class BlokatorSluzba : AccessibilityService() {

    companion object {
        @Volatile
        var beziSluzba: Boolean = false
    }

    private var poslednyZasah = 0L
    private var pocetZasahov = 0

    private val dnsSlova = listOf(
        "súkromné dns", "súkromného dns", "súkromnom dns",
        "privátna dns", "privátnej dns", "privát dns",
        "soukromé dns", "soukromého dns", "soukromém dns",
        "private dns", "prywatny dns", "privátny dns",
        "hostiteľa poskytovateľa", "hostitele poskytovatele",
        "provider hostname", "dns specifier", "dns_mode", "private_dns",
        "vypnuté", "automaticky", "určený poskytovateľ", "designated private dns",
        "off", "automatic", "opportunistic", "hostname"
    )

    private val ochranaSlova = listOf(
        "dns locker ochrana",
        "deaktivovať správcu zariadenia",
        "deactivate device admin",
        "zastaviť službu",
        "stop service",
        "vypnúť službu prístupnosti",
        "turn off accessibility"
    )

    override fun onServiceConnected() {
        super.onServiceConnected()
        beziSluzba = true
    }

    override fun onUnbind(intent: Intent?): Boolean {
        beziSluzba = false
        return super.onUnbind(intent)
    }

    override fun onDestroy() {
        beziSluzba = false
        super.onDestroy()
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {
        beziSluzba = true
        if (Casovac.zistiZostavajuciCas(this) <= 0L) {
            pocetZasahov = 0
            return
        }

        val balikUdalosti = event?.packageName?.toString() ?: ""
        val vlastneOkna = Casovac.zoznamOkien(this).map { it.lowercase() }.filter { it.isNotEmpty() }

        val texty = mutableListOf<String>()
        val idcka = mutableListOf<String>()
        var maVstup = false
        var cielovyBalik = jeCielovyBalik(balikUdalosti)

        event?.text?.forEach { cs ->
            val t = cs?.toString()?.trim()
            if (!t.isNullOrEmpty()) texty.add(t.lowercase())
        }

        try {
            for (okno in windows) {
                val koren = okno.root ?: continue
                val pkg = koren.packageName?.toString() ?: ""
                if (pkg == packageName) continue
                if (jeCielovyBalik(pkg) || vlastneOkna.isNotEmpty()) {
                    cielovyBalik = true
                    if (precitajOkno(koren, texty, idcka)) maVstup = true
                }
            }
        } catch (_: Exception) {}

        try {
            rootInActiveWindow?.let { aktivne ->
                val pkg = aktivne.packageName?.toString() ?: ""
                if (pkg != packageName && (jeCielovyBalik(pkg) || vlastneOkna.isNotEmpty())) {
                    cielovyBalik = true
                    if (precitajOkno(aktivne, texty, idcka)) maVstup = true
                }
            }
        } catch (_: Exception) {}

        if (!cielovyBalik || (texty.isEmpty() && idcka.isEmpty())) return

        val spojenyText = texty.joinToString(" | ")
        val spojeneId = idcka.joinToString(" | ")

        val zhodaDns = dnsSlova.any { spojenyText.contains(it) }
        val zhodaId = spojeneId.contains("private_dns", true) ||
                spojeneId.contains("dns_mode", true) ||
                spojeneId.contains("dns_specifier", true)

        val jeDnsDialog = maVstup && (
            spojenyText.contains("dns") ||
            spojenyText.contains("host") ||
            spojenyText.contains("poskytovat") ||
            spojenyText.contains("provider")
        )

        val jeOchranaOkno = spojenyText.contains("dns locker ochrana") ||
            (spojenyText.contains("dns locker") && ochranaSlova.any { spojenyText.contains(it) })

        val zhodaVlastne = vlastneOkna.any { slovo ->
            spojenyText.contains(slovo) || balikUdalosti.lowercase().contains(slovo)
        }

        if (zhodaDns || zhodaId || jeDnsDialog || jeOchranaOkno || zhodaVlastne) {
            val teraz = SystemClock.elapsedRealtime()
            if (teraz - poslednyZasah > 140L) {
                pocetZasahov = if (teraz - poslednyZasah < 1200L) pocetZasahov + 1 else 1
                poslednyZasah = teraz
                if (pocetZasahov >= 3) {
                    pocetZasahov = 0
                    performGlobalAction(GLOBAL_ACTION_HOME)
                } else {
                    performGlobalAction(GLOBAL_ACTION_BACK)
                }
            }
        }
    }

    private fun jeCielovyBalik(pkg: String): Boolean {
        if (pkg.isEmpty() || pkg == packageName) return false
        return pkg == "android" ||
               pkg.contains("settings", true) ||
               pkg.contains("securitycenter", true) ||
               pkg.contains("networkstack", true) ||
               pkg.contains("permissioncontroller", true)
    }

    private fun precitajOkno(
        koren: AccessibilityNodeInfo?,
        texty: MutableList<String>,
        idcka: MutableList<String>
    ): Boolean {
        if (koren == null) return false
        var maPole = false
        val fronta = ArrayDeque<AccessibilityNodeInfo>()
        fronta.add(koren)
        var navstivene = 0

        while (fronta.isNotEmpty() && navstivene < 400 && texty.size < 160) {
            val uzol = fronta.removeFirst()
            navstivene++
            if (uzol.isEditable) maPole = true

            val id = uzol.viewIdResourceName
            if (!id.isNullOrEmpty() && id !in idcka && idcka.size < 80) idcka.add(id)

            uzol.text?.toString()?.trim()?.lowercase()?.let {
                if (it.isNotEmpty() && it !in texty) texty.add(it)
            }
            uzol.contentDescription?.toString()?.trim()?.lowercase()?.let {
                if (it.isNotEmpty() && it !in texty) texty.add(it)
            }

            for (i in 0 until uzol.childCount) {
                uzol.getChild(i)?.let { fronta.add(it) }
            }
        }
        return maPole
    }

    override fun onInterrupt() {}
}

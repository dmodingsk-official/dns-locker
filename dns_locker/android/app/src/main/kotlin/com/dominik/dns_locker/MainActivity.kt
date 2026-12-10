package com.dominik.dns_locker

import android.accessibilityservice.AccessibilityServiceInfo
import android.app.AppOpsManager
import android.app.admin.DevicePolicyManager
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.PowerManager
import android.os.Process
import android.provider.Settings
import android.text.TextUtils
import android.view.accessibility.AccessibilityManager
import androidx.core.content.FileProvider
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel
import java.io.File
import java.io.FileOutputStream
import java.net.HttpURLConnection
import java.net.URL

class MainActivity : FlutterActivity() {
    private val KANAL = "com.dominik.dns_locker/native"

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)

        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, KANAL).setMethodCallHandler { call, result ->
            when (call.method) {
                "ziskajStav" -> {
                    val rezimDns = Settings.Global.getString(contentResolver, "private_dns_mode") ?: "opportunistic"
                    val hostDns = Settings.Global.getString(contentResolver, "private_dns_specifier") ?: ""
                    val zostavaMs = Casovac.zistiZostavajuciCas(this)
                    val pm = getSystemService(Context.POWER_SERVICE) as PowerManager
                    val dpm = getSystemService(Context.DEVICE_POLICY_SERVICE) as DevicePolicyManager
                    val spravca = ComponentName(this, SpravcaZariadenia::class.java)

                    result.success(mapOf(
                        "rezimDns" to rezimDns,
                        "hostDns" to hostDns,
                        "zostavaMs" to zostavaMs,
                        "pristupnostOk" to jePristupnostZapnuta(),
                        "bateriaOk" to pm.isIgnoringBatteryOptimizations(packageName),
                        "spravcaOk" to dpm.isAdminActive(spravca),
                        "autostartOk" to jeAutostartZapnuty(),
                        "vlastneOkna" to Casovac.zoznamOkien(this)
                    ))
                }
                "ulozOkna" -> {
                    val okna = call.argument<List<String>>("okna") ?: emptyList()
                    Casovac.ulozOkna(this, okna)
                    result.success(true)
                }
                "spustiZamok" -> {
                    val ms = (call.argument<Number>("trvanieMs"))?.toLong() ?: 0L
                    Casovac.spustiZamok(this, ms)
                    result.success(true)
                }
                "predlzZamok" -> {
                    val ms = (call.argument<Number>("navyseMs"))?.toLong() ?: 0L
                    result.success(Casovac.predlzZamok(this, ms))
                }
                "stiahniAInstalujApk" -> {
                    val url = call.argument<String>("url") ?: ""
                    if (url.isEmpty()) {
                        result.error("CHYBA_URL", "Chýba odkaz na inštalačný súbor.", null)
                    } else if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O && !packageManager.canRequestPackageInstalls()) {
                        try {
                            startActivity(Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES).apply {
                                data = Uri.parse("package:$packageName")
                                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                            })
                        } catch (_: Exception) {}
                        result.error("NEZNAME_ZDROJE", "Povoľ inštaláciu neznámych aplikácií pre DNS Locker.", null)
                    } else {
                        stiahniAInstalujApk(url, result)
                    }
                }
                "otvorDnsNastavenia" -> {
                    try { startActivity(Intent(Settings.ACTION_WIRELESS_SETTINGS)) }
                    catch (_: Exception) { startActivity(Intent(Settings.ACTION_SETTINGS)) }
                    result.success(true)
                }
                "otvorPristupnost" -> {
                    try { startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)) }
                    catch (_: Exception) { startActivity(Intent(Settings.ACTION_SETTINGS)) }
                    result.success(true)
                }
                "otvorBateriu" -> {
                    try {
                        startActivity(Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS).apply {
                            data = Uri.parse("package:$packageName")
                        })
                    } catch (_: Exception) { otvorDetailApky() }
                    result.success(true)
                }
                "otvorSpravcu" -> {
                    try {
                        val spravca = ComponentName(this, SpravcaZariadenia::class.java)
                        startActivity(Intent(DevicePolicyManager.ACTION_ADD_DEVICE_ADMIN).apply {
                            putExtra(DevicePolicyManager.EXTRA_DEVICE_ADMIN, spravca)
                            putExtra(DevicePolicyManager.EXTRA_ADD_EXPLANATION, "Voliteľne bráni odinštalovaniu DNS Locker počas zámku.")
                        })
                    } catch (_: Exception) { otvorDetailApky() }
                    result.success(true)
                }
                "otvorAutostart" -> {
                    try {
                        startActivity(Intent().apply {
                            component = ComponentName(
                                "com.miui.securitycenter",
                                "com.miui.permcenter.autostart.AutoStartManagementActivity"
                            )
                        })
                    } catch (_: Exception) { otvorDetailApky() }
                    result.success(true)
                }
                else -> result.notImplemented()
            }
        }
    }

    private fun stiahniAInstalujApk(apkUrl: String, result: MethodChannel.Result) {
        Thread {
            try {
                val priecinok = File(cacheDir, "updates").apply { if (!exists()) mkdirs() }
                priecinok.listFiles()?.forEach { it.delete() }
                val suborApk = File(priecinok, "dns_locker_aktualizacia.apk")

                var url = apkUrl
                var spojenie: HttpURLConnection
                var presmerovania = 0
                while (true) {
                    spojenie = (URL(url).openConnection() as HttpURLConnection).apply {
                        instanceFollowRedirects = false
                        connectTimeout = 20000
                        readTimeout = 45000
                        setRequestProperty("User-Agent", "DNS-Locker-Updater")
                    }
                    val kod = spojenie.responseCode
                    if (kod in 301..308 && presmerovania < 8) {
                        val kam = spojenie.getHeaderField("Location") ?: break
                        url = if (kam.startsWith("http")) kam else URL(URL(url), kam).toString()
                        presmerovania++
                        spojenie.disconnect()
                    } else break
                }

                if (spojenie.responseCode !in 200..299) throw Exception("Chyba HTTP ${spojenie.responseCode}")
                spojenie.inputStream.use { vstup ->
                    FileOutputStream(suborApk).use { vystup -> vstup.copyTo(vystup) }
                }
                spojenie.disconnect()

                runOnUiThread {
                    val uri = FileProvider.getUriForFile(this, "$packageName.fileprovider", suborApk)
                    startActivity(Intent(Intent.ACTION_VIEW).apply {
                        setDataAndType(uri, "application/vnd.android.package-archive")
                        addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_ACTIVITY_NEW_TASK)
                    })
                    result.success(true)
                }
            } catch (e: Exception) {
                runOnUiThread { result.error("CHYBA_STAHOVANIA", e.message, null) }
            }
        }.start()
    }

    private fun otvorDetailApky() {
        try {
            startActivity(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS).apply {
                data = Uri.parse("package:$packageName")
            })
        } catch (_: Exception) { startActivity(Intent(Settings.ACTION_SETTINGS)) }
    }

    private fun jeAutostartZapnuty(): Boolean {
        return try {
            val ops = getSystemService(Context.APP_OPS_SERVICE) as AppOpsManager
            val metoda = ops.javaClass.getMethod("checkOpNoThrow", Int::class.javaPrimitiveType, Int::class.javaPrimitiveType, String::class.java)
            (metoda.invoke(ops, 10008, Process.myUid(), packageName) as Int) == AppOpsManager.MODE_ALLOWED
        } catch (_: Exception) { false }
    }

    private fun jePristupnostZapnuta(): Boolean {
        if (BlokatorSluzba.beziSluzba) return true
        try {
            val am = getSystemService(Context.ACCESSIBILITY_SERVICE) as AccessibilityManager
            for (info in am.getEnabledAccessibilityServiceList(AccessibilityServiceInfo.FEEDBACK_ALL_MASK)) {
                if (info.resolveInfo?.serviceInfo?.packageName == packageName || info.id.contains(packageName, true)) return true
            }
        } catch (_: Exception) {}
        val zapnute = Settings.Secure.getString(contentResolver, Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES) ?: return false
        val oddelovac = TextUtils.SimpleStringSplitter(':')
        oddelovac.setString(zapnute)
        while (oddelovac.hasNext()) {
            val polozka = oddelovac.next()
            if (polozka.contains(packageName, true)) return true
        }
        return false
    }
}

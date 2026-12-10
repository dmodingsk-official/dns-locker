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
    private val CHANNEL = "com.dominik.dns_locker/native"

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)

        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, CHANNEL).setMethodCallHandler { call, result ->
            when (call.method) {
                "getSystemDns" -> {
                    val dnsMode = Settings.Global.getString(contentResolver, "private_dns_mode") ?: "opportunistic"
                    val dnsHost = Settings.Global.getString(contentResolver, "private_dns_specifier") ?: ""
                    result.success(mapOf(
                        "systemDnsMode" to dnsMode,
                        "systemDnsHost" to dnsHost
                    ))
                }
                "getFullState" -> {
                    val dnsMode = Settings.Global.getString(contentResolver, "private_dns_mode") ?: "opportunistic"
                    val dnsHost = Settings.Global.getString(contentResolver, "private_dns_specifier") ?: ""
                    val remainingMs = MonotonicTimer.getRemainingMillis(this)

                    val pm = getSystemService(Context.POWER_SERVICE) as PowerManager
                    val batteryOk = pm.isIgnoringBatteryOptimizations(packageName)
                    val accOk = isAccessibilityEnabled()
                    val autostartOk = isAutostartEnabled()

                    val dpm = getSystemService(Context.DEVICE_POLICY_SERVICE) as DevicePolicyManager
                    val admin = ComponentName(this, SimpleAdminReceiver::class.java)
                    val adminOk = dpm.isAdminActive(admin)
                    val customWindows = MonotonicTimer.getCustomWindows(this)

                    result.success(mapOf(
                        "systemDnsMode" to dnsMode,
                        "systemDnsHost" to dnsHost,
                        "remainingMs" to remainingMs,
                        "accOk" to accOk,
                        "batteryOk" to batteryOk,
                        "adminOk" to adminOk,
                        "autostartOk" to autostartOk,
                        "customWindows" to customWindows
                    ))
                }
                "setCustomWindows" -> {
                    val windows = call.argument<List<String>>("windows") ?: emptyList()
                    MonotonicTimer.setCustomWindows(this, windows)
                    result.success(true)
                }
                "startLock" -> {
                    val durationMs = (call.argument<Number>("durationMs"))?.toLong() ?: 0L
                    MonotonicTimer.startLock(this, durationMs)
                    result.success(true)
                }
                "extendLock" -> {
                    val extraMillis = (call.argument<Number>("extraMillis"))?.toLong() ?: 0L
                    val newRem = MonotonicTimer.extendLock(this, extraMillis)
                    result.success(newRem)
                }
                "downloadAndInstallApk" -> {
                    val apkUrl = call.argument<String>("url") ?: ""
                    if (apkUrl.isEmpty()) {
                        result.error("INVALID_URL", "Chýba odkaz na APK", null)
                    } else if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O && !packageManager.canRequestPackageInstalls()) {
                        try {
                            val permIntent = Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES).apply {
                                data = Uri.parse("package:$packageName")
                                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                            }
                            startActivity(permIntent)
                        } catch (_: Exception) {}
                        result.error("UNKNOWN_SOURCES", "Povoľ inštaláciu neznámych aplikácií pre DNS Locker a skús znova.", null)
                    } else {
                        downloadAndInstallApk(apkUrl, result)
                    }
                }
                "openUrl" -> {
                    val url = call.argument<String>("url") ?: ""
                    try {
                        val intent = Intent(Intent.ACTION_VIEW, Uri.parse(url)).apply {
                            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                        }
                        startActivity(intent)
                        result.success(true)
                    } catch (e: Exception) {
                        result.error("URL_ERROR", e.message, null)
                    }
                }
                "openPrivateDnsSettings" -> {
                    try {
                        startActivity(Intent(Settings.ACTION_WIRELESS_SETTINGS))
                    } catch (_: Exception) {
                        startActivity(Intent(Settings.ACTION_SETTINGS))
                    }
                    result.success(true)
                }
                "openAccessibility" -> {
                    try {
                        startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS))
                    } catch (_: Exception) {
                        startActivity(Intent(Settings.ACTION_SETTINGS))
                    }
                    result.success(true)
                }
                "openBattery" -> {
                    try {
                        val intent = Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS).apply {
                            data = Uri.parse("package:$packageName")
                        }
                        startActivity(intent)
                    } catch (_: Exception) {
                        openAppDetails()
                    }
                    result.success(true)
                }
                "openAdmin" -> {
                    try {
                        val admin = ComponentName(this, SimpleAdminReceiver::class.java)
                        val intent = Intent(DevicePolicyManager.ACTION_ADD_DEVICE_ADMIN).apply {
                            putExtra(DevicePolicyManager.EXTRA_DEVICE_ADMIN, admin)
                            putExtra(DevicePolicyManager.EXTRA_ADD_EXPLANATION, "Voliteľne zabraňuje odinštalovaniu DNS Locker počas aktívneho zámku.")
                        }
                        startActivity(intent)
                    } catch (_: Exception) {
                        openAppDetails()
                    }
                    result.success(true)
                }
                "openAutostart" -> {
                    try {
                        val intent = Intent().apply {
                            component = ComponentName(
                                "com.miui.securitycenter",
                                "com.miui.permcenter.autostart.AutoStartManagementActivity"
                            )
                        }
                        startActivity(intent)
                    } catch (_: Exception) {
                        openAppDetails()
                    }
                    result.success(true)
                }
                else -> result.notImplemented()
            }
        }
    }

    private fun downloadAndInstallApk(apkUrl: String, result: MethodChannel.Result) {
        Thread {
            try {
                val updatesDir = File(cacheDir, "updates")
                if (!updatesDir.exists()) updatesDir.mkdirs()
                updatesDir.listFiles()?.forEach { it.delete() }

                val apkFile = File(updatesDir, "dns_locker_update.apk")

                var currentUrl = apkUrl
                var conn: HttpURLConnection
                var redirects = 0
                while (true) {
                    conn = (URL(currentUrl).openConnection() as HttpURLConnection).apply {
                        instanceFollowRedirects = false
                        connectTimeout = 20000
                        readTimeout = 45000
                        setRequestProperty("User-Agent", "DNS-Locker-Updater")
                        setRequestProperty("Accept", "application/octet-stream")
                    }
                    val code = conn.responseCode
                    if (code in 301..308 && redirects < 8) {
                        val loc = conn.getHeaderField("Location") ?: break
                        currentUrl = if (loc.startsWith("http")) loc else URL(URL(currentUrl), loc).toString()
                        redirects++
                        conn.disconnect()
                    } else {
                        break
                    }
                }

                val statusCode = conn.responseCode
                if (statusCode !in 200..299) {
                    conn.disconnect()
                    throw Exception("HTTP $statusCode")
                }

                var totalBytes = 0L
                conn.inputStream.use { input ->
                    FileOutputStream(apkFile).use { output ->
                        val buffer = ByteArray(16384)
                        var bytesRead: Int
                        while (input.read(buffer).also { bytesRead = it } != -1) {
                            output.write(buffer, 0, bytesRead)
                            totalBytes += bytesRead
                        }
                        output.flush()
                    }
                }
                conn.disconnect()

                if (!apkFile.exists() || totalBytes < 100_000L) {
                    throw Exception("Neúplný súbor APK ($totalBytes B)")
                }

                runOnUiThread {
                    try {
                        val apkUri = FileProvider.getUriForFile(
                            this,
                            "$packageName.fileprovider",
                            apkFile
                        )
                        val installIntent = Intent(Intent.ACTION_VIEW).apply {
                            setDataAndType(apkUri, "application/vnd.android.package-archive")
                            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                        }
                        startActivity(installIntent)
                        result.success(true)
                    } catch (e: Exception) {
                        result.error("INSTALL_ERROR", e.message ?: "Chyba inštalácie", null)
                    }
                }
            } catch (e: Exception) {
                runOnUiThread {
                    result.error("DOWNLOAD_ERROR", e.message ?: "Chyba sťahovania", null)
                }
            }
        }.start()
    }

    private fun openAppDetails() {
        try {
            val intent = Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS).apply {
                data = Uri.parse("package:$packageName")
            }
            startActivity(intent)
        } catch (_: Exception) {
            startActivity(Intent(Settings.ACTION_SETTINGS))
        }
    }

    private fun isAutostartEnabled(): Boolean {
        return try {
            val appOps = getSystemService(Context.APP_OPS_SERVICE) as AppOpsManager
            val method = appOps.javaClass.getMethod(
                "checkOpNoThrow",
                Int::class.javaPrimitiveType,
                Int::class.javaPrimitiveType,
                String::class.java
            )
            val mode = method.invoke(appOps, 10008, Process.myUid(), packageName) as Int
            mode == AppOpsManager.MODE_ALLOWED
        } catch (_: Exception) {
            false
        }
    }

    private fun isAccessibilityEnabled(): Boolean {
        if (SettingsBlockerService.isServiceRunning) return true

        try {
            val am = getSystemService(Context.ACCESSIBILITY_SERVICE) as AccessibilityManager
            val running = am.getEnabledAccessibilityServiceList(AccessibilityServiceInfo.FEEDBACK_ALL_MASK)
            for (info in running) {
                val svcInfo = info.resolveInfo?.serviceInfo
                if (svcInfo != null && svcInfo.packageName == packageName) {
                    return true
                }
                if (info.id.contains(packageName, ignoreCase = true)) {
                    return true
                }
            }
        } catch (_: Exception) {}

        val enabledServices = Settings.Secure.getString(
            contentResolver,
            Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES
        ) ?: return false
        val splitter = TextUtils.SimpleStringSplitter(':')
        splitter.setString(enabledServices)
        while (splitter.hasNext()) {
            val item = splitter.next()
            if (item.contains(packageName, ignoreCase = true) &&
                item.contains("SettingsBlockerService", ignoreCase = true)) {
                return true
            }
        }
        return false
    }
}

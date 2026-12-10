import os
import re
import subprocess

PROJEKT = "dns_locker"
BALIK = "com.dominik.dns_locker"
VERZIA = "1.0.5"
BUILD = 5
DATUM = "10.12.2026"
AUTOR = "Dominik Kočiš"
REPO = os.environ.get("GITHUB_REPOSITORY", "dmodingsk-official/dns-locker")


def zapis(cesta: str, obsah: str) -> None:
    os.makedirs(os.path.dirname(cesta), exist_ok=True)
    with open(cesta, "w", encoding="utf-8") as f:
        f.write(obsah.strip() + "\n")
    print(f"[OK] {cesta}")


def main() -> None:
    if not os.path.exists(f"{PROJEKT}/pubspec.yaml"):
        subprocess.run(["flutter", "create", "--org", "com.dominik", PROJEKT], check=True)

    # 1. Verzia v pubspec.yaml
    pubspec_cesta = f"{PROJEKT}/pubspec.yaml"
    with open(pubspec_cesta, "r", encoding="utf-8") as f:
        pubspec = f.read()
    pubspec = re.sub(r"^version:\s*.+$", f"version: {VERZIA}+{BUILD}", pubspec, flags=re.MULTILINE)
    with open(pubspec_cesta, "w", encoding="utf-8") as f:
        f.write(pubspec)

    # 2. Podpisovanie APK a androidx.core v build.gradle.kts
    gradle_cesta = f"{PROJEKT}/android/app/build.gradle.kts"
    with open(gradle_cesta, "r", encoding="utf-8") as f:
        gradle = f.read()

    if 'create("release")' not in gradle:
        podpis = """signingConfigs {
        create("release") {
            keyAlias = "dnslocker"
            keyPassword = "DnsLocker2026!"
            storeFile = file("release.jks")
            storePassword = "DnsLocker2026!"
        }
    }

    buildTypes {"""
        gradle = re.sub(r"\bbuildTypes\s*\{", podpis, gradle, count=1)

    gradle = re.sub(
        r'signingConfig\s*=\s*signingConfigs\.getByName\("debug"\)',
        'signingConfig = signingConfigs.getByName("release")\n            isMinifyEnabled = false\n            isShrinkResources = false',
        gradle,
    )
    if "androidx.core:core:1.13.1" not in gradle:
        gradle += '\ndependencies {\n    implementation("androidx.core:core:1.13.1")\n}\n'

    with open(gradle_cesta, "w", encoding="utf-8") as f:
        f.write(gradle)

    # 3. Android Manifest a XML konfigurácie
    res = f"{PROJEKT}/android/app/src/main/res"
    kt = f"{PROJEKT}/android/app/src/main/kotlin/com/dominik/dns_locker"

    zapis(f"{PROJEKT}/android/app/src/main/AndroidManifest.xml", """<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <uses-permission android:name="android.permission.INTERNET" />
    <uses-permission android:name="android.permission.RECEIVE_BOOT_COMPLETED" />
    <uses-permission android:name="android.permission.REQUEST_IGNORE_BATTERY_OPTIMIZATIONS" />
    <uses-permission android:name="android.permission.REQUEST_INSTALL_PACKAGES" />

    <application
        android:label="DNS Locker"
        android:name="${applicationName}"
        android:icon="@mipmap/ic_launcher">

        <activity
            android:name=".MainActivity"
            android:exported="true"
            android:launchMode="singleTop"
            android:theme="@style/LaunchTheme"
            android:configChanges="orientation|keyboardHidden|keyboard|screenSize|smallestScreenSize|locale|layoutDirection|fontScale|screenLayout|density|uiMode"
            android:hardwareAccelerated="true"
            android:windowSoftInputMode="adjustResize">
            <meta-data
                android:name="io.flutter.embedding.android.NormalTheme"
                android:resource="@style/NormalTheme" />
            <intent-filter>
                <action android:name="android.intent.action.MAIN"/>
                <category android:name="android.intent.category.LAUNCHER"/>
            </intent-filter>
        </activity>

        <provider
            android:name="androidx.core.content.FileProvider"
            android:authorities="${applicationId}.fileprovider"
            android:exported="false"
            android:grantUriPermissions="true">
            <meta-data
                android:name="android.support.FILE_PROVIDER_PATHS"
                android:resource="@xml/file_paths" />
        </provider>

        <service
            android:name=".BlokatorSluzba"
            android:permission="android.permission.BIND_ACCESSIBILITY_SERVICE"
            android:label="DNS Locker Ochrana"
            android:exported="true">
            <intent-filter>
                <action android:name="android.accessibilityservice.AccessibilityService" />
            </intent-filter>
            <meta-data
                android:name="android.accessibilityservice"
                android:resource="@xml/accessibility_service_config" />
        </service>

        <receiver
            android:name=".SpravcaZariadenia"
            android:label="DNS Locker Anti-Uninstall"
            android:description="@string/admin_desc"
            android:permission="android.permission.BIND_DEVICE_ADMIN"
            android:exported="true">
            <meta-data
                android:name="android.app.device_admin"
                android:resource="@xml/device_admin" />
            <intent-filter>
                <action android:name="android.app.action.DEVICE_ADMIN_ENABLED" />
            </intent-filter>
        </receiver>

        <receiver
            android:name=".RestartPrijimac"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.BOOT_COMPLETED" />
                <action android:name="android.intent.action.LOCKED_BOOT_COMPLETED" />
            </intent-filter>
        </receiver>

        <meta-data android:name="flutterEmbedding" android:value="2" />
    </application>
</manifest>""")

    zapis(f"{res}/xml/accessibility_service_config.xml", """<?xml version="1.0" encoding="utf-8"?>
<accessibility-service xmlns:android="http://schemas.android.com/apk/res/android"
    android:description="@string/acc_desc"
    android:accessibilityEventTypes="typeWindowStateChanged|typeWindowContentChanged|typeWindowsChanged|typeViewClicked|typeViewFocused"
    android:accessibilityFeedbackType="feedbackGeneric"
    android:notificationTimeout="10"
    android:canRetrieveWindowContent="true"
    android:accessibilityFlags="flagRetrieveInteractiveWindows|flagReportViewIds|flagIncludeNotImportantViews" />""")

    zapis(f"{res}/xml/device_admin.xml", """<?xml version="1.0" encoding="utf-8"?>
<device-admin xmlns:android="http://schemas.android.com/apk/res/android">
    <uses-policies>
        <force-lock />
    </uses-policies>
</device-admin>""")

    zapis(f"{res}/xml/file_paths.xml", """<?xml version="1.0" encoding="utf-8"?>
<paths>
    <cache-path name="updates" path="updates/" />
</paths>""")

    zapis(f"{res}/values/strings.xml", """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="app_name">DNS Locker</string>
    <string name="acc_desc">Automaticky zatvára Súkromné DNS, DNS Locker Ochranu a pridané okná počas zámku.</string>
    <string name="admin_desc">Voliteľná ochrana proti odinštalovaniu DNS Locker počas odpočtu.</string>
</resources>""")

    # 4. Kotlin súbory s jednoduchými slovenskými názvami
    zapis(f"{kt}/Casovac.kt", f"""package {BALIK}

import android.content.Context
import android.os.SystemClock

object Casovac {{
    private const val NASTAVENIA = "dns_locker_prefs"
    private const val KLUC_OKNA = "custom_blocked_windows"

    fun spustiZamok(context: Context, trvanieMs: Long) {{
        val prefs = context.getSharedPreferences(NASTAVENIA, Context.MODE_PRIVATE)
        prefs.edit()
            .putLong("remaining_ms", trvanieMs)
            .putLong("last_checkpoint_elapsed", SystemClock.elapsedRealtime())
            .putBoolean("is_locked", trvanieMs > 0L)
            .apply()
    }}

    fun predlzZamok(context: Context, navyseMs: Long): Long {{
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
    }}

    fun zistiZostavajuciCas(context: Context): Long {{
        val prefs = context.getSharedPreferences(NASTAVENIA, Context.MODE_PRIVATE)
        if (!prefs.getBoolean("is_locked", false)) return 0L

        val ulozene = prefs.getLong("remaining_ms", 0L)
        if (ulozene <= 0L) {{
            zrusZamok(context)
            return 0L
        }}

        val poslednyBod = prefs.getLong("last_checkpoint_elapsed", 0L)
        val teraz = SystemClock.elapsedRealtime()

        return if (teraz >= poslednyBod) {{
            val rozdiel = teraz - poslednyBod
            val novyZostatok = (ulozene - rozdiel).coerceAtLeast(0L)
            prefs.edit()
                .putLong("remaining_ms", novyZostatok)
                .putLong("last_checkpoint_elapsed", teraz)
                .putBoolean("is_locked", novyZostatok > 0L)
                .apply()
            novyZostatok
        }} else {{
            prefs.edit().putLong("last_checkpoint_elapsed", teraz).apply()
            ulozene
        }}
    }}

    fun zoznamOkien(context: Context): List<String> {{
        val surove = context.getSharedPreferences(NASTAVENIA, Context.MODE_PRIVATE).getString(KLUC_OKNA, "") ?: ""
        return surove.split("\\n").map {{ it.trim() }}.filter {{ it.isNotEmpty() }}
    }}

    fun ulozOkna(context: Context, okna: List<String>) {{
        val ciste = okna.map {{ it.trim() }}.filter {{ it.isNotEmpty() }}.distinct()
        context.getSharedPreferences(NASTAVENIA, Context.MODE_PRIVATE)
            .edit().putString(KLUC_OKNA, ciste.joinToString("\\n")).apply()
    }}

    fun poRestarte(context: Context) {{
        val prefs = context.getSharedPreferences(NASTAVENIA, Context.MODE_PRIVATE)
        if (prefs.getBoolean("is_locked", false)) {{
            prefs.edit().putLong("last_checkpoint_elapsed", SystemClock.elapsedRealtime()).apply()
        }}
    }}

    fun zrusZamok(context: Context) {{
        context.getSharedPreferences(NASTAVENIA, Context.MODE_PRIVATE)
            .edit().putLong("remaining_ms", 0L).putBoolean("is_locked", false).apply()
    }}
}}""")

    zapis(f"{kt}/RestartPrijimac.kt", f"""package {BALIK}

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent

class RestartPrijimac : BroadcastReceiver() {{
    override fun onReceive(context: Context, intent: Intent?) {{
        if (intent?.action == Intent.ACTION_BOOT_COMPLETED ||
            intent?.action == Intent.ACTION_LOCKED_BOOT_COMPLETED) {{
            Casovac.poRestarte(context)
        }}
    }}
}}""")

    zapis(f"{kt}/SpravcaZariadenia.kt", f"""package {BALIK}

import android.app.admin.DeviceAdminReceiver
import android.content.Context
import android.content.Intent

class SpravcaZariadenia : DeviceAdminReceiver() {{
    override fun onDisableRequested(context: Context, intent: Intent): CharSequence {{
        if (Casovac.zistiZostavajuciCas(context) > 0L) {{
            return "DNS Locker je momentálne uzamknutý až do vypršania odpočtu."
        }}
        return "Ochrana proti odinštalovaniu bude vypnutá."
    }}
}}""")

    zapis(f"{kt}/BlokatorSluzba.kt", f"""package {BALIK}

import android.accessibilityservice.AccessibilityService
import android.content.Intent
import android.os.SystemClock
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo

class BlokatorSluzba : AccessibilityService() {{

    companion object {{
        @Volatile
        var beziSluzba: Boolean = false
    }}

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

    override fun onServiceConnected() {{
        super.onServiceConnected()
        beziSluzba = true
    }}

    override fun onUnbind(intent: Intent?): Boolean {{
        beziSluzba = false
        return super.onUnbind(intent)
    }}

    override fun onDestroy() {{
        beziSluzba = false
        super.onDestroy()
    }}

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {{
        beziSluzba = true
        if (Casovac.zistiZostavajuciCas(this) <= 0L) {{
            pocetZasahov = 0
            return
        }}

        val balikUdalosti = event?.packageName?.toString() ?: ""
        val vlastneOkna = Casovac.zoznamOkien(this).map {{ it.lowercase() }}.filter {{ it.isNotEmpty() }}

        val texty = mutableListOf<String>()
        val idcka = mutableListOf<String>()
        var maVstup = false
        var cielovyBalik = jeCielovyBalik(balikUdalosti)

        event?.text?.forEach {{ cs ->
            val t = cs?.toString()?.trim()
            if (!t.isNullOrEmpty()) texty.add(t.lowercase())
        }}

        try {{
            for (okno in windows) {{
                val koren = okno.root ?: continue
                val pkg = koren.packageName?.toString() ?: ""
                if (pkg == packageName) continue
                if (jeCielovyBalik(pkg) || vlastneOkna.isNotEmpty()) {{
                    cielovyBalik = true
                    if (precitajOkno(koren, texty, idcka)) maVstup = true
                }}
            }}
        }} catch (_: Exception) {{}}

        try {{
            rootInActiveWindow?.let {{ aktivne ->
                val pkg = aktivne.packageName?.toString() ?: ""
                if (pkg != packageName && (jeCielovyBalik(pkg) || vlastneOkna.isNotEmpty())) {{
                    cielovyBalik = true
                    if (precitajOkno(aktivne, texty, idcka)) maVstup = true
                }}
            }}
        }} catch (_: Exception) {{}}

        if (!cielovyBalik || (texty.isEmpty() && idcka.isEmpty())) return

        val spojenyText = texty.joinToString(" | ")
        val spojeneId = idcka.joinToString(" | ")

        val zhodaDns = dnsSlova.any {{ spojenyText.contains(it) }}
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
            (spojenyText.contains("dns locker") && ochranaSlova.any {{ spojenyText.contains(it) }})

        val zhodaVlastne = vlastneOkna.any {{ slovo ->
            spojenyText.contains(slovo) || balikUdalosti.lowercase().contains(slovo)
        }}

        if (zhodaDns || zhodaId || jeDnsDialog || jeOchranaOkno || zhodaVlastne) {{
            val teraz = SystemClock.elapsedRealtime()
            if (teraz - poslednyZasah > 140L) {{
                pocetZasahov = if (teraz - poslednyZasah < 1200L) pocetZasahov + 1 else 1
                poslednyZasah = teraz
                if (pocetZasahov >= 3) {{
                    pocetZasahov = 0
                    performGlobalAction(GLOBAL_ACTION_HOME)
                }} else {{
                    performGlobalAction(GLOBAL_ACTION_BACK)
                }}
            }}
        }}
    }}

    private fun jeCielovyBalik(pkg: String): Boolean {{
        if (pkg.isEmpty() || pkg == packageName) return false
        return pkg == "android" ||
               pkg.contains("settings", true) ||
               pkg.contains("securitycenter", true) ||
               pkg.contains("networkstack", true) ||
               pkg.contains("permissioncontroller", true)
    }}

    private fun precitajOkno(
        koren: AccessibilityNodeInfo?,
        texty: MutableList<String>,
        idcka: MutableList<String>
    ): Boolean {{
        if (koren == null) return false
        var maPole = false
        val fronta = ArrayDeque<AccessibilityNodeInfo>()
        fronta.add(koren)
        var navstivene = 0

        while (fronta.isNotEmpty() && navstivene < 400 && texty.size < 160) {{
            val uzol = fronta.removeFirst()
            navstivene++
            if (uzol.isEditable) maPole = true

            val id = uzol.viewIdResourceName
            if (!id.isNullOrEmpty() && id !in idcka && idcka.size < 80) idcka.add(id)

            uzol.text?.toString()?.trim()?.lowercase()?.let {{
                if (it.isNotEmpty() && it !in texty) texty.add(it)
            }}
            uzol.contentDescription?.toString()?.trim()?.lowercase()?.let {{
                if (it.isNotEmpty() && it !in texty) texty.add(it)
            }}

            for (i in 0 until uzol.childCount) {{
                uzol.getChild(i)?.let {{ fronta.add(it) }}
            }}
        }}
        return maPole
    }}

    override fun onInterrupt() {{}}
}}""")

    zapis(f"{kt}/MainActivity.kt", f"""package {BALIK}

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

class MainActivity : FlutterActivity() {{
    private val KANAL = "com.dominik.dns_locker/native"

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {{
        super.configureFlutterEngine(flutterEngine)

        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, KANAL).setMethodCallHandler {{ call, result ->
            when (call.method) {{
                "ziskajStav" -> {{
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
                }}
                "ulozOkna" -> {{
                    val okna = call.argument<List<String>>("okna") ?: emptyList()
                    Casovac.ulozOkna(this, okna)
                    result.success(true)
                }}
                "spustiZamok" -> {{
                    val ms = (call.argument<Number>("trvanieMs"))?.toLong() ?: 0L
                    Casovac.spustiZamok(this, ms)
                    result.success(true)
                }}
                "predlzZamok" -> {{
                    val ms = (call.argument<Number>("navyseMs"))?.toLong() ?: 0L
                    result.success(Casovac.predlzZamok(this, ms))
                }}
                "stiahniAInstalujApk" -> {{
                    val url = call.argument<String>("url") ?: ""
                    if (url.isEmpty()) {{
                        result.error("CHYBA_URL", "Chýba odkaz na inštalačný súbor.", null)
                    }} else if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O && !packageManager.canRequestPackageInstalls()) {{
                        try {{
                            startActivity(Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES).apply {{
                                data = Uri.parse("package:$packageName")
                                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                            }})
                        }} catch (_: Exception) {{}}
                        result.error("NEZNAME_ZDROJE", "Povoľ inštaláciu neznámych aplikácií pre DNS Locker.", null)
                    }} else {{
                        stiahniAInstalujApk(url, result)
                    }}
                }}
                "otvorDnsNastavenia" -> {{
                    try {{ startActivity(Intent(Settings.ACTION_WIRELESS_SETTINGS)) }}
                    catch (_: Exception) {{ startActivity(Intent(Settings.ACTION_SETTINGS)) }}
                    result.success(true)
                }}
                "otvorPristupnost" -> {{
                    try {{ startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)) }}
                    catch (_: Exception) {{ startActivity(Intent(Settings.ACTION_SETTINGS)) }}
                    result.success(true)
                }}
                "otvorBateriu" -> {{
                    try {{
                        startActivity(Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS).apply {{
                            data = Uri.parse("package:$packageName")
                        }})
                    }} catch (_: Exception) {{ otvorDetailApky() }}
                    result.success(true)
                }}
                "otvorSpravcu" -> {{
                    try {{
                        val spravca = ComponentName(this, SpravcaZariadenia::class.java)
                        startActivity(Intent(DevicePolicyManager.ACTION_ADD_DEVICE_ADMIN).apply {{
                            putExtra(DevicePolicyManager.EXTRA_DEVICE_ADMIN, spravca)
                            putExtra(DevicePolicyManager.EXTRA_ADD_EXPLANATION, "Voliteľne bráni odinštalovaniu DNS Locker počas zámku.")
                        }})
                    }} catch (_: Exception) {{ otvorDetailApky() }}
                    result.success(true)
                }}
                "otvorAutostart" -> {{
                    try {{
                        startActivity(Intent().apply {{
                            component = ComponentName(
                                "com.miui.securitycenter",
                                "com.miui.permcenter.autostart.AutoStartManagementActivity"
                            )
                        }})
                    }} catch (_: Exception) {{ otvorDetailApky() }}
                    result.success(true)
                }}
                else -> result.notImplemented()
            }}
        }}
    }}

    private fun stiahniAInstalujApk(apkUrl: String, result: MethodChannel.Result) {{
        Thread {{
            try {{
                val priecinok = File(cacheDir, "updates").apply {{ if (!exists()) mkdirs() }}
                priecinok.listFiles()?.forEach {{ it.delete() }}
                val suborApk = File(priecinok, "dns_locker_aktualizacia.apk")

                var url = apkUrl
                var spojenie: HttpURLConnection
                var presmerovania = 0
                while (true) {{
                    spojenie = (URL(url).openConnection() as HttpURLConnection).apply {{
                        instanceFollowRedirects = false
                        connectTimeout = 20000
                        readTimeout = 45000
                        setRequestProperty("User-Agent", "DNS-Locker-Updater")
                    }}
                    val kod = spojenie.responseCode
                    if (kod in 301..308 && presmerovania < 8) {{
                        val kam = spojenie.getHeaderField("Location") ?: break
                        url = if (kam.startsWith("http")) kam else URL(URL(url), kam).toString()
                        presmerovania++
                        spojenie.disconnect()
                    }} else break
                }}

                if (spojenie.responseCode !in 200..299) throw Exception("Chyba HTTP ${{spojenie.responseCode}}")
                spojenie.inputStream.use {{ vstup ->
                    FileOutputStream(suborApk).use {{ vystup -> vstup.copyTo(vystup) }}
                }}
                spojenie.disconnect()

                runOnUiThread {{
                    val uri = FileProvider.getUriForFile(this, "$packageName.fileprovider", suborApk)
                    startActivity(Intent(Intent.ACTION_VIEW).apply {{
                        setDataAndType(uri, "application/vnd.android.package-archive")
                        addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_ACTIVITY_NEW_TASK)
                    }})
                    result.success(true)
                }}
            }} catch (e: Exception) {{
                runOnUiThread {{ result.error("CHYBA_STAHOVANIA", e.message, null) }}
            }}
        }}.start()
    }}

    private fun otvorDetailApky() {{
        try {{
            startActivity(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS).apply {{
                data = Uri.parse("package:$packageName")
            }})
        }} catch (_: Exception) {{ startActivity(Intent(Settings.ACTION_SETTINGS)) }}
    }}

    private fun jeAutostartZapnuty(): Boolean {{
        return try {{
            val ops = getSystemService(Context.APP_OPS_SERVICE) as AppOpsManager
            val metoda = ops.javaClass.getMethod("checkOpNoThrow", Int::class.javaPrimitiveType, Int::class.javaPrimitiveType, String::class.java)
            (metoda.invoke(ops, 10008, Process.myUid(), packageName) as Int) == AppOpsManager.MODE_ALLOWED
        }} catch (_: Exception) {{ false }}
    }}

    private fun jePristupnostZapnuta(): Boolean {{
        if (BlokatorSluzba.beziSluzba) return true
        try {{
            val am = getSystemService(Context.ACCESSIBILITY_SERVICE) as AccessibilityManager
            for (info in am.getEnabledAccessibilityServiceList(AccessibilityServiceInfo.FEEDBACK_ALL_MASK)) {{
                if (info.resolveInfo?.serviceInfo?.packageName == packageName || info.id.contains(packageName, true)) return true
            }}
        }} catch (_: Exception) {{}}
        val zapnute = Settings.Secure.getString(contentResolver, Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES) ?: return false
        val oddelovac = TextUtils.SimpleStringSplitter(':')
        oddelovac.setString(zapnute)
        while (oddelovac.hasNext()) {{
            val polozka = oddelovac.next()
            if (polozka.contains(packageName, true)) return true
        }}
        return false
    }}
}}""")

    # 5. Jednoduché slovenské Flutter súbory: texty.dart, obrazovky/hlavna.dart, obrazovky/nastavenia.dart, main.dart
    lib = f"{PROJEKT}/lib"

    zapis(f"{lib}/texty.dart", f"""class Texty {{
  static const String verzia = '{VERZIA}';
  static const String datum = '{DATUM}';
  static const String autor = '{AUTOR}';
  static const String repo = '{REPO}';

  static const Map<String, Map<String, String>> data = {{
    'sk': {{
      'nazov': 'DNS Locker',
      'stav_vlastne': 'Súkromné DNS aktívne',
      'stav_auto_nadpis': 'Automatické DNS',
      'stav_vypnute_nadpis': 'Súkromné DNS vypnuté',
      'stav_vypnute': 'Vypnuté',
      'stav_auto': 'Automaticky',
      'aktivne_v_systeme': 'Aktívne v systéme:',
      'otvorit_dns_tlacidlo': 'Nastaviť v mobile',
      'datum_popis': 'Zamknúť zmeny DNS do dátumu:',
      'vybrat_datum': 'Vybrať dátum a čas',
      'zamknut_tlacidlo': 'ZAMKNÚŤ DNS',
      'zostava_cas': 'Zostávajúci čas zámku:',
      'predlzit_1d': '+1 deň',
      'predlzit_7d': '+7 dní',
      'zamknute_poznamka': 'Počas odpočtu sú zamknuté prvky zosivené a nedajú sa prenastaviť.',
      'vlastne_okna_nadpis': 'Blokovať vlastné okno',
      'vlastne_okna_popis': 'Presný názov okna v systéme, ktoré sa má počas zámku zavrieť.',
      'vlastne_okna_napoveda': 'Napr. Možnosti pre vývojárov, VPN...',
      'pridat_tlacidlo': 'Pridať',
      'povolenia_nadpis': 'Povolenia a stav',
      'p1_nadpis': 'Služba prístupnosti (Potrebné)',
      'p1_popis': 'Zatvára Súkromné DNS, DNS Locker Ochranu a pridané okná počas zámku.',
      'p2_nadpis': 'Bez obmedzenia batérie (Voliteľné)',
      'p2_popis': 'Zabráni systému uspať DNS Locker na pozadí.',
      'p3_nadpis': 'Správca zariadenia (Voliteľné)',
      'p3_popis': 'Voliteľne bráni odinštalovaniu počas zámku.',
      'p4_nadpis': 'Automatické spustenie (Voliteľné)',
      'p4_popis': 'Povolí beh po reštarte telefónu (Poco / Xiaomi).',
      'stav_zapnute': 'Zapnuté',
      'stav_nezapnute': 'Nie je zapnuté',
      'varovanie_nadpis': 'Potvrdiť uzamknutie?',
      'varovanie_text': 'Až do vypršania odpočtu budú nastavenia Súkromného DNS zablokované.',
      'zrusit': 'Zrušiť',
      'potvrdit': 'Áno, zamknúť',
      'nastavenia': 'Nastavenia',
      'tmavy_rezim': 'Tmavý režim',
      'jazyk': 'Jazyk aplikácie',
      'kontrola_aktualizacie': 'Skontrolovať aktualizácie',
      'kontrola_aktualizacie_popis': 'Stiahnuť novú verziu z GitHubu',
      'aktualna_verzia': 'Máš najnovšiu verziu ({VERZIA}).',
      'dostupna_aktualizacia': 'Dostupná nová verzia',
      'aktualizovat_teraz': 'Aktualizovať teraz',
      'stahujem': 'Sťahujem aktualizáciu...',
      'chyba_aktualizacie': 'Nepodarilo sa overiť aktualizáciu.',
      'verzia': 'Verzia',
      'datum_vytvorenia': 'Dátum vytvorenia',
      'autor': 'Autor',
      'chyba_datum': 'Vyber budúci dátum a čas!',
      'chyba_pristupnost': 'Najprv zapni Službu prístupnosti (1. položka)!',
      'predlzene_oznam': 'Zámok bol predĺžený!',
    }},
    'cs': {{
      'nazov': 'DNS Locker',
      'stav_vlastne': 'Soukromé DNS aktivní',
      'stav_auto_nadpis': 'Automatické DNS',
      'stav_vypnute_nadpis': 'Soukromé DNS vypnuto',
      'stav_vypnute': 'Vypnuto',
      'stav_auto': 'Automaticky',
      'aktivne_v_systeme': 'Aktivní v systému:',
      'otvorit_dns_tlacidlo': 'Nastavit v mobilu',
      'datum_popis': 'Zamknout změny DNS do data:',
      'vybrat_datum': 'Vybrat datum a čas',
      'zamknut_tlacidlo': 'ZAMKNOUT DNS',
      'zostava_cas': 'Zbývající čas zámku:',
      'predlzit_1d': '+1 den',
      'predlzit_7d': '+7 dní',
      'zamknute_poznamka': 'Během odpočtu jsou zamčené prvky zašedlé a nelze je přenastavit.',
      'vlastne_okna_nadpis': 'Blokovat vlastní okno',
      'vlastne_okna_popis': 'Přesný název okna v systému, které se má během zámku zavřít.',
      'vlastne_okna_napoveda': 'Např. Možnosti pro vývojáře, VPN...',
      'pridat_tlacidlo': 'Přidat',
      'povolenia_nadpis': 'Oprávnění a stav',
      'p1_nadpis': 'Služba přístupnosti (Potřebné)',
      'p1_popis': 'Zavírá Soukromé DNS a přidaná okna během zámku.',
      'p2_nadpis': 'Bez omezení baterie (Volitelné)',
      'p2_popis': 'Zabrání systému uspat DNS Locker na pozadí.',
      'p3_nadpis': 'Správce zařízení (Volitelné)',
      'p3_popis': 'Volitelně brání odinstalaci během zámku.',
      'p4_nadpis': 'Automatické spuštění (Volitelné)',
      'p4_popis': 'Povolí běh po restartu telefonu (Poco / Xiaomi).',
      'stav_zapnute': 'Zapnuto',
      'stav_nezapnute': 'Není zapnututo',
      'varovanie_nadpis': 'Potvrdit uzamčení?',
      'varovanie_text': 'Až do vypršení odpočtu budou nastavení Soukromého DNS zablokována.',
      'zrusit': 'Zrušit',
      'potvrdit': 'Ano, zamknout',
      'nastavenia': 'Nastavení',
      'tmavy_rezim': 'Tmavý režim',
      'jazyk': 'Jazyk aplikace',
      'kontrola_aktualizacie': 'Zkontrolovat aktualizace',
      'kontrola_aktualizacie_popis': 'Stáhnout novou verzi z GitHubu',
      'aktualna_verzia': 'Máš nejnovější verzi ({VERZIA}).',
      'dostupna_aktualizacia': 'Dostupná nová verze',
      'aktualizovat_teraz': 'Aktualizovat nyní',
      'stahujem': 'Stahuji aktualizaci...',
      'chyba_aktualizacie': 'Nepodařilo se ověřit aktualizaci.',
      'verzia': 'Verze',
      'datum_vytvorenia': 'Datum vytvoření',
      'autor': 'Autor',
      'chyba_datum': 'Vyber budoucí datum a čas!',
      'chyba_pristupnost': 'Nejprve zapni Službu přístupnosti (1. položka)!',
      'predlzene_oznam': 'Zámek byl prodloužen!',
    }},
    'pl': {{
      'nazov': 'DNS Locker',
      'stav_vlastne': 'Prywatny DNS aktywny',
      'stav_auto_nadpis': 'Automatyczny DNS',
      'stav_vypnute_nadpis': 'Prywatny DNS wyłączony',
      'stav_vypnute': 'Wyłączony',
      'stav_auto': 'Automatycznie',
      'aktivne_v_systeme': 'Aktywny w systemie:',
      'otvorit_dns_tlacidlo': 'Ustaw w telefonie',
      'datum_popis': 'Zablokuj zmiany DNS do daty:',
      'vybrat_datum': 'Wybierz datę i godzinę',
      'zamknut_tlacidlo': 'ZABLOKUJ DNS',
      'zostava_cas': 'Pozostały czas blokady:',
      'predlzit_1d': '+1 dzień',
      'predlzit_7d': '+7 dni',
      'zamknute_poznamka': 'Podczas odliczania zablokowane elementy są wyszarzone.',
      'vlastne_okna_nadpis': 'Zablokuj własne okno',
      'vlastne_okna_popis': 'Dokładna nazwa okna w systemie do zamknięcia podczas blokady.',
      'vlastne_okna_napoveda': 'Np. Opcje programistyczne, VPN...',
      'pridat_tlacidlo': 'Dodaj',
      'povolenia_nadpis': 'Uprawnienia i status',
      'p1_nadpis': 'Ułatwienia dostępu (Wymagane)',
      'p1_popis': 'Zamyka Prywatny DNS i wybrane okna podczas blokady.',
      'p2_nadpis': 'Bez ograniczeń baterii (Opcjonalne)',
      'p2_popis': 'Zapobiega usypianiu aplikacji w tle.',
      'p3_nadpis': 'Administrator urządzenia (Opcjonalne)',
      'p3_popis': 'Opcjonalnie blokuje odinstalowanie podczas blokady.',
      'p4_nadpis': 'Autostart (Opcjonalne)',
      'p4_popis': 'Utrzymuje ochronę po restarcie telefonu.',
      'stav_zapnute': 'Włączone',
      'stav_nezapnute': 'Nie włączono',
      'varovanie_nadpis': 'Potwierdzić blokadę?',
      'varovanie_text': 'Do końca odliczania ustawienia Prywatnego DNS będą zablokowane.',
      'zrusit': 'Anuluj',
      'potvrdit': 'Tak, zablokuj',
      'nastavenia': 'Ustawienia',
      'tmavy_rezim': 'Tryb ciemny',
      'jazyk': 'Jazyk aplikacji',
      'kontrola_aktualizacie': 'Sprawdź aktualizacje',
      'kontrola_aktualizacie_popis': 'Pobierz nową wersję z GitHuba',
      'aktualna_verzia': 'Masz najnowszą wersję ({VERZIA}).',
      'dostupna_aktualizacia': 'Dostępna nowa wersja',
      'aktualizovat_teraz': 'Aktualizuj teraz',
      'stahujem': 'Pobieranie aktualizacji...',
      'chyba_aktualizacie': 'Nie udało się sprawdzić aktualizacji.',
      'verzia': 'Wersja',
      'datum_vytvorenia': 'Data utworzenia',
      'autor': 'Autor',
      'chyba_datum': 'Wybierz przyszłą datę i godzinę!',
      'chyba_pristupnost': 'Najpierw włącz Ułatwienia dostępu (1. pozycja)!',
      'predlzene_oznam': 'Blokada została przedłużona!',
    }},
    'hu': {{
      'nazov': 'DNS Locker',
      'stav_vlastne': 'Privát DNS aktív',
      'stav_auto_nadpis': 'Automatikus DNS',
      'stav_vypnute_nadpis': 'Privát DNS kikapcsolva',
      'stav_vypnute': 'Kikapcsolva',
      'stav_auto': 'Automatikus',
      'aktivne_v_systeme': 'Rendszerben aktív:',
      'otvorit_dns_tlacidlo': 'Beállítás a telefonon',
      'datum_popis': 'DNS módosítás zárolása eddig:',
      'vybrat_datum': 'Dátum és idő kiválasztása',
      'zamknut_tlacidlo': 'DNS ZÁROLÁSA',
      'zostava_cas': 'Hátralévő zárolási idő:',
      'predlzit_1d': '+1 nap',
      'predlzit_7d': '+7 nap',
      'zamknute_poznamka': 'A visszaszámlálás alatt a zárolt elemek szürkítve vannak.',
      'vlastne_okna_nadpis': 'Egyéni ablak tiltása',
      'vlastne_okna_popis': 'A rendszerablak pontos neve, amelyet zárolás alatt be kell zárni.',
      'vlastne_okna_napoveda': 'Pl. Fejlesztői beállítások, VPN...',
      'pridat_tlacidlo': 'Hozzáadás',
      'povolenia_nadpis': 'Engedélyek és állapot',
      'p1_nadpis': 'Kisegítő lehetőségek (Szükséges)',
      'p1_popis': 'Bezárja a Privát DNS és a megadott ablakokat zárolás alatt.',
      'p2_nadpis': 'Akkumulátor-korlátozás nélkül (Opcionális)',
      'p2_popis': 'Megakadályozza az alkalmazás altatását a háttérben.',
      'p3_nadpis': 'Eszközrendszergazda (Opcionális)',
      'p3_popis': 'Opcionálisan védi az alkalmazást az eltávolítástól.',
      'p4_nadpis': 'Automatikus indítás (Opcionális)',
      'p4_popis': 'Újraindítás után is aktív marad (Poco / Xiaomi).',
      'stav_zapnute': 'Bekapcsolva',
      'stav_nezapnute': 'Nincs bekapcsolva',
      'varovanie_nadpis': 'Zárolás megerősítése?',
      'varovanie_text': 'A visszaszámlálás végéig a Privát DNS beállításai zárolva lesznek.',
      'zrusit': 'Mégse',
      'potvrdit': 'Igen, zárolás',
      'nastavenia': 'Beállítások',
      'tmavy_rezim': 'Sötét mód',
      'jazyk': 'Alkalmazás nyelve',
      'kontrola_aktualizacie': 'Frissítések keresése',
      'kontrola_aktualizacie_popis': 'Új verzió letöltése GitHubról',
      'aktualna_verzia': 'A legújabb verziót használod ({VERZIA}).',
      'dostupna_aktualizacia': 'Új verzió érhető el',
      'aktualizovat_teraz': 'Frissítés most',
      'stahujem': 'Frissítés letöltése...',
      'chyba_aktualizacie': 'Nem sikerült ellenőrizni a frissítést.',
      'verzia': 'Verzió',
      'datum_vytvorenia': 'Létrehozás dátuma',
      'autor': 'Készítő',
      'chyba_datum': 'Válassz jövőbeli dátumot és időt!',
      'chyba_pristupnost': 'Előbb kapcsold be a Kisegítő lehetőségeket (1. pont)!',
      'predlzene_oznam': 'A zárolás meghosszabbítva!',
    }},
    'en': {{
      'nazov': 'DNS Locker',
      'stav_vlastne': 'Private DNS active',
      'stav_auto_nadpis': 'Automatic DNS',
      'stav_vypnute_nadpis': 'Private DNS off',
      'stav_vypnute': 'Off',
      'stav_auto': 'Automatic',
      'aktivne_v_systeme': 'Active in system:',
      'otvorit_dns_tlacidlo': 'Open DNS settings',
      'datum_popis': 'Lock DNS changes until:',
      'vybrat_datum': 'Select date and time',
      'zamknut_tlacidlo': 'LOCK DNS',
      'zostava_cas': 'Remaining lock time:',
      'predlzit_1d': '+1 day',
      'predlzit_7d': '+7 days',
      'zamknute_poznamka': 'Locked controls are greyed out until the timer finishes.',
      'vlastne_okna_nadpis': 'Block custom window',
      'vlastne_okna_popis': 'Exact window title to close automatically while locked.',
      'vlastne_okna_napoveda': 'E.g. Developer options, VPN...',
      'pridat_tlacidlo': 'Add',
      'povolenia_nadpis': 'Permissions & status',
      'p1_nadpis': 'Accessibility Service (Required)',
      'p1_popis': 'Closes Private DNS and blocked windows while locked.',
      'p2_nadpis': 'Unrestricted battery (Optional)',
      'p2_popis': 'Prevents the system from killing DNS Locker in background.',
      'p3_nadpis': 'Device Admin (Optional)',
      'p3_popis': 'Optionally prevents uninstalling while locked.',
      'p4_nadpis': 'Autostart (Optional)',
      'p4_popis': 'Keeps protection active after reboot (Poco / Xiaomi).',
      'stav_zapnute': 'Enabled',
      'stav_nezapnute': 'Not enabled',
      'varovanie_nadpis': 'Confirm lock?',
      'varovanie_text': 'Private DNS settings will be blocked until the countdown finishes.',
      'zrusit': 'Cancel',
      'potvrdit': 'Yes, lock',
      'nastavenia': 'Settings',
      'tmavy_rezim': 'Dark mode',
      'jazyk': 'App language',
      'kontrola_aktualizacie': 'Check for updates',
      'kontrola_aktualizacie_popis': 'Download latest version from GitHub',
      'aktualna_verzia': 'You have the latest version ({VERZIA}).',
      'dostupna_aktualizacia': 'New version available',
      'aktualizovat_teraz': 'Update now',
      'stahujem': 'Downloading update...',
      'chyba_aktualizacie': 'Failed to check for updates.',
      'verzia': 'Version',
      'datum_vytvorenia': 'Build date',
      'autor': 'Author',
      'chyba_datum': 'Select a future date and time!',
      'chyba_pristupnost': 'Enable Accessibility Service (1st item) first!',
      'predlzene_oznam': 'Lock extended!',
    }},
  }};
}}""")

    zapis(f"{lib}/obrazovky/nastavenia.dart", """import 'dart:convert';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../texty.dart';

class ObrazovkaNastavenia extends StatefulWidget {
  final String jazyk;
  final bool tmavyRezim;
  final ValueChanged<String> priZmeneJazyka;
  final ValueChanged<bool> priZmeneTemy;

  const ObrazovkaNastavenia({
    super.key,
    required this.jazyk,
    required this.tmavyRezim,
    required this.priZmeneJazyka,
    required this.priZmeneTemy,
  });

  @override
  State<ObrazovkaNastavenia> createState() => _ObrazovkaNastaveniaState();
}

class _ObrazovkaNastaveniaState extends State<ObrazovkaNastavenia> {
  static const _kanal = MethodChannel('com.dominik.dns_locker/native');
  late String _jazyk;
  late bool _tmavy;
  bool _kontrolujem = false;
  bool _stahujem = false;

  @override
  void initState() {
    super.initState();
    _jazyk = widget.jazyk;
    _tmavy = widget.tmavyRezim;
  }

  String t(String kluc) => Texty.data[_jazyk]?[kluc] ?? Texty.data['sk']![kluc]!;

  bool _jeNovsia(String vzdialena, String lokalna) {
    final v = vzdialena.replaceAll(RegExp(r'[^0-9.]'), '').split('.');
    final l = lokalna.replaceAll(RegExp(r'[^0-9.]'), '').split('.');
    for (int i = 0; i < 3; i++) {
      final vv = i < v.length ? (int.tryParse(v[i]) ?? 0) : 0;
      final lv = i < l.length ? (int.tryParse(l[i]) ?? 0) : 0;
      if (vv > lv) return true;
      if (vv < lv) return false;
    }
    return false;
  }

  Future<void> _skontrolujAktualizacie() async {
    if (_kontrolujem || _stahujem) return;
    setState(() => _kontrolujem = true);
    try {
      final klient = HttpClient()..connectionTimeout = const Duration(seconds: 10);
      final poziadavka = await klient.getUrl(Uri.parse('https://api.github.com/repos/${Texty.repo}/releases/latest'));
      poziadavka.headers.set('User-Agent', 'DNS-Locker-App');
      final odpoved = await poziadavka.close();
      final telo = await odpoved.transform(utf8.decoder).join();
      klient.close();

      if (odpoved.statusCode != 200) throw Exception('HTTP ${odpoved.statusCode}');
      final json = jsonDecode(telo) as Map<String, dynamic>;
      final tag = (json['tag_name'] ?? '').toString().replaceFirst('v', '');
      final subory = (json['assets'] as List<dynamic>?) ?? [];
      String? odkazApk;
      for (final s in subory) {
        final nazov = (s['name'] ?? '').toString();
        if (nazov.endsWith('.apk')) {
          odkazApk = s['browser_download_url']?.toString();
          break;
        }
      }

      if (!mounted) return;
      if (_jeNovsia(tag, Texty.verzia) && odkazApk != null) {
        showDialog(
          context: context,
          builder: (ctx) => AlertDialog(
            title: Text('${t('dostupna_aktualizacia')}: v$tag'),
            actions: [
              TextButton(onPressed: () => Navigator.pop(ctx), child: Text(t('zrusit'))),
              FilledButton(
                onPressed: () {
                  Navigator.pop(ctx);
                  _nainstalujApk(odkazApk!);
                },
                child: Text(t('aktualizovat_teraz')),
              ),
            ],
          ),
        );
      } else {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t('aktualna_verzia'))));
      }
    } catch (_) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t('chyba_aktualizacie'))));
      }
    } finally {
      if (mounted) setState(() => _kontrolujem = false);
    }
  }

  Future<void> _nainstalujApk(String url) async {
    setState(() => _stahujem = true);
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t('stahujem'))));
    try {
      await _kanal.invokeMethod('stiahniAInstalujApk', {'url': url});
    } on PlatformException catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.message ?? t('chyba_aktualizacie'))));
      }
    } finally {
      if (mounted) setState(() => _stahujem = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(t('nastavenia'))),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          SwitchListTile(
            title: Text(t('tmavy_rezim')),
            value: _tmavy,
            onChanged: (v) {
              setState(() => _tmavy = v);
              widget.priZmeneTemy(v);
            },
          ),
          ListTile(
            title: Text(t('jazyk')),
            trailing: DropdownButton<String>(
              value: _jazyk,
              items: const [
                DropdownMenuItem(value: 'sk', child: Text('Slovenčina')),
                DropdownMenuItem(value: 'cs', child: Text('Čeština')),
                DropdownMenuItem(value: 'pl', child: Text('Polski')),
                DropdownMenuItem(value: 'hu', child: Text('Magyar')),
                DropdownMenuItem(value: 'en', child: Text('English')),
              ],
              onChanged: (v) {
                if (v != null) {
                  setState(() => _jazyk = v);
                  widget.priZmeneJazyka(v);
                }
              },
            ),
          ),
          const Divider(),
          ListTile(
            leading: const Icon(Icons.system_update),
            title: Text(t('kontrola_aktualizacie')),
            subtitle: Text(t('kontrola_aktualizacie_popis')),
            trailing: (_kontrolujem || _stahujem)
                ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2))
                : const Icon(Icons.chevron_right),
            onTap: _skontrolujAktualizacie,
          ),
          const Divider(),
          ListTile(title: Text(t('verzia')), trailing: const Text(Texty.verzia)),
          ListTile(title: Text(t('datum_vytvorenia')), trailing: const Text(Texty.datum)),
          ListTile(title: Text(t('autor')), trailing: const Text(Texty.autor)),
        ],
      ),
    );
  }
}""")

    zapis(f"{lib}/obrazovky/hlavna.dart", """import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../texty.dart';
import 'nastavenia.dart';

class ObrazovkaHlavna extends StatefulWidget {
  final String jazyk;
  final bool tmavyRezim;
  final ValueChanged<String> priZmeneJazyka;
  final ValueChanged<bool> priZmeneTemy;

  const ObrazovkaHlavna({
    super.key,
    required this.jazyk,
    required this.tmavyRezim,
    required this.priZmeneJazyka,
    required this.priZmeneTemy,
  });

  @override
  State<ObrazovkaHlavna> createState() => _ObrazovkaHlavnaState();
}

class _ObrazovkaHlavnaState extends State<ObrazovkaHlavna> with WidgetsBindingObserver {
  static const _kanal = MethodChannel('com.dominik.dns_locker/native');

  String _rezimDns = 'opportunistic';
  String _hostDns = '';
  bool _pristupnostOk = false;
  bool _bateriaOk = false;
  bool _spravcaOk = false;
  bool _autostartOk = false;
  List<String> _vlastneOkna = [];
  DateTime? _cielovyDatum;

  final ValueNotifier<int> _zostavaMs = ValueNotifier<int>(0);
  final TextEditingController _oknoPole = TextEditingController();
  Timer? _tikac;

  String t(String kluc) => Texty.data[widget.jazyk]?[kluc] ?? Texty.data['sk']![kluc]!;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _obnovStav();
    _tikac = Timer.periodic(const Duration(seconds: 1), (_) {
      if (_zostavaMs.value > 0) {
        final dalsi = _zostavaMs.value - 1000;
        if (dalsi <= 0) {
          _zostavaMs.value = 0;
          _obnovStav();
        } else {
          _zostavaMs.value = dalsi;
        }
      }
    });
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _tikac?.cancel();
    _zostavaMs.dispose();
    _oknoPole.dispose();
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) _obnovStav();
  }

  Future<void> _obnovStav() async {
    try {
      final odpoved = await _kanal.invokeMapMethod<String, dynamic>('ziskajStav');
      if (odpoved != null && mounted) {
        setState(() {
          _rezimDns = (odpoved['rezimDns'] ?? 'opportunistic').toString();
          _hostDns = (odpoved['hostDns'] ?? '').toString();
          _pristupnostOk = odpoved['pristupnostOk'] == true;
          _bateriaOk = odpoved['bateriaOk'] == true;
          _spravcaOk = odpoved['spravcaOk'] == true;
          _autostartOk = odpoved['autostartOk'] == true;
          _vlastneOkna = ((odpoved['vlastneOkna'] as List<dynamic>?) ?? []).map((e) => e.toString()).toList();
        });
        _zostavaMs.value = (odpoved['zostavaMs'] as num?)?.toInt() ?? 0;
      }
    } catch (_) {}
  }

  Future<void> _vyberDatum() async {
    final teraz = DateTime.now();
    final d = await showDatePicker(
      context: context,
      initialDate: teraz.add(const Duration(days: 1)),
      firstDate: teraz,
      lastDate: teraz.add(const Duration(days: 3650)),
    );
    if (d == null || !mounted) return;
    final c = await showTimePicker(context: context, initialTime: TimeOfDay.fromDateTime(teraz));
    if (c == null || !mounted) return;
    setState(() {
      _cielovyDatum = DateTime(d.year, d.month, d.day, c.hour, c.minute);
    });
  }

  Future<void> _potvrdAZamkni() async {
    if (!_pristupnostOk) {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t('chyba_pristupnost'))));
      return;
    }
    if (_cielovyDatum == null || !_cielovyDatum!.isAfter(DateTime.now())) {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t('chyba_datum'))));
      return;
    }

    final suhlas = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(t('varovanie_nadpis')),
        content: Text(t('varovanie_text')),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: Text(t('zrusit'))),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), child: Text(t('potvrdit'))),
        ],
      ),
    );

    if (suhlas == true) {
      final ms = _cielovyDatum!.difference(DateTime.now()).inMilliseconds;
      await _kanal.invokeMethod('spustiZamok', {'trvanieMs': ms});
      await _obnovStav();
    }
  }

  Future<void> _predlz(Duration d) async {
    final vysledok = await _kanal.invokeMethod<num>('predlzZamok', {'navyseMs': d.inMilliseconds});
    if (vysledok != null) {
      _zostavaMs.value = vysledok.toInt();
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t('predlzene_oznam'))));
      }
    }
  }

  Future<void> _pridajOkno() async {
    final text = _oknoPole.text.trim();
    if (text.isEmpty) return;
    final aktualizovane = [..._vlastneOkna, text];
    await _kanal.invokeMethod('ulozOkna', {'okna': aktualizovane});
    _oknoPole.clear();
    await _obnovStav();
  }

  Future<void> _odoberOkno(String polozka) async {
    final aktualizovane = _vlastneOkna.where((w) => w != polozka).toList();
    await _kanal.invokeMethod('ulozOkna', {'okna': aktualizovane});
    await _obnovStav();
  }

  String _formatujCas(int ms) {
    final spoluSek = ms ~/ 1000;
    final d = spoluSek ~/ 86400;
    final h = (spoluSek % 86400) ~/ 3600;
    final m = (spoluSek % 3600) ~/ 60;
    final s = spoluSek % 60;
    final hh = h.toString().padLeft(2, '0');
    final mm = m.toString().padLeft(2, '0');
    final ss = s.toString().padLeft(2, '0');
    return d > 0 ? '${d}d $hh:$mm:$ss' : '$hh:$mm:$ss';
  }

  @override
  Widget build(BuildContext context) {
    final jeVlastneDns = _rezimDns == 'hostname' && _hostDns.isNotEmpty;
    final nadpisStavuDns = jeVlastneDns
        ? t('stav_vlastne')
        : (_rezimDns == 'off' ? t('stav_vypnute_nadpis') : t('stav_auto_nadpis'));
    final hodnotaDns = jeVlastneDns
        ? _hostDns
        : (_rezimDns == 'off' ? t('stav_vypnute') : t('stav_auto'));

    return Scaffold(
      appBar: AppBar(
        title: Text(t('nazov')),
        actions: [
          IconButton(
            icon: const Icon(Icons.settings),
            onPressed: () => Navigator.push(
              context,
              MaterialPageRoute(
                builder: (_) => ObrazovkaNastavenia(
                  jazyk: widget.jazyk,
                  tmavyRezim: widget.tmavyRezim,
                  priZmeneJazyka: widget.priZmeneJazyka,
                  priZmeneTemy: widget.priZmeneTemy,
                ),
              ),
            ).then((_) => _obnovStav()),
          ),
        ],
      ),
      body: ValueListenableBuilder<int>(
        valueListenable: _zostavaMs,
        builder: (context, zostava, _) {
          final jeZamknute = zostava > 0;

          return ListView(
            padding: const EdgeInsets.all(16),
            children: [
              // Karta stavu DNS (zosivie počas zámku, lebo sa nedá prenastaviť)
              Opacity(
                opacity: jeZamknute ? 0.55 : 1.0,
                child: Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Icon(
                              jeVlastneDns ? Icons.verified_user : Icons.shield_outlined,
                              color: jeVlastneDns ? Colors.green : Colors.orange,
                            ),
                            const SizedBox(width: 10),
                            Expanded(
                              child: Text(
                                nadpisStavuDns,
                                style: const TextStyle(fontSize: 17, fontWeight: FontWeight.bold),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 8),
                        Text('${t('aktivne_v_systeme')} $hodnotaDns'),
                        const SizedBox(height: 12),
                        OutlinedButton.icon(
                          onPressed: jeZamknute ? null : () => _kanal.invokeMethod('otvorDnsNastavenia'),
                          icon: const Icon(Icons.open_in_new),
                          label: Text(t('otvorit_dns_tlacidlo')),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
              const SizedBox(height: 12),

              // Karta zámku / odpočtu
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: jeZamknute
                      ? Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(t('zostava_cas'), style: const TextStyle(fontWeight: FontWeight.w600)),
                            const SizedBox(height: 6),
                            Text(
                              _formatujCas(zostava),
                              style: const TextStyle(fontSize: 32, fontWeight: FontWeight.bold),
                            ),
                            const SizedBox(height: 8),
                            Text(t('zamknute_poznamka'), style: Theme.of(context).textTheme.bodySmall),
                            const SizedBox(height: 12),
                            Row(
                              children: [
                                Expanded(
                                  child: OutlinedButton(
                                    onPressed: () => _predlz(const Duration(days: 1)),
                                    child: Text(t('predlzit_1d')),
                                  ),
                                ),
                                const SizedBox(width: 8),
                                Expanded(
                                  child: OutlinedButton(
                                    onPressed: () => _predlz(const Duration(days: 7)),
                                    child: Text(t('predlzit_7d')),
                                  ),
                                ),
                              ],
                            ),
                          ],
                        )
                      : Column(
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            Text(t('datum_popis'), style: const TextStyle(fontWeight: FontWeight.w600)),
                            const SizedBox(height: 10),
                            OutlinedButton.icon(
                              onPressed: _vyberDatum,
                              icon: const Icon(Icons.calendar_today),
                              label: Text(
                                _cielovyDatum == null
                                    ? t('vybrat_datum')
                                    : '${_cielovyDatum!.day}.${_cielovyDatum!.month}.${_cielovyDatum!.year} ${_cielovyDatum!.hour.toString().padLeft(2, '0')}:${_cielovyDatum!.minute.toString().padLeft(2, '0')}',
                              ),
                            ),
                            const SizedBox(height: 12),
                            FilledButton.icon(
                              onPressed: _potvrdAZamkni,
                              icon: const Icon(Icons.lock),
                              label: Text(t('zamknut_tlacidlo')),
                            ),
                          ],
                        ),
                ),
              ),
              const SizedBox(height: 12),

              // Blokovanie vlastného okna (počas zámku sa dajú okná len pridať, nie odobrať)
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(t('vlastne_okna_nadpis'), style: const TextStyle(fontWeight: FontWeight.bold)),
                      const SizedBox(height: 4),
                      Text(t('vlastne_okna_popis'), style: Theme.of(context).textTheme.bodySmall),
                      const SizedBox(height: 10),
                      Row(
                        children: [
                          Expanded(
                            child: TextField(
                              controller: _oknoPole,
                              decoration: InputDecoration(
                                hintText: t('vlastne_okna_napoveda'),
                                border: const OutlineInputBorder(),
                                isDense: true,
                              ),
                            ),
                          ),
                          const SizedBox(width: 8),
                          FilledButton(onPressed: _pridajOkno, child: Text(t('pridat_tlacidlo'))),
                        ],
                      ),
                      if (_vlastneOkna.isNotEmpty) ...[
                        const SizedBox(height: 10),
                        Wrap(
                          spacing: 8,
                          children: _vlastneOkna.map((w) {
                            return Opacity(
                              opacity: jeZamknute ? 0.6 : 1.0,
                              child: Chip(
                                label: Text(w),
                                onDeleted: jeZamknute ? null : () => _odoberOkno(w),
                              ),
                            );
                          }).toList(),
                        ),
                      ],
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 16),

              // Povolenia a stav (aktívne ochranné prvky zosivejú počas zámku)
              Text(t('povolenia_nadpis'), style: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
              const SizedBox(height: 8),
              _kartaPovolenia(t('p1_nadpis'), t('p1_popis'), _pristupnostOk, jeZamknute && _pristupnostOk, () => _kanal.invokeMethod('otvorPristupnost')),
              _kartaPovolenia(t('p2_nadpis'), t('p2_popis'), _bateriaOk, jeZamknute && _bateriaOk, () => _kanal.invokeMethod('otvorBateriu')),
              _kartaPovolenia(t('p3_nadpis'), t('p3_popis'), _spravcaOk, jeZamknute && _spravcaOk, () => _kanal.invokeMethod('otvorSpravcu')),
              _kartaPovolenia(t('p4_nadpis'), t('p4_popis'), _autostartOk, jeZamknute && _autostartOk, () => _kanal.invokeMethod('otvorAutostart')),
            ],
          );
        },
      ),
    );
  }

  Widget _kartaPovolenia(String nadpis, String popis, bool ok, bool zosivene, VoidCallback priKliknuti) {
    return Opacity(
      opacity: zosivene ? 0.5 : 1.0,
      child: Card(
        child: ListTile(
          title: Text(nadpis),
          subtitle: Text(popis),
          trailing: Text(
            ok ? t('stav_zapnute') : t('stav_nezapnute'),
            style: TextStyle(
              color: zosivene ? Colors.grey : (ok ? Colors.green : Colors.orange),
              fontWeight: FontWeight.bold,
            ),
          ),
          onTap: zosivene ? null : priKliknuti,
        ),
      ),
    );
  }
}""")

    zapis(f"{lib}/main.dart", """import 'package:flutter/material.dart';
import 'obrazovky/hlavna.dart';

void main() {
  runApp(const AplikaciaDnsLocker());
}

class AplikaciaDnsLocker extends StatefulWidget {
  const AplikaciaDnsLocker({super.key});

  @override
  State<AplikaciaDnsLocker> createState() => _AplikaciaDnsLockerState();
}

class _AplikaciaDnsLockerState extends State<AplikaciaDnsLocker> {
  String _jazyk = 'sk';
  bool _tmavyRezim = true;

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      title: 'DNS Locker',
      themeMode: _tmavyRezim ? ThemeMode.dark : ThemeMode.light,
      theme: ThemeData(
        colorSchemeSeed: Colors.blue,
        brightness: Brightness.light,
        useMaterial3: true,
      ),
      darkTheme: ThemeData(
        colorSchemeSeed: Colors.blue,
        brightness: Brightness.dark,
        useMaterial3: true,
      ),
      home: ObrazovkaHlavna(
        jazyk: _jazyk,
        tmavyRezim: _tmavyRezim,
        priZmeneJazyka: (v) => setState(() => _jazyk = v),
        priZmeneTemy: (v) => setState(() => _tmavyRezim = v),
      ),
    );
  }
}""")

    print(f"[HOTOVO] DNS Locker v{VERZIA} je pripravený.")


if __name__ == "__main__":
    main()

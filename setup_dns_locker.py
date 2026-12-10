import json
import os
import re
import shutil
import subprocess

ROOT = os.getcwd()
APP_DIR = os.path.join(ROOT, "dns_locker")
PACKAGE_NAME = "com.dominik.dns_locker"
GITHUB_REPO = "dmodingsk-official/dns-locker"

VERSION_DATA = {
    "version": "1.0.6",
    "build_number": 9,
    "build_date": "10.12.2026",
    "author": "Dominik Kočiš",
    "repo": GITHUB_REPO,
}


def write_file(path: str, content: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.strip() + "\n")
    print(f"[OK] {os.path.relpath(path, ROOT)}")


def clean_old_clutter() -> None:
    nested = os.path.join(APP_DIR, "dns_locker")
    if os.path.isdir(nested):
        shutil.rmtree(nested)
        print("[CLEAN] Odstránený duplicitný priečinok dns_locker/dns_locker")

    for old_script in ["organize_repo.py", "fix_blocker_and_build.py", "patch_repo.py"]:
        old_path = os.path.join(ROOT, old_script)
        if os.path.exists(old_path):
            os.remove(old_path)
            print(f"[CLEAN] Odstránený starý skript {old_script}")


def ensure_flutter_project() -> None:
    pubspec = os.path.join(APP_DIR, "pubspec.yaml")
    if not os.path.exists(pubspec):
        print("[INFO] Vytváram Flutter projekt v dns_locker/...")
        subprocess.run(
            ["flutter", "create", "--org", "com.dominik", "dns_locker"],
            cwd=ROOT,
            check=True,
        )

    with open(pubspec, "r", encoding="utf-8") as f:
        content = f.read()

    ver = VERSION_DATA["version"]
    bnum = VERSION_DATA["build_number"]
    updated = re.sub(
        r"^version:\s*.+$",
        f"version: {ver}+{bnum}",
        content,
        flags=re.MULTILINE,
    )
    with open(pubspec, "w", encoding="utf-8") as f:
        f.write(updated)
    print(f"[OK] dns_locker/pubspec.yaml -> {ver}+{bnum}")


def write_gitignore() -> None:
    gitignore = """# Keystores and secrets
*.jks
*.keystore
key.properties
keystore_base64.txt

# Build outputs
dns_locker/build/
dns_locker/.dart_tool/
"""
    write_file(os.path.join(ROOT, ".gitignore"), gitignore)


def write_gradle_config() -> None:
    gradle_kts = os.path.join(APP_DIR, "android/app/build.gradle.kts")
    if not os.path.exists(gradle_kts):
        return

    with open(gradle_kts, "r", encoding="utf-8") as f:
        gradle = f.read()

    if "import java.util.Properties" not in gradle:
        header = """import java.util.Properties
import java.io.FileInputStream

val keystoreProperties = Properties()
val keystorePropertiesFile = rootProject.file("key.properties")
if (keystorePropertiesFile.exists()) {
    keystoreProperties.load(FileInputStream(keystorePropertiesFile))
}

"""
        gradle = header + gradle

    if 'create("release")' not in gradle:
        signing_block = """signingConfigs {
        create("release") {
            keyAlias = keystoreProperties.getProperty("keyAlias")
            keyPassword = keystoreProperties.getProperty("keyPassword")
            storeFile = keystoreProperties.getProperty("storeFile")?.let { file(it) }
            storePassword = keystoreProperties.getProperty("storePassword")
        }
    }

    buildTypes {"""
        gradle = re.sub(r"\bbuildTypes\s*\{", signing_block, gradle, count=1)

    gradle = re.sub(
        r'signingConfig\s*=\s*signingConfigs\.getByName\("debug"\)',
        'signingConfig = signingConfigs.getByName("release")\n            isMinifyEnabled = false\n            isShrinkResources = false',
        gradle,
    )

    if "androidx.core:core:1.13.1" not in gradle:
        gradle += '\ndependencies {\n    implementation("androidx.core:core:1.13.1")\n}\n'

    with open(gradle_kts, "w", encoding="utf-8") as f:
        f.write(gradle)
    print(f"[OK] {os.path.relpath(gradle_kts, ROOT)}")


def write_android_sources() -> None:
    res_dir = os.path.join(APP_DIR, "android/app/src/main/res")
    kotlin_dir = os.path.join(APP_DIR, "android/app/src/main/kotlin/com/dominik/dns_locker")

    manifest = """<?xml version="1.0" encoding="utf-8"?>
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
            android:name=".SettingsBlockerService"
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
            android:name=".SimpleAdminReceiver"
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
            android:name=".BootReceiver"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.BOOT_COMPLETED" />
                <action android:name="android.intent.action.LOCKED_BOOT_COMPLETED" />
            </intent-filter>
        </receiver>

        <meta-data
            android:name="flutterEmbedding"
            android:value="2" />
    </application>
</manifest>
"""
    write_file(os.path.join(APP_DIR, "android/app/src/main/AndroidManifest.xml"), manifest)

    acc_xml = """<?xml version="1.0" encoding="utf-8"?>
<accessibility-service xmlns:android="http://schemas.android.com/apk/res/android"
    android:description="@string/acc_desc"
    android:accessibilityEventTypes="typeWindowStateChanged|typeWindowContentChanged|typeWindowsChanged|typeViewClicked|typeViewFocused"
    android:accessibilityFeedbackType="feedbackGeneric"
    android:notificationTimeout="10"
    android:canRetrieveWindowContent="true"
    android:accessibilityFlags="flagRetrieveInteractiveWindows|flagReportViewIds|flagIncludeNotImportantViews" />
"""
    write_file(os.path.join(res_dir, "xml/accessibility_service_config.xml"), acc_xml)

    device_admin_xml = """<?xml version="1.0" encoding="utf-8"?>
<device-admin xmlns:android="http://schemas.android.com/apk/res/android">
    <uses-policies>
        <force-lock />
    </uses-policies>
</device-admin>
"""
    write_file(os.path.join(res_dir, "xml/device_admin.xml"), device_admin_xml)

    file_paths_xml = """<?xml version="1.0" encoding="utf-8"?>
<paths>
    <cache-path name="updates" path="updates/" />
</paths>
"""
    write_file(os.path.join(res_dir, "xml/file_paths.xml"), file_paths_xml)

    strings_xml = """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="app_name">DNS Locker</string>
    <string name="acc_desc">Automaticky zatvára Súkromné DNS, DNS Locker Ochranu a vlastné blokované okná počas aktívneho zámku.</string>
    <string name="admin_desc">Voliteľná ochrana proti odinštalovaniu aplikácie DNS Locker počas aktívneho časovača.</string>
</resources>
"""
    write_file(os.path.join(res_dir, "values/strings.xml"), strings_xml)

    timer_kt = f"""package {PACKAGE_NAME}

import android.content.Context
import android.os.SystemClock

object MonotonicTimer {{
    private const val PREFS = "dns_locker_prefs"
    private const val KEY_CUSTOM_WINDOWS = "custom_blocked_windows"

    fun startLock(context: Context, durationMillis: Long) {{
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val nowElapsed = SystemClock.elapsedRealtime()
        prefs.edit()
            .putLong("remaining_ms", durationMillis)
            .putLong("last_checkpoint_elapsed", nowElapsed)
            .putBoolean("is_locked", durationMillis > 0L)
            .apply()
    }}

    fun extendLock(context: Context, extraMillis: Long): Long {{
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
    }}

    fun getRemainingMillis(context: Context): Long {{
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        if (!prefs.getBoolean("is_locked", false)) return 0L

        val savedRem = prefs.getLong("remaining_ms", 0L)
        if (savedRem <= 0L) {{
            clearLock(context)
            return 0L
        }}

        val lastCheckpoint = prefs.getLong("last_checkpoint_elapsed", 0L)
        val nowElapsed = SystemClock.elapsedRealtime()

        return if (nowElapsed >= lastCheckpoint) {{
            val delta = nowElapsed - lastCheckpoint
            val newRem = (savedRem - delta).coerceAtLeast(0L)
            prefs.edit()
                .putLong("remaining_ms", newRem)
                .putLong("last_checkpoint_elapsed", nowElapsed)
                .putBoolean("is_locked", newRem > 0L)
                .apply()
            newRem
        }} else {{
            prefs.edit()
                .putLong("last_checkpoint_elapsed", nowElapsed)
                .apply()
            savedRem
        }}
    }}

    fun getCustomWindows(context: Context): List<String> {{
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val raw = prefs.getString(KEY_CUSTOM_WINDOWS, "") ?: ""
        return raw.split("\\n")
            .map {{ it.trim() }}
            .filter {{ it.isNotEmpty() }}
    }}

    fun setCustomWindows(context: Context, windows: List<String>) {{
        val clean = windows.map {{ it.trim() }}
            .filter {{ it.isNotEmpty() }}
            .distinct()
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        prefs.edit()
            .putString(KEY_CUSTOM_WINDOWS, clean.joinToString("\\n"))
            .apply()
    }}

    fun onReboot(context: Context) {{
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        if (prefs.getBoolean("is_locked", false)) {{
            prefs.edit()
                .putLong("last_checkpoint_elapsed", SystemClock.elapsedRealtime())
                .apply()
        }}
    }}

    fun clearLock(context: Context) {{
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        prefs.edit()
            .putLong("remaining_ms", 0L)
            .putBoolean("is_locked", false)
            .apply()
    }}
}}
"""
    write_file(os.path.join(kotlin_dir, "MonotonicTimer.kt"), timer_kt)

    boot_kt = f"""package {PACKAGE_NAME}

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent

class BootReceiver : BroadcastReceiver() {{
    override fun onReceive(context: Context, intent: Intent?) {{
        if (intent?.action == Intent.ACTION_BOOT_COMPLETED ||
            intent?.action == Intent.ACTION_LOCKED_BOOT_COMPLETED) {{
            MonotonicTimer.onReboot(context)
        }}
    }}
}}
"""
    write_file(os.path.join(kotlin_dir, "BootReceiver.kt"), boot_kt)

    admin_kt = f"""package {PACKAGE_NAME}

import android.app.admin.DeviceAdminReceiver
import android.content.Context
import android.content.Intent

class SimpleAdminReceiver : DeviceAdminReceiver() {{
    override fun onDisableRequested(context: Context, intent: Intent): CharSequence {{
        if (MonotonicTimer.getRemainingMillis(context) > 0L) {{
            return "DNS Locker je momentálne uzamknutý až do vypršania odpočtu."
        }}
        return "Ochrana proti odinštalovaniu bude vypnutá."
    }}
}}
"""
    write_file(os.path.join(kotlin_dir, "SimpleAdminReceiver.kt"), admin_kt)

    blocker_kt = f"""package {PACKAGE_NAME}

import android.accessibilityservice.AccessibilityService
import android.content.Intent
import android.os.SystemClock
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo

class SettingsBlockerService : AccessibilityService() {{

    companion object {{
        @Volatile
        var isServiceRunning: Boolean = false
    }}

    private var lastActionTimestamp = 0L
    private var rapidBlockCount = 0

    private val dnsKeywords = listOf(
        "súkromné dns", "súkromného dns", "súkromnom dns",
        "privátna dns", "privátnej dns", "privát dns",
        "soukromé dns", "soukromého dns", "soukromém dns",
        "private dns", "prywatny dns", "privátny dns",
        "hostiteľa poskytovateľa", "hostitele poskytovatele",
        "provider hostname", "dns specifier", "dns_mode", "private_dns",
        "vypnuté", "automaticky", "určený poskytovateľ", "designated private dns",
        "off", "automatic", "opportunistic", "hostname"
    )

    private val protectionKeywords = listOf(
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
        isServiceRunning = true
    }}

    override fun onUnbind(intent: Intent?): Boolean {{
        isServiceRunning = false
        return super.onUnbind(intent)
    }}

    override fun onDestroy() {{
        isServiceRunning = false
        super.onDestroy()
    }}

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {{
        isServiceRunning = true
        if (MonotonicTimer.getRemainingMillis(this) <= 0L) {{
            rapidBlockCount = 0
            return
        }}

        val eventPkg = event?.packageName?.toString() ?: ""
        val customWindows = MonotonicTimer.getCustomWindows(this)
            .map {{ it.lowercase() }}
            .filter {{ it.isNotEmpty() }}

        val collected = mutableListOf<String>()
        val viewIds = mutableListOf<String>()
        var hasEditableInput = false
        var hasTargetPkg = isTargetPackage(eventPkg)

        event?.text?.forEach {{ cs ->
            val t = cs?.toString()?.trim()
            if (!t.isNullOrEmpty()) collected.add(t.lowercase())
        }}

        try {{
            for (win in windows) {{
                val root = win.root ?: continue
                val pkg = root.packageName?.toString() ?: ""
                if (pkg == packageName) continue
                if (isTargetPackage(pkg) || customWindows.isNotEmpty()) {{
                    hasTargetPkg = true
                    if (collectWindowInfo(root, collected, viewIds)) {{
                        hasEditableInput = true
                    }}
                }}
            }}
        }} catch (_: Exception) {{}}

        try {{
            rootInActiveWindow?.let {{ active ->
                val pkg = active.packageName?.toString() ?: ""
                if (pkg != packageName && (isTargetPackage(pkg) || customWindows.isNotEmpty())) {{
                    hasTargetPkg = true
                    if (collectWindowInfo(active, collected, viewIds)) {{
                        hasEditableInput = true
                    }}
                }}
            }}
        }} catch (_: Exception) {{}}

        if (!hasTargetPkg || (collected.isEmpty() && viewIds.isEmpty())) return

        val joinedText = collected.joinToString(" | ")
        val joinedIds = viewIds.joinToString(" | ")

        val matchesKeyword = dnsKeywords.any {{ kw -> joinedText.contains(kw) }}
        val matchesResourceId = joinedIds.contains("private_dns", ignoreCase = true) ||
                joinedIds.contains("dns_mode", ignoreCase = true) ||
                joinedIds.contains("dns_specifier", ignoreCase = true)

        val isDnsInputDialog = hasEditableInput && (
            joinedText.contains("dns") ||
            joinedText.contains("host") ||
            joinedText.contains("poskytovat") ||
            joinedText.contains("provider")
        )

        val isDnsLockerProtectionWindow =
            joinedText.contains("dns locker ochrana") ||
            (joinedText.contains("dns locker") && protectionKeywords.any {{ kw -> joinedText.contains(kw) }})

        val matchesCustomWindow = customWindows.any {{ kw ->
            joinedText.contains(kw) || eventPkg.lowercase().contains(kw)
        }}

        if (matchesKeyword || matchesResourceId || isDnsInputDialog || isDnsLockerProtectionWindow || matchesCustomWindow) {{
            val now = SystemClock.elapsedRealtime()
            if (now - lastActionTimestamp > 140L) {{
                if (now - lastActionTimestamp < 1200L) {{
                    rapidBlockCount++
                }} else {{
                    rapidBlockCount = 1
                }}
                lastActionTimestamp = now

                if (rapidBlockCount >= 3) {{
                    rapidBlockCount = 0
                    performGlobalAction(GLOBAL_ACTION_HOME)
                }} else {{
                    performGlobalAction(GLOBAL_ACTION_BACK)
                }}
            }}
        }}
    }}

    private fun isTargetPackage(pkg: String): Boolean {{
        if (pkg.isEmpty() || pkg == packageName) return false
        return pkg == "android" ||
               pkg.contains("settings", ignoreCase = true) ||
               pkg.contains("securitycenter", ignoreCase = true) ||
               pkg.contains("networkstack", ignoreCase = true) ||
               pkg.contains("permissioncontroller", ignoreCase = true)
    }}

    private fun collectWindowInfo(
        root: AccessibilityNodeInfo?,
        texts: MutableList<String>,
        ids: MutableList<String>
    ): Boolean {{
        if (root == null) return false

        var foundEditable = false
        val queue = ArrayDeque<AccessibilityNodeInfo>()
        queue.add(root)
        var visited = 0

        while (queue.isNotEmpty() && visited < 400 && texts.size < 160) {{
            val node = queue.removeFirst()
            visited++

            if (node.isEditable) {{
                foundEditable = true
            }}

            val idName = node.viewIdResourceName
            if (!idName.isNullOrEmpty() && idName !in ids && ids.size < 80) {{
                ids.add(idName)
            }}

            val rawText = node.text?.toString()?.trim()
            if (!rawText.isNullOrEmpty()) {{
                val lower = rawText.lowercase()
                if (lower !in texts) texts.add(lower)
            }}

            val rawDesc = node.contentDescription?.toString()?.trim()
            if (!rawDesc.isNullOrEmpty()) {{
                val lowerDesc = rawDesc.lowercase()
                if (lowerDesc !in texts) texts.add(lowerDesc)
            }}

            for (i in 0 until node.childCount) {{
                val child = node.getChild(i)
                if (child != null) {{
                    queue.add(child)
                }}
            }}
        }}

        return foundEditable
    }}

    override fun onInterrupt() {{}}
}}
"""
    write_file(os.path.join(kotlin_dir, "SettingsBlockerService.kt"), blocker_kt)

    main_kt = f"""package {PACKAGE_NAME}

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
    private val CHANNEL = "com.dominik.dns_locker/native"

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {{
        super.configureFlutterEngine(flutterEngine)

        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, CHANNEL).setMethodCallHandler {{ call, result ->
            when (call.method) {{
                "getSystemDns" -> {{
                    val dnsMode = Settings.Global.getString(contentResolver, "private_dns_mode") ?: "opportunistic"
                    val dnsHost = Settings.Global.getString(contentResolver, "private_dns_specifier") ?: ""
                    result.success(mapOf(
                        "systemDnsMode" to dnsMode,
                        "systemDnsHost" to dnsHost
                    ))
                }}
                "getFullState" -> {{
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
                }}
                "setCustomWindows" -> {{
                    val windows = call.argument<List<String>>("windows") ?: emptyList()
                    MonotonicTimer.setCustomWindows(this, windows)
                    result.success(true)
                }}
                "startLock" -> {{
                    val durationMs = (call.argument<Number>("durationMs"))?.toLong() ?: 0L
                    MonotonicTimer.startLock(this, durationMs)
                    result.success(true)
                }}
                "extendLock" -> {{
                    val extraMillis = (call.argument<Number>("extraMillis"))?.toLong() ?: 0L
                    val newRem = MonotonicTimer.extendLock(this, extraMillis)
                    result.success(newRem)
                }}
                "downloadAndInstallApk" -> {{
                    val apkUrl = call.argument<String>("url") ?: ""
                    if (apkUrl.isEmpty()) {{
                        result.error("INVALID_URL", "Chýba odkaz na APK", null)
                    }} else if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O && !packageManager.canRequestPackageInstalls()) {{
                        try {{
                            val permIntent = Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES).apply {{
                                data = Uri.parse("package:$packageName")
                                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                            }}
                            startActivity(permIntent)
                        }} catch (_: Exception) {{}}
                        result.error("UNKNOWN_SOURCES", "Povoľ inštaláciu neznámych aplikácií pre DNS Locker a skús znova.", null)
                    }} else {{
                        downloadAndInstallApk(apkUrl, result)
                    }}
                }}
                "openUrl" -> {{
                    val url = call.argument<String>("url") ?: ""
                    try {{
                        val intent = Intent(Intent.ACTION_VIEW, Uri.parse(url)).apply {{
                            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                        }}
                        startActivity(intent)
                        result.success(true)
                    }} catch (e: Exception) {{
                        result.error("URL_ERROR", e.message, null)
                    }}
                }}
                "openPrivateDnsSettings" -> {{
                    try {{
                        startActivity(Intent(Settings.ACTION_WIRELESS_SETTINGS))
                    }} catch (_: Exception) {{
                        startActivity(Intent(Settings.ACTION_SETTINGS))
                    }}
                    result.success(true)
                }}
                "openAccessibility" -> {{
                    try {{
                        startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS))
                    }} catch (_: Exception) {{
                        startActivity(Intent(Settings.ACTION_SETTINGS))
                    }}
                    result.success(true)
                }}
                "openBattery" -> {{
                    try {{
                        val intent = Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS).apply {{
                            data = Uri.parse("package:$packageName")
                        }}
                        startActivity(intent)
                    }} catch (_: Exception) {{
                        openAppDetails()
                    }}
                    result.success(true)
                }}
                "openAdmin" -> {{
                    try {{
                        val admin = ComponentName(this, SimpleAdminReceiver::class.java)
                        val intent = Intent(DevicePolicyManager.ACTION_ADD_DEVICE_ADMIN).apply {{
                            putExtra(DevicePolicyManager.EXTRA_DEVICE_ADMIN, admin)
                            putExtra(DevicePolicyManager.EXTRA_ADD_EXPLANATION, "Voliteľne zabraňuje odinštalovaniu DNS Locker počas aktívneho zámku.")
                        }}
                        startActivity(intent)
                    }} catch (_: Exception) {{
                        openAppDetails()
                    }}
                    result.success(true)
                }}
                "openAutostart" -> {{
                    try {{
                        val intent = Intent().apply {{
                            component = ComponentName(
                                "com.miui.securitycenter",
                                "com.miui.permcenter.autostart.AutoStartManagementActivity"
                            )
                        }}
                        startActivity(intent)
                    }} catch (_: Exception) {{
                        openAppDetails()
                    }}
                    result.success(true)
                }}
                else -> result.notImplemented()
            }}
        }}
    }}

    private fun downloadAndInstallApk(apkUrl: String, result: MethodChannel.Result) {{
        Thread {{
            try {{
                val updatesDir = File(cacheDir, "updates")
                if (!updatesDir.exists()) updatesDir.mkdirs()
                updatesDir.listFiles()?.forEach {{ it.delete() }}

                val apkFile = File(updatesDir, "dns_locker_update.apk")

                var currentUrl = apkUrl
                var conn: HttpURLConnection
                var redirects = 0
                while (true) {{
                    conn = (URL(currentUrl).openConnection() as HttpURLConnection).apply {{
                        instanceFollowRedirects = false
                        connectTimeout = 20000
                        readTimeout = 45000
                        setRequestProperty("User-Agent", "DNS-Locker-Updater")
                        setRequestProperty("Accept", "application/octet-stream")
                    }}
                    val code = conn.responseCode
                    if (code in 301..308 && redirects < 8) {{
                        val loc = conn.getHeaderField("Location") ?: break
                        currentUrl = if (loc.startsWith("http")) loc else URL(URL(currentUrl), loc).toString()
                        redirects++
                        conn.disconnect()
                    }} else {{
                        break
                    }}
                }}

                val statusCode = conn.responseCode
                if (statusCode !in 200..299) {{
                    conn.disconnect()
                    throw Exception("HTTP $statusCode")
                }}

                var totalBytes = 0L
                conn.inputStream.use {{ input ->
                    FileOutputStream(apkFile).use {{ output ->
                        val buffer = ByteArray(16384)
                        var bytesRead: Int
                        while (input.read(buffer).also {{ bytesRead = it }} != -1) {{
                            output.write(buffer, 0, bytesRead)
                            totalBytes += bytesRead
                        }}
                        output.flush()
                    }}
                }}
                conn.disconnect()

                if (!apkFile.exists() || totalBytes < 100_000L) {{
                    throw Exception("Neúplný súbor APK ($totalBytes B)")
                }}

                runOnUiThread {{
                    try {{
                        val apkUri = FileProvider.getUriForFile(
                            this,
                            "$packageName.fileprovider",
                            apkFile
                        )
                        val installIntent = Intent(Intent.ACTION_VIEW).apply {{
                            setDataAndType(apkUri, "application/vnd.android.package-archive")
                            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                        }}
                        startActivity(installIntent)
                        result.success(true)
                    }} catch (e: Exception) {{
                        result.error("INSTALL_ERROR", e.message ?: "Chyba inštalácie", null)
                    }}
                }}
            }} catch (e: Exception) {{
                runOnUiThread {{
                    result.error("DOWNLOAD_ERROR", e.message ?: "Chyba sťahovania", null)
                }}
            }}
        }}.start()
    }}

    private fun openAppDetails() {{
        try {{
            val intent = Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS).apply {{
                data = Uri.parse("package:$packageName")
            }}
            startActivity(intent)
        }} catch (_: Exception) {{
            startActivity(Intent(Settings.ACTION_SETTINGS))
        }}
    }}

    private fun isAutostartEnabled(): Boolean {{
        return try {{
            val appOps = getSystemService(Context.APP_OPS_SERVICE) as AppOpsManager
            val method = appOps.javaClass.getMethod(
                "checkOpNoThrow",
                Int::class.javaPrimitiveType,
                Int::class.javaPrimitiveType,
                String::class.java
            )
            val mode = method.invoke(appOps, 10008, Process.myUid(), packageName) as Int
            mode == AppOpsManager.MODE_ALLOWED
        }} catch (_: Exception) {{
            false
        }}
    }}

    private fun isAccessibilityEnabled(): Boolean {{
        if (SettingsBlockerService.isServiceRunning) return true

        try {{
            val am = getSystemService(Context.ACCESSIBILITY_SERVICE) as AccessibilityManager
            val running = am.getEnabledAccessibilityServiceList(AccessibilityServiceInfo.FEEDBACK_ALL_MASK)
            for (info in running) {{
                val svcInfo = info.resolveInfo?.serviceInfo
                if (svcInfo != null && svcInfo.packageName == packageName) {{
                    return true
                }}
                if (info.id.contains(packageName, ignoreCase = true)) {{
                    return true
                }}
            }}
        }} catch (_: Exception) {{}}

        val enabledServices = Settings.Secure.getString(
            contentResolver,
            Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES
        ) ?: return false
        val splitter = TextUtils.SimpleStringSplitter(':')
        splitter.setString(enabledServices)
        while (splitter.hasNext()) {{
            val item = splitter.next()
            if (item.contains(packageName, ignoreCase = true) &&
                item.contains("SettingsBlockerService", ignoreCase = true)) {{
                return true
            }}
        }}
        return false
    }}
}}
"""
    write_file(os.path.join(kotlin_dir, "MainActivity.kt"), main_kt)


def write_dart_sources() -> None:
    lib_dir = os.path.join(APP_DIR, "lib")
    ver = VERSION_DATA["version"]
    bdate = VERSION_DATA["build_date"]
    author = VERSION_DATA["author"]
    repo = VERSION_DATA["repo"]

    special_codes = """class CommandFieldRules {
  static const String snowCommand = '-christmas';

  static bool isSnowActiveFromField(String fieldText) {
    return fieldText.trim().toLowerCase() == snowCommand;
  }

  static String? describeCommand(String fieldText) {
    final normalized = fieldText.trim().toLowerCase();
    if (normalized.isEmpty) return null;
    if (normalized == snowCommand) return 'snow';
    return 'unknown';
  }
}
"""
    write_file(os.path.join(lib_dir, "features/special_modes/special_codes.dart"), special_codes)

    snow_overlay = """import 'dart:math';
import 'package:flutter/material.dart';

class _Snowflake {
  final double x;
  final double speed;
  final double radius;
  final double drift;

  const _Snowflake(this.x, this.speed, this.radius, this.drift);
}

class SnowOverlay extends StatefulWidget {
  final bool enabled;
  final Widget child;

  const SnowOverlay({
    super.key,
    required this.enabled,
    required this.child,
  });

  @override
  State<SnowOverlay> createState() => _SnowOverlayState();
}

class _SnowOverlayState extends State<SnowOverlay> with SingleTickerProviderStateMixin {
  late final AnimationController _controller;
  late final List<_Snowflake> _flakes;

  @override
  void initState() {
    super.initState();
    final rng = Random(42);
    _flakes = List.generate(
      48,
      (_) => _Snowflake(
        rng.nextDouble(),
        0.35 + rng.nextDouble() * 0.65,
        1.5 + rng.nextDouble() * 2.5,
        rng.nextDouble() * pi * 2,
      ),
    );
    _controller = AnimationController(
      vsync: this,
      duration: const Duration(seconds: 7),
    );
    if (widget.enabled) {
      _controller.repeat();
    }
  }

  @override
  void didUpdateWidget(covariant SnowOverlay oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.enabled && !_controller.isAnimating) {
      _controller.repeat();
    } else if (!widget.enabled && _controller.isAnimating) {
      _controller.stop();
    }
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (!widget.enabled) return widget.child;

    return Stack(
      children: [
        widget.child,
        Positioned.fill(
          child: IgnorePointer(
            child: AnimatedBuilder(
              animation: _controller,
              builder: (_, __) => CustomPaint(
                painter: _SnowPainter(_controller.value, _flakes),
              ),
            ),
          ),
        ),
      ],
    );
  }
}

class _SnowPainter extends CustomPainter {
  final double progress;
  final List<_Snowflake> flakes;

  _SnowPainter(this.progress, this.flakes);

  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()..color = Colors.white.withValues(alpha: 0.75);
    for (final f in flakes) {
      final dy = ((progress * f.speed + f.x) % 1.0) * size.height;
      final dx = ((f.x + sin(progress * 2 * pi + f.drift) * 0.03) % 1.0) * size.width;
      canvas.drawCircle(Offset(dx, dy), f.radius, paint);
    }
  }

  @override
  bool shouldRepaint(covariant _SnowPainter oldDelegate) => oldDelegate.progress != progress;
}
"""
    write_file(os.path.join(lib_dir, "features/special_modes/snow_overlay.dart"), snow_overlay)

    app_strings = f"""class AppStrings {{
  static const Map<String, Map<String, String>> data = {{
    'sk': {{
      'title': 'DNS Locker',
      'status_custom': 'Súkromné DNS aktívne',
      'status_auto_title': 'Automatické DNS',
      'status_off_title': 'Súkromné DNS vypnuté',
      'status_off': 'Vypnuté',
      'status_auto': 'Automaticky',
      'active_sys_dns': 'Aktívne v systéme:',
      'admin_not_active_note': 'Správca zariadenia nie je zapnutý (apka beží vo voľnejšom režime)',
      'open_dns_btn': 'Nastaviť v mobile',
      'date_label': 'Zamknúť zmeny DNS do dátumu:',
      'select_date': 'Vybrať dátum a čas',
      'lock_btn': 'ZAMKNÚŤ DNS',
      'remaining': 'Zostávajúci čas zámku:',
      'extend_1d': '+1 deň',
      'extend_7d': '+7 dní',
      'auto_lock_note': 'Počas zámku je blokované Súkromné DNS, DNS Locker Ochrana aj tvoje pridané okná.',
      'custom_windows_title': 'Blokovať ľubovoľné okno',
      'custom_windows_desc': 'Zadaj presný názov okna alebo aplikácie, ktoré sa má počas zámku okamžite zavrieť.',
      'custom_window_hint': 'Napr. Možnosti pre vývojárov, VPN, Info...',
      'add_window_btn': 'Pridať',
      'no_custom_windows': 'Zatiaľ nie sú pridané žiadne vlastné okná.',
      'perms_title': 'Povolenia a stav',
      'p1_title': 'Služba prístupnosti (Potrebné)',
      'p1_desc': 'Automaticky zatvára Súkromné DNS, DNS Locker Ochranu a blokované okná počas zámku.',
      'p2_title': 'Bez obmedzenia batérie (Voliteľné)',
      'p2_desc': 'Zabráni systému uspať DNS Locker na pozadí.',
      'p3_title': 'Správca zariadenia (Voliteľné)',
      'p3_desc': 'Ak nie je zapnutý, apka beží normálne, len neblokuje vlastné odinštalovanie.',
      'p4_title': 'Automatické spustenie (Voliteľné)',
      'p4_desc': 'Povolí beh po reštarte telefónu (Poco / Xiaomi).',
      'state_on': 'Zapnuté',
      'state_off': 'Nie je zapnuté',
      'warn_title': 'Potvrdiť uzamknutie?',
      'warn_body': 'Až do vypršania odpočtu budú Súkromné DNS, DNS Locker Ochrana aj pridané okná automaticky blokované.',
      'cancel': 'Zrušiť',
      'confirm': 'Áno, zamknúť',
      'settings': 'Nastavenia',
      'dark_mode': 'Tmavý režim',
      'language': 'Jazyk aplikácie',
      'command_field': 'Príkazové políčko',
      'command_hint': 'Napíš -christmas pre sneženie',
      'snow_active_hint': 'Sneží, kým je v políčku zadané -christmas',
      'unknown_command': 'Neznámy príkaz',
      'check_update': 'Skontrolovať aktualizácie',
      'check_update_desc': 'Automaticky stiahnuť a nainštalovať novú verziu z GitHubu',
      'up_to_date': 'Máš najnovšiu verziu ({ver}).',
      'update_available': 'Dostupná nová verzia',
      'install_now': 'Aktualizovať teraz',
      'open_browser': 'Otvoriť v prehliadači',
      'downloading_update': 'Sťahujem aktualizáciu...',
      'update_error': 'Nepodarilo sa overiť alebo stiahnuť aktualizáciu.',
      'version': 'Verzia',
      'build_date': 'Dátum vytvorenia',
      'author': 'Autor',
      'err_date': 'Vyber budúci dátum a čas!',
      'err_acc': 'Najprv zapni Službu prístupnosti (1. položka)!',
      'extended_toast': 'Zámok bol úspešne predĺžený!',
    }},
    'en': {{
      'title': 'DNS Locker',
      'status_custom': 'Private DNS Active',
      'status_auto_title': 'Automatic DNS',
      'status_off_title': 'Private DNS Off',
      'status_off': 'Off',
      'status_auto': 'Automatic',
      'active_sys_dns': 'Active in system:',
      'admin_not_active_note': 'Device Admin is not enabled (running in relaxed mode)',
      'open_dns_btn': 'Open Phone DNS',
      'date_label': 'Lock DNS changes until date:',
      'select_date': 'Select date & time',
      'lock_btn': 'LOCK DNS',
      'remaining': 'Time remaining:',
      'extend_1d': '+1 day',
      'extend_7d': '+7 days',
      'auto_lock_note': 'Private DNS, DNS Locker Protection, and your custom windows are blocked while locked.',
      'custom_windows_title': 'Block Any Custom Window',
      'custom_windows_desc': 'Enter the exact title of any window or app to close automatically while locked.',
      'custom_window_hint': 'E.g. Developer options, VPN, App info...',
      'add_window_btn': 'Add',
      'no_custom_windows': 'No custom windows added yet.',
      'perms_title': 'Permissions & Status',
      'p1_title': 'Accessibility Service (Required)',
      'p1_desc': 'Automatically closes Private DNS, DNS Locker Protection, and custom blocked windows.',
      'p2_title': 'Ignore Battery Optimization (Optional)',
      'p2_desc': 'Prevents the OS from stopping DNS Locker in the background.',
      'p3_title': 'Device Admin (Optional)',
      'p3_desc': 'If not enabled, the app runs normally without blocking uninstall.',
      'p4_title': 'Autostart (Optional)',
      'p4_desc': 'Keeps protection active after reboot.',
      'state_on': 'Enabled',
      'state_off': 'Not enabled',
      'warn_title': 'Confirm Lock?',
      'warn_body': 'Until the countdown ends, Private DNS, DNS Locker Protection, and custom windows are blocked.',
      'cancel': 'Cancel',
      'confirm': 'Yes, Lock',
      'settings': 'Settings',
      'dark_mode': 'Dark Mode',
      'language': 'App Language',
      'command_field': 'Command Field',
      'command_hint': 'Type -christmas for snow',
      'snow_active_hint': 'Snow stays active while -christmas is in the field',
      'unknown_command': 'Unknown command',
      'check_update': 'Check for Updates',
      'check_update_desc': 'Automatically download and install new version from GitHub',
      'up_to_date': 'You have the latest version ({ver}).',
      'update_available': 'New Version Available',
      'install_now': 'Update Now',
      'open_browser': 'Open in Browser',
      'downloading_update': 'Downloading update...',
      'update_error': 'Failed to check or download update.',
      'version': 'Version',
      'build_date': 'Build Date',
      'author': 'Author',
      'err_date': 'Pick a future date and time!',
      'err_acc': 'Please enable Accessibility Service (item 1) first!',
      'extended_toast': 'Lock duration successfully extended!',
    }},
  }};

  static String get(String lang, String key) => data[lang]?[key] ?? data['sk']![key] ?? data['en']![key]!;
}}

const String kAppVersion = '{ver}';
const String kBuildDate = '{bdate}';
const String kAuthor = '{author}';
const String kGithubRepo = '{repo}';
"""
    write_file(os.path.join(lib_dir, "core/app_strings.dart"), app_strings)

    perm_tile = """import 'package:flutter/material.dart';

class PermTile extends StatelessWidget {
  final IconData icon;
  final String title;
  final String desc;
  final bool active;
  final bool requiredPerm;
  final bool lockedGreyed;
  final String statusText;
  final VoidCallback? onTap;

  const PermTile({
    super.key,
    required this.icon,
    required this.title,
    required this.desc,
    required this.active,
    required this.requiredPerm,
    this.lockedGreyed = false,
    required this.statusText,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final bool canInteract = !lockedGreyed && onTap != null;
    final Color badgeColor = active
        ? Colors.green
        : (requiredPerm ? Colors.orange : cs.onSurfaceVariant);

    final card = Card(
      margin: const EdgeInsets.only(bottom: 8),
      elevation: 0,
      color: active
          ? Colors.green.withValues(alpha: 0.10)
          : cs.surfaceContainerHighest.withValues(alpha: 0.42),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
      child: ListTile(
        enabled: canInteract,
        leading: Icon(
          active ? Icons.check_circle_rounded : icon,
          color: active ? Colors.green : cs.primary,
        ),
        title: Text(
          title,
          style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14),
        ),
        subtitle: Padding(
          padding: const EdgeInsets.only(top: 4),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(desc, style: const TextStyle(fontSize: 12)),
              const SizedBox(height: 6),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                decoration: BoxDecoration(
                  color: badgeColor.withValues(alpha: 0.15),
                  borderRadius: BorderRadius.circular(6),
                ),
                child: Text(
                  statusText,
                  style: TextStyle(
                    fontSize: 11,
                    fontWeight: FontWeight.w700,
                    color: badgeColor,
                  ),
                ),
              ),
            ],
          ),
        ),
        trailing: canInteract ? const Icon(Icons.chevron_right_rounded) : null,
        onTap: canInteract ? onTap : null,
      ),
    );

    return lockedGreyed ? Opacity(opacity: 0.45, child: card) : card;
  }
}
"""
    write_file(os.path.join(lib_dir, "widgets/perm_tile.dart"), perm_tile)

    home_screen = """import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../../core/app_strings.dart';
import '../../widgets/perm_tile.dart';
import '../settings/settings_screen.dart';

class _SystemDnsState {
  final String mode;
  final String host;
  const _SystemDnsState(this.mode, this.host);
}

class HomeScreen extends StatefulWidget {
  final String lang;
  final bool isDark;
  final String commandText;
  final ValueChanged<bool> onThemeChanged;
  final ValueChanged<String> onLanguageChanged;
  final ValueChanged<String> onCommandTextChanged;

  const HomeScreen({
    super.key,
    required this.lang,
    required this.isDark,
    required this.commandText,
    required this.onThemeChanged,
    required this.onLanguageChanged,
    required this.onCommandTextChanged,
  });

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> with WidgetsBindingObserver {
  final ValueNotifier<Duration> _remainingNotifier = ValueNotifier<Duration>(Duration.zero);
  final ValueNotifier<_SystemDnsState> _sysDnsNotifier =
      ValueNotifier<_SystemDnsState>(const _SystemDnsState('opportunistic', ''));
  final TextEditingController _customWindowController = TextEditingController();

  DateTime? _selectedDate;
  bool _isLocked = false;
  Timer? _timer;
  Timer? _dnsPollTimer;

  bool _accOk = false;
  bool _batteryOk = false;
  bool _adminOk = false;
  bool _autostartOk = false;
  List<String> _customWindows = [];

  static const MethodChannel _channel = MethodChannel('com.dominik.dns_locker/native');

  String t(String key) => AppStrings.get(widget.lang, key);

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _loadState();
    _dnsPollTimer = Timer.periodic(const Duration(seconds: 2), (_) => _refreshSystemDnsOnly());
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _timer?.cancel();
    _dnsPollTimer?.cancel();
    _remainingNotifier.dispose();
    _sysDnsNotifier.dispose();
    _customWindowController.dispose();
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      _loadState();
    }
  }

  Future<void> _refreshSystemDnsOnly() async {
    try {
      final res = await _channel.invokeMapMethod<String, dynamic>('getSystemDns');
      if (res != null && mounted) {
        final mode = res['systemDnsMode'] ?? 'opportunistic';
        final host = res['systemDnsHost'] ?? '';
        if (_sysDnsNotifier.value.mode != mode || _sysDnsNotifier.value.host != host) {
          _sysDnsNotifier.value = _SystemDnsState(mode, host);
        }
      }
    } catch (_) {}
  }

  Future<void> _loadState() async {
    try {
      final res = await _channel.invokeMapMethod<String, dynamic>('getFullState');
      if (res != null && mounted) {
        final String sysMode = res['systemDnsMode'] ?? 'opportunistic';
        final String sysHost = res['systemDnsHost'] ?? '';
        final int remainingMs = (res['remainingMs'] as num?)?.toInt() ?? 0;
        final bool shouldLock = remainingMs > 0;
        final List<String> loadedWindows =
            (res['customWindows'] as List?)?.map((e) => e.toString()).toList() ?? [];

        _sysDnsNotifier.value = _SystemDnsState(sysMode, sysHost);

        setState(() {
          _accOk = res['accOk'] ?? false;
          _batteryOk = res['batteryOk'] ?? false;
          _adminOk = res['adminOk'] ?? false;
          _autostartOk = res['autostartOk'] ?? false;
          _customWindows = loadedWindows;
          _isLocked = shouldLock;
        });

        if (shouldLock) {
          _startLocalTicker(Duration(milliseconds: remainingMs));
        } else {
          _timer?.cancel();
          _remainingNotifier.value = Duration.zero;
        }
      }
    } catch (_) {}
  }

  void _startLocalTicker(Duration initialRemaining) {
    _remainingNotifier.value = initialRemaining;
    if (!_isLocked && mounted) {
      setState(() => _isLocked = true);
    }

    _timer?.cancel();
    _timer = Timer.periodic(const Duration(seconds: 1), (timer) {
      final current = _remainingNotifier.value;
      if (current.inSeconds <= 1) {
        timer.cancel();
        _loadState();
      } else {
        _remainingNotifier.value = current - const Duration(seconds: 1);
      }
    });
  }

  Future<void> _addCustomWindow() async {
    if (_isLocked) return;
    final text = _customWindowController.text.trim();
    if (text.isEmpty) return;
    if (!_customWindows.any((w) => w.toLowerCase() == text.toLowerCase())) {
      final updated = [..._customWindows, text];
      setState(() {
        _customWindows = updated;
        _customWindowController.clear();
      });
      await _channel.invokeMethod('setCustomWindows', {'windows': updated});
    } else {
      _customWindowController.clear();
    }
  }

  Future<void> _removeCustomWindow(String item) async {
    if (_isLocked) return;
    final updated = _customWindows.where((w) => w != item).toList();
    setState(() => _customWindows = updated);
    await _channel.invokeMethod('setCustomWindows', {'windows': updated});
  }

  String _formatSystemDns(_SystemDnsState sys) {
    if (sys.mode == 'hostname' && sys.host.isNotEmpty) {
      return sys.host;
    }
    if (sys.mode == 'off') {
      return t('status_off');
    }
    return t('status_auto');
  }

  Future<void> _pickDateTime() async {
    final now = DateTime.now();
    final date = await showDatePicker(
      context: context,
      initialDate: now.add(const Duration(days: 7)),
      firstDate: now,
      lastDate: now.add(const Duration(days: 3650)),
    );
    if (date == null || !mounted) return;

    final time = await showTimePicker(
      context: context,
      initialTime: TimeOfDay.fromDateTime(now.add(const Duration(hours: 1))),
    );
    if (time == null) return;

    setState(() {
      _selectedDate = DateTime(date.year, date.month, date.day, time.hour, time.minute);
    });
  }

  void _confirmLock() {
    final now = DateTime.now();
    if (_selectedDate == null || _selectedDate!.isBefore(now)) {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t('err_date'))));
      return;
    }
    if (!_accOk) {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t('err_acc'))));
      return;
    }

    final duration = _selectedDate!.difference(now);

    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        icon: const Icon(Icons.lock_rounded, size: 40),
        title: Text(t('warn_title')),
        content: Text(t('warn_body')),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: Text(t('cancel'))),
          FilledButton(
            onPressed: () async {
              Navigator.pop(ctx);
              await _channel.invokeMethod('startLock', {
                'durationMs': duration.inMilliseconds,
              });
              _startLocalTicker(duration);
            },
            child: Text(t('confirm')),
          ),
        ],
      ),
    );
  }

  Future<void> _extendLock(Duration extra) async {
    final newRemMs = await _channel.invokeMethod<num>('extendLock', {
      'extraMillis': extra.inMilliseconds,
    });
    if (newRemMs != null && newRemMs > 0 && mounted) {
      _startLocalTicker(Duration(milliseconds: newRemMs.toInt()));
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t('extended_toast'))));
    }
  }

  String _formatDuration(Duration d) {
    final days = d.inDays;
    final hours = d.inHours.remainder(24).toString().padLeft(2, '0');
    final mins = d.inMinutes.remainder(60).toString().padLeft(2, '0');
    final secs = d.inSeconds.remainder(60).toString().padLeft(2, '0');
    return '${days}d ${hours}h ${mins}m ${secs}s';
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;

    return Scaffold(
      appBar: AppBar(
        title: Row(
          children: [
            Icon(Icons.shield_rounded, color: cs.primary),
            const SizedBox(width: 10),
            Text(t('title'), style: const TextStyle(fontWeight: FontWeight.bold)),
          ],
        ),
        actions: [
          IconButton(
            icon: const Icon(Icons.settings_rounded),
            tooltip: t('settings'),
            onPressed: () => Navigator.push(
              context,
              MaterialPageRoute(
                builder: (_) => SettingsScreen(
                  lang: widget.lang,
                  isDark: widget.isDark,
                  commandText: widget.commandText,
                  onThemeChanged: widget.onThemeChanged,
                  onLanguageChanged: widget.onLanguageChanged,
                  onCommandTextChanged: widget.onCommandTextChanged,
                ),
              ),
            ),
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 12, 16, 28),
        children: [
          ValueListenableBuilder<_SystemDnsState>(
            valueListenable: _sysDnsNotifier,
            builder: (_, sysDns, __) {
              final bool isCustom = sysDns.mode == 'hostname' && sysDns.host.isNotEmpty;
              final bool isOff = sysDns.mode == 'off';

              final Color accentColor = isCustom
                  ? Colors.green
                  : (isOff ? Colors.orange : cs.primary);
              final IconData statusIcon = isCustom
                  ? Icons.verified_user_rounded
                  : (isOff ? Icons.gpp_bad_rounded : Icons.dns_rounded);
              final String statusHeadline = isCustom
                  ? t('status_custom')
                  : (isOff ? t('status_off_title') : t('status_auto_title'));

              return Card(
                color: accentColor.withValues(alpha: 0.13),
                elevation: 0,
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(18),
                  side: BorderSide(color: accentColor.withValues(alpha: 0.38)),
                ),
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Container(
                            padding: const EdgeInsets.all(10),
                            decoration: BoxDecoration(
                              color: accentColor.withValues(alpha: 0.16),
                              borderRadius: BorderRadius.circular(14),
                            ),
                            child: Icon(statusIcon, color: accentColor, size: 28),
                          ),
                          const SizedBox(width: 12),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  'STATUS',
                                  style: TextStyle(
                                    fontSize: 11,
                                    fontWeight: FontWeight.bold,
                                    letterSpacing: 0.6,
                                    color: cs.onSurfaceVariant,
                                  ),
                                ),
                                const SizedBox(height: 2),
                                Text(
                                  statusHeadline,
                                  style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800),
                                ),
                              ],
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 12),
                      Text(
                        '${t('active_sys_dns')} ${_formatSystemDns(sysDns)}',
                        style: TextStyle(fontSize: 13, fontWeight: FontWeight.w500, color: cs.onSurface),
                      ),
                      if (!_adminOk) ...[
                        const SizedBox(height: 6),
                        Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Padding(
                              padding: const EdgeInsets.only(top: 1),
                              child: Icon(Icons.info_outline_rounded, size: 15, color: cs.onSurfaceVariant),
                            ),
                            const SizedBox(width: 6),
                            Expanded(
                              child: Text(
                                t('admin_not_active_note'),
                                style: TextStyle(fontSize: 12, color: cs.onSurfaceVariant),
                              ),
                            ),
                          ],
                        ),
                      ],
                      const SizedBox(height: 12),
                      SizedBox(
                        width: double.infinity,
                        child: FilledButton.tonalIcon(
                          onPressed: _isLocked ? null : () => _channel.invokeMethod('openPrivateDnsSettings'),
                          icon: const Icon(Icons.open_in_new_rounded, size: 18),
                          label: Text(t('open_dns_btn')),
                        ),
                      ),
                    ],
                  ),
                ),
              );
            },
          ),
          const SizedBox(height: 14),
          Card(
            elevation: 0,
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(18),
              side: BorderSide(color: cs.outlineVariant),
            ),
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: _isLocked
                  ? Column(
                      children: [
                        Icon(Icons.lock_clock_rounded, size: 44, color: cs.primary),
                        const SizedBox(height: 8),
                        Text(t('remaining'), style: TextStyle(color: cs.onSurfaceVariant, fontSize: 12)),
                        const SizedBox(height: 4),
                        ValueListenableBuilder<Duration>(
                          valueListenable: _remainingNotifier,
                          builder: (_, rem, __) => Text(
                            _formatDuration(rem),
                            style: TextStyle(fontSize: 26, fontWeight: FontWeight.w900, color: cs.primary),
                          ),
                        ),
                        const SizedBox(height: 10),
                        Text(
                          t('auto_lock_note'),
                          textAlign: TextAlign.center,
                          style: TextStyle(fontSize: 12, color: cs.onSurfaceVariant),
                        ),
                        const SizedBox(height: 14),
                        Row(
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: [
                            OutlinedButton.icon(
                              onPressed: () => _extendLock(const Duration(days: 1)),
                              icon: const Icon(Icons.add_circle_outline, size: 18),
                              label: Text(t('extend_1d')),
                            ),
                            const SizedBox(width: 10),
                            OutlinedButton.icon(
                              onPressed: () => _extendLock(const Duration(days: 7)),
                              icon: const Icon(Icons.add_circle_outline, size: 18),
                              label: Text(t('extend_7d')),
                            ),
                          ],
                        ),
                      ],
                    )
                  : Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(t('date_label'), style: const TextStyle(fontWeight: FontWeight.w600)),
                        const SizedBox(height: 10),
                        OutlinedButton.icon(
                          onPressed: _pickDateTime,
                          icon: const Icon(Icons.calendar_month_rounded),
                          label: Text(
                            _selectedDate == null
                                ? t('select_date')
                                : '${_selectedDate!.day.toString().padLeft(2, '0')}.${_selectedDate!.month.toString().padLeft(2, '0')}.${_selectedDate!.year} '
                                  '${_selectedDate!.hour.toString().padLeft(2, '0')}:${_selectedDate!.minute.toString().padLeft(2, '0')}',
                          ),
                          style: OutlinedButton.styleFrom(
                            minimumSize: const Size.fromHeight(48),
                            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                          ),
                        ),
                        const SizedBox(height: 12),
                        FilledButton.icon(
                          onPressed: _confirmLock,
                          icon: const Icon(Icons.lock_rounded),
                          label: Text(t('lock_btn'), style: const TextStyle(fontWeight: FontWeight.bold)),
                          style: FilledButton.styleFrom(
                            minimumSize: const Size.fromHeight(50),
                            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                          ),
                        ),
                      ],
                    ),
            ),
          ),
          const SizedBox(height: 14),
          Opacity(
            opacity: _isLocked ? 0.45 : 1.0,
            child: IgnorePointer(
              ignoring: _isLocked,
              child: Card(
                elevation: 0,
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(18),
                  side: BorderSide(color: cs.outlineVariant),
                ),
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Icon(Icons.block_rounded, color: cs.primary, size: 20),
                          const SizedBox(width: 8),
                          Text(
                            t('custom_windows_title'),
                            style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 15),
                          ),
                        ],
                      ),
                      const SizedBox(height: 6),
                      Text(
                        t('custom_windows_desc'),
                        style: TextStyle(fontSize: 12, color: cs.onSurfaceVariant),
                      ),
                      const SizedBox(height: 12),
                      Row(
                        children: [
                          Expanded(
                            child: TextField(
                              controller: _customWindowController,
                              enabled: !_isLocked,
                              onSubmitted: (_) => _addCustomWindow(),
                              decoration: InputDecoration(
                                hintText: t('custom_window_hint'),
                                isDense: true,
                                border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
                              ),
                            ),
                          ),
                          const SizedBox(width: 8),
                          FilledButton.tonalIcon(
                            onPressed: _isLocked ? null : _addCustomWindow,
                            icon: const Icon(Icons.add_rounded, size: 18),
                            label: Text(t('add_window_btn')),
                          ),
                        ],
                      ),
                      const SizedBox(height: 10),
                      if (_customWindows.isEmpty)
                        Text(
                          t('no_custom_windows'),
                          style: TextStyle(fontSize: 12, color: cs.onSurfaceVariant),
                        )
                      else
                        Wrap(
                          spacing: 8,
                          runSpacing: 6,
                          children: _customWindows
                              .map(
                                (winTitle) => InputChip(
                                  label: Text(winTitle),
                                  onDeleted: _isLocked ? null : () => _removeCustomWindow(winTitle),
                                ),
                              )
                              .toList(),
                        ),
                    ],
                  ),
                ),
              ),
            ),
          ),
          const SizedBox(height: 22),
          Text(t('perms_title'), style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
          const SizedBox(height: 10),
          PermTile(
            icon: Icons.accessibility_new_rounded,
            title: t('p1_title'),
            desc: t('p1_desc'),
            active: _accOk,
            requiredPerm: true,
            lockedGreyed: _isLocked && _accOk,
            statusText: _accOk ? t('state_on') : t('state_off'),
            onTap: () => _channel.invokeMethod('openAccessibility'),
          ),
          PermTile(
            icon: Icons.admin_panel_settings_rounded,
            title: t('p3_title'),
            desc: t('p3_desc'),
            active: _adminOk,
            requiredPerm: false,
            lockedGreyed: _isLocked && _adminOk,
            statusText: _adminOk ? t('state_on') : t('state_off'),
            onTap: () => _channel.invokeMethod('openAdmin'),
          ),
          PermTile(
            icon: Icons.battery_saver_rounded,
            title: t('p2_title'),
            desc: t('p2_desc'),
            active: _batteryOk,
            requiredPerm: false,
            lockedGreyed: _isLocked && _batteryOk,
            statusText: _batteryOk ? t('state_on') : t('state_off'),
            onTap: () => _channel.invokeMethod('openBattery'),
          ),
          PermTile(
            icon: Icons.rocket_launch_rounded,
            title: t('p4_title'),
            desc: t('p4_desc'),
            active: _autostartOk,
            requiredPerm: false,
            lockedGreyed: _isLocked && _autostartOk,
            statusText: _autostartOk ? t('state_on') : t('state_off'),
            onTap: () => _channel.invokeMethod('openAutostart'),
          ),
        ],
      ),
    );
  }
}
"""
    write_file(os.path.join(lib_dir, "features/lock/home_screen.dart"), home_screen)

    settings_screen = """import 'dart:convert';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../../core/app_strings.dart';
import '../special_modes/special_codes.dart';

class SettingsScreen extends StatefulWidget {
  final String lang;
  final bool isDark;
  final String commandText;
  final ValueChanged<bool> onThemeChanged;
  final ValueChanged<String> onLanguageChanged;
  final ValueChanged<String> onCommandTextChanged;

  const SettingsScreen({
    super.key,
    required this.lang,
    required this.isDark,
    required this.commandText,
    required this.onThemeChanged,
    required this.onLanguageChanged,
    required this.onCommandTextChanged,
  });

  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  static const MethodChannel _channel = MethodChannel('com.dominik.dns_locker/native');
  late final TextEditingController _commandController;
  bool _checkingUpdate = false;
  bool _downloadingUpdate = false;

  String t(String key) => AppStrings.get(widget.lang, key);

  @override
  void initState() {
    super.initState();
    _commandController = TextEditingController(text: widget.commandText);
  }

  @override
  void dispose() {
    _commandController.dispose();
    super.dispose();
  }

  void _onCommandChanged(String value) {
    widget.onCommandTextChanged(value);
  }

  void _clearCommand() {
    _commandController.clear();
    widget.onCommandTextChanged('');
  }

  bool _isNewerVersion(String remoteTag, String current) {
    final cleanRemote = remoteTag.replaceAll(RegExp(r'[^0-9.]'), '');
    final cleanCurrent = current.replaceAll(RegExp(r'[^0-9.]'), '');
    final rParts = cleanRemote.split('.').map((e) => int.tryParse(e) ?? 0).toList();
    final cParts = cleanCurrent.split('.').map((e) => int.tryParse(e) ?? 0).toList();
    final len = rParts.length > cParts.length ? rParts.length : cParts.length;
    for (int i = 0; i < len; i++) {
      final r = i < rParts.length ? rParts[i] : 0;
      final c = i < cParts.length ? cParts[i] : 0;
      if (r > c) return true;
      if (r < c) return false;
    }
    return false;
  }

  Future<void> _openReleasesInBrowser() async {
    try {
      await _channel.invokeMethod('openUrl', {'url': 'https://github.com/$kGithubRepo/releases/latest'});
    } catch (_) {}
  }

  Future<void> _checkForUpdates() async {
    if (_checkingUpdate || _downloadingUpdate) return;
    setState(() => _checkingUpdate = true);

    try {
      final client = HttpClient()..connectionTimeout = const Duration(seconds: 15);
      final req = await client.getUrl(Uri.parse('https://api.github.com/repos/$kGithubRepo/releases/latest'));
      req.headers.set('Accept', 'application/vnd.github+json');
      req.headers.set('User-Agent', 'DNS-Locker-App');
      final res = await req.close();

      if (res.statusCode == 200) {
        final raw = await res.transform(utf8.decoder).join();
        final jsonMap = json.decode(raw) as Map<String, dynamic>;
        final tagName = (jsonMap['tag_name'] ?? '').toString();
        final body = (jsonMap['body'] ?? '').toString();
        final htmlUrl = (jsonMap['html_url'] ?? 'https://github.com/$kGithubRepo/releases/latest').toString();
        final assets = (jsonMap['assets'] as List?) ?? [];

        String? apkUrl;
        for (final asset in assets) {
          final name = (asset['name'] ?? '').toString().toLowerCase();
          if (name.endsWith('.apk')) {
            apkUrl = (asset['browser_download_url'] ?? '').toString();
            break;
          }
        }

        if (!mounted) return;
        if (apkUrl != null && apkUrl.isNotEmpty && _isNewerVersion(tagName, kAppVersion)) {
          _showUpdateDialog(tagName, body, apkUrl, htmlUrl);
        } else {
          ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t('up_to_date'))));
        }
      } else {
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(content: Text('${t('update_error')} (HTTP ${res.statusCode})')),
          );
        }
      }
      client.close();
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('${t('update_error')} $e')));
      }
    } finally {
      if (mounted) setState(() => _checkingUpdate = false);
    }
  }

  void _showUpdateDialog(String versionTag, String notes, String apkUrl, String htmlUrl) {
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        icon: const Icon(Icons.system_update_rounded, size: 40),
        title: Text('${t('update_available')}: $versionTag'),
        content: notes.trim().isNotEmpty ? Text(notes.trim()) : null,
        actions: [
          TextButton(
            onPressed: () async {
              Navigator.pop(ctx);
              await _channel.invokeMethod('openUrl', {'url': htmlUrl});
            },
            child: Text(t('open_browser')),
          ),
          FilledButton(
            onPressed: () async {
              Navigator.pop(ctx);
              setState(() => _downloadingUpdate = true);
              try {
                await _channel.invokeMethod('downloadAndInstallApk', {'url': apkUrl});
              } on PlatformException catch (e) {
                if (mounted) {
                  ScaffoldMessenger.of(context).showSnackBar(
                    SnackBar(content: Text(e.message ?? t('update_error'))),
                  );
                }
              } catch (_) {
                if (mounted) {
                  ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t('update_error'))));
                }
              } finally {
                if (mounted) setState(() => _downloadingUpdate = false);
              }
            },
            child: Text(t('install_now')),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final bool snowActive = CommandFieldRules.isSnowActiveFromField(widget.commandText);
    final String? cmdStatus = CommandFieldRules.describeCommand(widget.commandText);

    return Scaffold(
      appBar: AppBar(title: Text(t('settings'))),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          SwitchListTile(
            secondary: const Icon(Icons.dark_mode_rounded),
            title: Text(t('dark_mode')),
            value: widget.isDark,
            onChanged: widget.onThemeChanged,
          ),
          ListTile(
            leading: const Icon(Icons.language_rounded),
            title: Text(t('language')),
            trailing: DropdownButton<String>(
              value: widget.lang,
              underline: const SizedBox(),
              items: const [
                DropdownMenuItem(value: 'sk', child: Text('Slovenčina')),
                DropdownMenuItem(value: 'en', child: Text('English')),
              ],
              onChanged: (val) {
                if (val != null) widget.onLanguageChanged(val);
              },
            ),
          ),
          const SizedBox(height: 8),
          TextField(
            controller: _commandController,
            onChanged: _onCommandChanged,
            decoration: InputDecoration(
              labelText: t('command_field'),
              hintText: t('command_hint'),
              helperText: snowActive
                  ? t('snow_active_hint')
                  : (cmdStatus == 'unknown' ? t('unknown_command') : null),
              prefixIcon: const Icon(Icons.terminal_rounded),
              suffixIcon: _commandController.text.isNotEmpty
                  ? IconButton(
                      icon: const Icon(Icons.clear_rounded),
                      onPressed: _clearCommand,
                    )
                  : null,
              border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
            ),
          ),
          const SizedBox(height: 12),
          ListTile(
            leading: const Icon(Icons.system_update_rounded),
            title: Text(t('check_update')),
            subtitle: Text(_downloadingUpdate ? t('downloading_update') : t('check_update_desc')),
            trailing: (_checkingUpdate || _downloadingUpdate)
                ? const SizedBox(width: 22, height: 22, child: CircularProgressIndicator(strokeWidth: 2.5))
                : const Icon(Icons.refresh_rounded),
            onTap: _checkForUpdates,
            onLongPress: _openReleasesInBrowser,
          ),
          const Divider(height: 32),
          ListTile(
            leading: const Icon(Icons.info_outline_rounded),
            title: Text(t('version')),
            trailing: const Text(kAppVersion),
          ),
          ListTile(
            leading: const Icon(Icons.event_rounded),
            title: Text(t('build_date')),
            trailing: const Text(kBuildDate),
          ),
          ListTile(
            leading: const Icon(Icons.person_rounded),
            title: Text(t('author')),
            trailing: const Text(kAuthor, style: TextStyle(fontWeight: FontWeight.bold)),
          ),
        ],
      ),
    );
  }
}
"""
    write_file(os.path.join(lib_dir, "features/settings/settings_screen.dart"), settings_screen)

    main_dart = """import 'package:flutter/material.dart';
import 'features/lock/home_screen.dart';
import 'features/special_modes/snow_overlay.dart';
import 'features/special_modes/special_codes.dart';

void main() {
  runApp(const DnsLockerApp());
}

class DnsLockerApp extends StatefulWidget {
  const DnsLockerApp({super.key});

  @override
  State<DnsLockerApp> createState() => _DnsLockerAppState();
}

class _DnsLockerAppState extends State<DnsLockerApp> {
  ThemeMode _themeMode = ThemeMode.dark;
  String _lang = 'sk';
  String _commandText = '';

  @override
  Widget build(BuildContext context) {
    final bool snowActive = CommandFieldRules.isSnowActiveFromField(_commandText);

    return MaterialApp(
      title: 'DNS Locker',
      debugShowCheckedModeBanner: false,
      themeMode: _themeMode,
      theme: ThemeData(
        useMaterial3: true,
        colorSchemeSeed: const Color(0xFF6D28D9),
        brightness: Brightness.light,
      ),
      darkTheme: ThemeData(
        useMaterial3: true,
        colorSchemeSeed: const Color(0xFF8B5CF6),
        brightness: Brightness.dark,
      ),
      builder: (context, child) => SnowOverlay(
        enabled: snowActive,
        child: child ?? const SizedBox.shrink(),
      ),
      home: HomeScreen(
        lang: _lang,
        isDark: _themeMode == ThemeMode.dark,
        commandText: _commandText,
        onThemeChanged: (val) => setState(() => _themeMode = val ? ThemeMode.dark : ThemeMode.light),
        onLanguageChanged: (val) => setState(() => _lang = val),
        onCommandTextChanged: (val) => setState(() => _commandText = val),
      ),
    );
  }
}
"""
    write_file(os.path.join(lib_dir, "main.dart"), main_dart)


def main() -> None:
    write_file(os.path.join(ROOT, "version.json"), json.dumps(VERSION_DATA, indent=2, ensure_ascii=False))
    write_gitignore()
    clean_old_clutter()
    ensure_flutter_project()
    write_gradle_config()
    write_android_sources()
    write_dart_sources()
    print("\n[DONE] Projekt DNS Locker je pripravený.")


if __name__ == "__main__":
    main()

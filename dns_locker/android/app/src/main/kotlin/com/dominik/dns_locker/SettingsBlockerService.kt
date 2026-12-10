package com.dominik.dns_locker

import android.accessibilityservice.AccessibilityService
import android.content.Intent
import android.os.SystemClock
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo

class SettingsBlockerService : AccessibilityService() {

    companion object {
        @Volatile
        var isServiceRunning: Boolean = false
    }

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

    override fun onServiceConnected() {
        super.onServiceConnected()
        isServiceRunning = true
    }

    override fun onUnbind(intent: Intent?): Boolean {
        isServiceRunning = false
        return super.onUnbind(intent)
    }

    override fun onDestroy() {
        isServiceRunning = false
        super.onDestroy()
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {
        isServiceRunning = true
        if (MonotonicTimer.getRemainingMillis(this) <= 0L) {
            rapidBlockCount = 0
            return
        }

        val eventPkg = event?.packageName?.toString() ?: ""
        val customWindows = MonotonicTimer.getCustomWindows(this)
            .map { it.lowercase() }
            .filter { it.isNotEmpty() }

        val collected = mutableListOf<String>()
        val viewIds = mutableListOf<String>()
        var hasEditableInput = false
        var hasTargetPkg = isTargetPackage(eventPkg)

        event?.text?.forEach { cs ->
            val t = cs?.toString()?.trim()
            if (!t.isNullOrEmpty()) collected.add(t.lowercase())
        }

        try {
            for (win in windows) {
                val root = win.root ?: continue
                val pkg = root.packageName?.toString() ?: ""
                if (pkg == packageName) continue
                if (isTargetPackage(pkg) || customWindows.isNotEmpty()) {
                    hasTargetPkg = true
                    if (collectWindowInfo(root, collected, viewIds)) {
                        hasEditableInput = true
                    }
                }
            }
        } catch (_: Exception) {}

        try {
            rootInActiveWindow?.let { active ->
                val pkg = active.packageName?.toString() ?: ""
                if (pkg != packageName && (isTargetPackage(pkg) || customWindows.isNotEmpty())) {
                    hasTargetPkg = true
                    if (collectWindowInfo(active, collected, viewIds)) {
                        hasEditableInput = true
                    }
                }
            }
        } catch (_: Exception) {}

        if (!hasTargetPkg || (collected.isEmpty() && viewIds.isEmpty())) return

        val joinedText = collected.joinToString(" | ")
        val joinedIds = viewIds.joinToString(" | ")

        val matchesKeyword = dnsKeywords.any { kw -> joinedText.contains(kw) }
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
            (joinedText.contains("dns locker") && protectionKeywords.any { kw -> joinedText.contains(kw) })

        val matchesCustomWindow = customWindows.any { kw ->
            joinedText.contains(kw) || eventPkg.lowercase().contains(kw)
        }

        if (matchesKeyword || matchesResourceId || isDnsInputDialog || isDnsLockerProtectionWindow || matchesCustomWindow) {
            val now = SystemClock.elapsedRealtime()
            if (now - lastActionTimestamp > 140L) {
                if (now - lastActionTimestamp < 1200L) {
                    rapidBlockCount++
                } else {
                    rapidBlockCount = 1
                }
                lastActionTimestamp = now

                if (rapidBlockCount >= 3) {
                    rapidBlockCount = 0
                    performGlobalAction(GLOBAL_ACTION_HOME)
                } else {
                    performGlobalAction(GLOBAL_ACTION_BACK)
                }
            }
        }
    }

    private fun isTargetPackage(pkg: String): Boolean {
        if (pkg.isEmpty() || pkg == packageName) return false
        return pkg == "android" ||
               pkg.contains("settings", ignoreCase = true) ||
               pkg.contains("securitycenter", ignoreCase = true) ||
               pkg.contains("networkstack", ignoreCase = true) ||
               pkg.contains("permissioncontroller", ignoreCase = true)
    }

    private fun collectWindowInfo(
        root: AccessibilityNodeInfo?,
        texts: MutableList<String>,
        ids: MutableList<String>
    ): Boolean {
        if (root == null) return false

        var foundEditable = false
        val queue = ArrayDeque<AccessibilityNodeInfo>()
        queue.add(root)
        var visited = 0

        while (queue.isNotEmpty() && visited < 400 && texts.size < 160) {
            val node = queue.removeFirst()
            visited++

            if (node.isEditable) {
                foundEditable = true
            }

            val idName = node.viewIdResourceName
            if (!idName.isNullOrEmpty() && idName !in ids && ids.size < 80) {
                ids.add(idName)
            }

            val rawText = node.text?.toString()?.trim()
            if (!rawText.isNullOrEmpty()) {
                val lower = rawText.lowercase()
                if (lower !in texts) texts.add(lower)
            }

            val rawDesc = node.contentDescription?.toString()?.trim()
            if (!rawDesc.isNullOrEmpty()) {
                val lowerDesc = rawDesc.lowercase()
                if (lowerDesc !in texts) texts.add(lowerDesc)
            }

            for (i in 0 until node.childCount) {
                val child = node.getChild(i)
                if (child != null) {
                    queue.add(child)
                }
            }
        }

        return foundEditable
    }

    override fun onInterrupt() {}
}

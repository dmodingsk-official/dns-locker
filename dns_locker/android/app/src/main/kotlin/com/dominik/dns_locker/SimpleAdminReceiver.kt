package com.dominik.dns_locker

import android.app.admin.DeviceAdminReceiver
import android.content.Context
import android.content.Intent

class SimpleAdminReceiver : DeviceAdminReceiver() {
    override fun onDisableRequested(context: Context, intent: Intent): CharSequence {
        if (MonotonicTimer.getRemainingMillis(context) > 0L) {
            return "DNS Locker je momentálne uzamknutý až do vypršania odpočtu."
        }
        return "Ochrana proti odinštalovaniu bude vypnutá."
    }
}

package com.dominik.dns_locker

import android.app.admin.DeviceAdminReceiver
import android.content.Context
import android.content.Intent

class SpravcaZariadenia : DeviceAdminReceiver() {
    override fun onDisableRequested(context: Context, intent: Intent): CharSequence {
        if (Casovac.zistiZostavajuciCas(context) > 0L) {
            return "DNS Locker je momentálne uzamknutý až do vypršania odpočtu."
        }
        return "Ochrana proti odinštalovaniu bude vypnutá."
    }
}

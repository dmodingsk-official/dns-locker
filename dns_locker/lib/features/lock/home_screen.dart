import 'dart:async';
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

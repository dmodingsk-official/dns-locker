import 'dart:convert';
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

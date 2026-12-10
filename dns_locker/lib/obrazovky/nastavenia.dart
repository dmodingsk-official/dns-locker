import 'dart:convert';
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
}

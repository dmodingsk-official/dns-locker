import 'dart:async';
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
}

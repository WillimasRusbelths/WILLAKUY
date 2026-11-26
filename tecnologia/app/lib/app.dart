import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';

import 'domain/consulta_repository.dart';
import 'presentation/documentos_page.dart';
import 'presentation/plazas_page.dart';
import 'presentation/theme.dart';
import 'presentation/widgets/brand.dart';

class WillakuyApp extends StatelessWidget {
  const WillakuyApp({super.key, required this.repository});
  final ConsultaRepository repository;

  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'WILLAKUY',
    debugShowCheckedModeBanner: false,
    locale: const Locale('es'),
    supportedLocales: const [Locale('es')],
    localizationsDelegates: GlobalMaterialLocalizations.delegates,
    theme: willakuyTheme(),
    home: _Shell(repository: repository),
  );
}

class _Shell extends StatefulWidget {
  const _Shell({required this.repository});
  final ConsultaRepository repository;
  @override
  State<_Shell> createState() => _ShellState();
}

class _ShellState extends State<_Shell> {
  int _selected = 0;

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, size) {
      final wide = size.maxWidth >= 760;
      return Scaffold(
        appBar: AppBar(
          toolbarHeight: wide ? 84 : 68,
          titleSpacing: wide ? 40 : 20,
          title: const WillakuyBrand(),
          bottom: const PreferredSize(
            preferredSize: Size.fromHeight(1),
            child: Divider(height: 1),
          ),
          actions: wide
              ? [
                  _navigation('Documentos', Icons.chat_bubble_outline, 0),
                  const SizedBox(width: 16),
                  _navigation('Plazas', Icons.work_outline, 1),
                  const SizedBox(width: 40),
                ]
              : null,
        ),
        body: IndexedStack(
          index: _selected,
          children: [
            DocumentosPage(
              repository: widget.repository,
              usarPortada: true,
              respuestaInicial: true,
              onPlazas: () => setState(() => _selected = 1),
            ),
            Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 1120),
                child: PlazasPage(repository: widget.repository),
              ),
            ),
          ],
        ),
        bottomNavigationBar: wide
            ? null
            : NavigationBar(
                backgroundColor: Colors.white,
                indicatorColor: WillakuyColors.pale,
                selectedIndex: _selected,
                onDestinationSelected: (index) =>
                    setState(() => _selected = index),
                destinations: const [
                  NavigationDestination(
                    icon: Icon(Icons.chat_bubble_outline),
                    selectedIcon: Icon(Icons.chat_bubble),
                    label: 'Documentos',
                  ),
                  NavigationDestination(
                    icon: Icon(Icons.work_outline),
                    selectedIcon: Icon(Icons.work),
                    label: 'Plazas',
                  ),
                ],
              ),
      );
    },
  );

  Widget _navigation(String title, IconData icon, int index) => TextButton.icon(
    style: TextButton.styleFrom(
      backgroundColor: _selected == index
          ? WillakuyColors.pale
          : Colors.transparent,
      foregroundColor: WillakuyColors.navy,
      padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 18),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
    ),
    onPressed: () => setState(() => _selected = index),
    icon: Icon(icon, size: 20),
    label: Text(title),
  );
}

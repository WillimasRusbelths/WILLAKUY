import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';

import 'domain/asistente_plazas_repository.dart';
import 'domain/consulta_repository.dart';
import 'presentation/asistente_plazas_page.dart';
import 'presentation/documentos_page.dart';
import 'presentation/plazas_page.dart';

class WillakuyApp extends StatelessWidget {
  const WillakuyApp({
    super.key,
    required this.repository,
    this.asistente,
  });

  final ConsultaRepository repository;
  final AsistentePlazasRepository? asistente;

  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'WILLAKUY',
    debugShowCheckedModeBanner: false,
    locale: const Locale('es'),
    supportedLocales: const [Locale('es')],
    localizationsDelegates: GlobalMaterialLocalizations.delegates,
    theme: ThemeData(
      useMaterial3: true,
      fontFamily: 'RobotoLocal',
      colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF174E46)),
      scaffoldBackgroundColor: const Color(0xFFF4F7F5),
      appBarTheme: const AppBarTheme(backgroundColor: Color(0xFFF4F7F5)),
    ),
    home: DefaultTabController(
      length: asistente == null ? 2 : 3,
      child: Scaffold(
        appBar: AppBar(
          title: const Text(
            'WILLAKUY',
            style: TextStyle(fontWeight: FontWeight.w700, letterSpacing: 2),
          ),
          bottom: TabBar(
            tabs: [
              const Tab(icon: Icon(Icons.work_outline), text: 'Plazas'),
              const Tab(
                icon: Icon(Icons.description_outlined),
                text: 'Documentos',
              ),
              if (asistente != null)
                const Tab(icon: Icon(Icons.chat_outlined), text: 'Asistente'),
            ],
          ),
        ),
        body: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 1000),
            child: TabBarView(
              children: [
                PlazasPage(repository: repository),
                DocumentosPage(repository: repository),
                if (asistente case final asistente?)
                  AsistentePlazasPage(repository: asistente),
              ],
            ),
          ),
        ),
      ),
    ),
  );
}

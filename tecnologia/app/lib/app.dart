import 'package:flutter/material.dart';
import 'domain/admin_repository.dart';
import 'presentation/admin/admin_access_controller.dart';
import 'presentation/admin/admin_access_view.dart';
import 'presentation/admin/admin_brand_access.dart';
import 'package:flutter_localizations/flutter_localizations.dart';

import 'domain/consulta_repository.dart';
import 'domain/seguimientos_repository.dart';
import 'presentation/seguimientos_controller.dart';
import 'presentation/seguimientos_page.dart';
import 'domain/catalogo_repository.dart';
import 'presentation/explorar_page.dart';
import 'presentation/publicacion_page.dart';
import 'presentation/documentos_page.dart';
import 'presentation/plazas_page.dart';
import 'presentation/theme.dart';
import 'presentation/widgets/brand.dart';
import 'presentation/widgets/ultimas_publicaciones.dart';

class WillakuyApp extends StatefulWidget {
  const WillakuyApp({
    super.key,
    required this.repository,
    this.catalogo = const CatalogoPendiente(),
    this.seguimientos,
    this.administracion,
    this.googleClientId = '',
    this.googleButton,
    this.initialRoute,
  });
  final AdminRepository? administracion;
  final String googleClientId;
  final AdminGoogleButtonBuilder? googleButton;
  final String? initialRoute;
  final SeguimientosRepository? seguimientos;
  final CatalogoRepository catalogo;
  final ConsultaRepository repository;

  @override
  State<WillakuyApp> createState() => _WillakuyAppState();
}

class _WillakuyAppState extends State<WillakuyApp> {
  SeguimientosController? _seguimientos;
  AdminAccessController? _admin;
  @override
  void initState() {
    super.initState();
    if (widget.administracion != null) {
      _admin = AdminAccessController(
        widget.administracion!,
        clientId: widget.googleClientId,
      );
    }
    if (widget.seguimientos != null) {
      _seguimientos = SeguimientosController(widget.seguimientos!);
      _seguimientos!.actualizar(pagina: 1);
    }
  }

  @override
  void dispose() {
    _seguimientos?.dispose();
    _admin?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final app = MaterialApp(
      title: 'WILLAKUY',
      debugShowCheckedModeBanner: false,
      locale: const Locale('es'),
      supportedLocales: const [Locale('es')],
      localizationsDelegates: GlobalMaterialLocalizations.delegates,
      theme: willakuyTheme(),
      initialRoute:
          widget.initialRoute ??
          (_admin != null && Uri.base.path == '/admin' ? '/admin' : null),
      routes: {
        if (_admin != null)
          '/admin': (_) => AdminEntryPage(
            controller: _admin!,
            googleButton: widget.googleButton,
          ),
      },
      home: _Shell(
        repository: widget.repository,
        catalogo: widget.catalogo,
        admin: _admin,
        googleButton: widget.googleButton,
      ),
    );
    return _seguimientos == null
        ? app
        : SeguimientosScope(controller: _seguimientos!, child: app);
  }
}

class _Shell extends StatefulWidget {
  const _Shell({
    required this.repository,
    required this.catalogo,
    this.admin,
    this.googleButton,
  });
  final AdminAccessController? admin;
  final AdminGoogleButtonBuilder? googleButton;
  final CatalogoRepository catalogo;
  final ConsultaRepository repository;
  @override
  State<_Shell> createState() => _ShellState();
}

class _ShellState extends State<_Shell> {
  int _selected = 0;
  final _documentos = DocumentosController();
  final _brandFocus = FocusNode(debugLabel: 'WILLAKUY');
  bool _openingAdmin = false;

  Future<void> _openAdmin() async {
    if (_openingAdmin || widget.admin == null) return;
    _openingAdmin = true;
    try {
      final allowed = await mostrarAccesoAdministrativo(
        context,
        widget.admin!,
        googleButton: widget.googleButton,
      );
      if (mounted && allowed) await Navigator.of(context).pushNamed('/admin');
    } finally {
      _openingAdmin = false;
      if (mounted) _brandFocus.requestFocus();
    }
  }

  Widget _brand({bool compact = false}) {
    final logo = WillakuyBrand(compact: compact);
    return widget.admin == null
        ? logo
        : AdminBrandAccess(
            focusNode: _brandFocus,
            onOpen: _openAdmin,
            onTap: () {
              _documentos.volverAlInicio();
              _select(0);
            },
            child: logo,
          );
  }

  @override
  void dispose() {
    _documentos.dispose();
    _brandFocus.dispose();
    super.dispose();
  }

  void _select(int index) {
    if (index < 0 || index > 3) return;
    if (index == 3) SeguimientosScope.maybeOf(context)?.actualizar();
    setState(() => _selected = index);
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: _documentos,
    builder: (context, _) => LayoutBuilder(
      builder: (context, size) {
        final wide = size.maxWidth >= 900;
        final consulta = _selected == 0 && _documentos.enConsulta;
        return Scaffold(
          appBar: AppBar(
            toolbarHeight: wide ? 76 : 60,
            titleSpacing: wide ? 32 : 20,
            leading: consulta && !wide
                ? IconButton(
                    tooltip: 'Volver al inicio',
                    onPressed: _documentos.volverAlInicio,
                    icon: const Icon(Icons.arrow_back),
                  )
                : null,
            title: wide
                ? Row(
                    children: [
                      _brand(),
                      const SizedBox(width: 32),
                      _navigation('Consultar', 0),
                      _navigation('Explorar', 1),
                      _navigation('Plazas', 2),
                      _navigation('Seguimientos', 3),
                      const Spacer(),
                      if (consulta)
                        IconButton(
                          tooltip: 'Volver al inicio',
                          onPressed: _documentos.volverAlInicio,
                          icon: const Icon(Icons.arrow_back),
                        ),
                      if (_selected == 0) _modoConsulta(),
                      _avisos(),
                    ],
                  )
                : consulta
                ? const Text(
                    'Consulta',
                    style: TextStyle(fontSize: 18, fontWeight: FontWeight.w700),
                  )
                : FittedBox(
                    fit: BoxFit.scaleDown,
                    alignment: Alignment.centerLeft,
                    child: _brand(compact: true),
                  ),
            bottom: const PreferredSize(
              preferredSize: Size.fromHeight(1),
              child: Divider(height: 1),
            ),
            actions: wide
                ? null
                : consulta
                ? [_modoConsulta(), _avisos()]
                : [
                    if (_selected == 0) _modoConsulta(),
                    _avisos(),
                    const SizedBox(width: 8),
                  ],
          ),
          body: SafeArea(
            top: false,
            child: IndexedStack(
              index: _selected,
              children: [
                DocumentosPage(
                  repository: widget.repository,
                  controller: _documentos,
                  usarPortada: true,
                  respuestaInicial: true,
                  recientes: widget.catalogo is CatalogoPendiente
                      ? null
                      : UltimasPublicaciones(
                          repository: widget.catalogo,
                          onAbrir: (id) => Navigator.of(context).push(
                            MaterialPageRoute<void>(
                              builder: (_) => PublicacionPage(
                                repository: widget.catalogo,
                                id: id,
                              ),
                            ),
                          ),
                        ),
                  onPlazas: () => _select(2),
                  onPublicacion: (cita) => Navigator.of(context).push(
                    MaterialPageRoute<void>(
                      builder: (_) => PublicacionPage(
                        repository: widget.catalogo,
                        cita: cita,
                      ),
                    ),
                  ),
                ),
                ExplorarPage(repository: widget.catalogo),
                Center(
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(maxWidth: 1200),
                    child: PlazasPage(repository: widget.repository),
                  ),
                ),
                SeguimientosPage(catalogo: widget.catalogo),
              ],
            ),
          ),
          bottomNavigationBar: wide || consulta
              ? null
              : NavigationBar(
                  height: 76,
                  backgroundColor: Colors.white,
                  surfaceTintColor: Colors.transparent,
                  indicatorColor: WillakuyColors.navy,
                  labelTextStyle: WidgetStateProperty.resolveWith(
                    (states) => TextStyle(
                      fontSize: 11,
                      fontWeight: states.contains(WidgetState.selected)
                          ? FontWeight.w700
                          : FontWeight.w400,
                      color: WillakuyColors.navy,
                    ),
                  ),
                  selectedIndex: _selected,
                  onDestinationSelected: _select,
                  destinations: const [
                    NavigationDestination(
                      icon: Icon(Icons.search, color: WillakuyColors.navy),
                      selectedIcon: Icon(Icons.search, color: Colors.white),
                      label: 'Consultar',
                    ),
                    NavigationDestination(
                      icon: Icon(
                        Icons.layers_outlined,
                        color: WillakuyColors.muted,
                      ),
                      label: 'Explorar',
                      selectedIcon: Icon(
                        Icons.layers_outlined,
                        color: Colors.white,
                      ),
                      tooltip: 'Explorar',
                    ),
                    NavigationDestination(
                      icon: Icon(
                        Icons.work_outline,
                        color: WillakuyColors.navy,
                      ),
                      selectedIcon: Icon(
                        Icons.work_outline,
                        color: Colors.white,
                      ),
                      label: 'Plazas',
                    ),
                    NavigationDestination(
                      icon: Icon(
                        Icons.bookmark_border,
                        color: WillakuyColors.muted,
                      ),
                      label: 'Seguimientos',
                      tooltip: 'Seguimientos',
                    ),
                  ],
                ),
        );
      },
    ),
  );

  Widget _modoConsulta() => PopupMenuButton<bool>(
    tooltip: 'Modo de consulta',
    icon: const Icon(Icons.more_horiz),
    onSelected: (respuesta) =>
        _documentos.seleccionarModo(respuesta: respuesta),
    itemBuilder: (context) => const [
      PopupMenuItem(value: true, child: Text('Respuesta con citas')),
      PopupMenuItem(value: false, child: Text('Buscar fragmentos')),
    ],
  );

  Widget _avisos() {
    final c = SeguimientosScope.maybeOf(context);
    return IconButton(
      tooltip: c == null ? 'Avisos' : 'Avisos · ${c.pendientes} pendientes',
      onPressed: () {
        c?.actualizar(pagina: 1);
        Navigator.of(context).push(
          MaterialPageRoute<void>(
            builder: (_) => Scaffold(
              appBar: AppBar(title: const Text('Avisos')),
              body: SafeArea(
                child: SeguimientosPage(
                  catalogo: widget.catalogo,
                  avisos: true,
                ),
              ),
            ),
          ),
        );
      },
      icon: Badge(
        isLabelVisible: c != null && c.pendientes > 0,
        label: Text('${c?.pendientes ?? 0}'),
        child: const Icon(Icons.notifications_none_outlined),
      ),
    );
  }

  Widget _navigation(String title, int index) => Padding(
    padding: const EdgeInsets.symmetric(horizontal: 8),
    child: Column(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        Tooltip(
          message: title,
          child: TextButton(
            style: TextButton.styleFrom(
              foregroundColor: WillakuyColors.navy,
              disabledForegroundColor: WillakuyColors.muted,
              textStyle: TextStyle(
                fontFamily: 'RobotoLocal',
                fontSize: 14,
                fontWeight: _selected == index
                    ? FontWeight.w700
                    : FontWeight.w400,
              ),
              minimumSize: const Size(64, 42),
            ),
            onPressed: () => _select(index),
            child: Text(title),
          ),
        ),
        Container(
          height: 2,
          width: 70,
          color: _selected == index ? WillakuyColors.navy : Colors.transparent,
        ),
      ],
    ),
  );
}

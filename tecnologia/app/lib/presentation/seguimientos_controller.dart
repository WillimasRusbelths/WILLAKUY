import 'package:flutter/widgets.dart';
import '../domain/consulta_repository.dart';
import '../domain/seguimientos_repository.dart';

class SeguimientosController extends ChangeNotifier
    with WidgetsBindingObserver {
  SeguimientosController(this.repository) {
    WidgetsBinding.instance.addObserver(this);
  }
  final SeguimientosRepository repository;
  List<Seguimiento> seguimientos = const [];
  PaginaAvisos? paginaAvisos;
  String? error;
  bool cargando = false, modificando = false, listo = false;
  bool _cerrado = false;
  Future<void> Function()? _reintento;
  bool get ocupado => cargando || modificando;
  int get pendientes => paginaAvisos?.pendientes ?? 0;
  bool sigue(String id, AlcanceSeguimiento a) =>
      seguimientos.any((s) => s.publicacion.id == id && s.alcance == a);
  void _notificar() {
    if (!_cerrado) notifyListeners();
  }

  void _fallo(Object e, Future<void> Function() reintento) {
    error = e is ConsultaFailure
        ? e.mensaje
        : 'No se pudo completar la operación. Puedes reintentar.';
    _reintento = reintento;
  }

  Future<void> reintentar() async {
    await (_reintento?.call() ?? actualizar());
  }

  Future<void> actualizar({int? pagina}) async {
    if (ocupado || _cerrado) return;
    final solicitada = pagina ?? paginaAvisos?.pagina ?? 1;
    cargando = true;
    error = null;
    _notificar();
    try {
      final resultados = await Future.wait<Object>([
        repository.listar(),
        repository.avisos(solicitada),
      ]);
      if (_cerrado) return;
      seguimientos = resultados[0] as List<Seguimiento>;
      paginaAvisos = resultados[1] as PaginaAvisos;
      listo = true;
      _reintento = null;
    } catch (e) {
      if (!_cerrado) _fallo(e, () => actualizar(pagina: solicitada));
    } finally {
      cargando = false;
      _notificar();
    }
  }

  Future<void> cambiar(String id, AlcanceSeguimiento a, bool seguir) async {
    if (ocupado || _cerrado) return;
    modificando = true;
    error = null;
    _notificar();
    try {
      if (seguir) {
        final s = await repository.seguir(id, a);
        if (_cerrado) return;
        seguimientos = [
          s,
          ...seguimientos.where(
            (s) => !(s.publicacion.id == id && s.alcance == a),
          ),
        ];
      } else {
        await repository.dejarDeSeguir(id, a);
        if (_cerrado) return;
        seguimientos = seguimientos
            .where((s) => !(s.publicacion.id == id && s.alcance == a))
            .toList();
      }
      _reintento = null;
    } catch (e) {
      if (!_cerrado) _fallo(e, () => cambiar(id, a, seguir));
    } finally {
      modificando = false;
      _notificar();
    }
  }

  Future<void> leer(Aviso aviso) async {
    if (ocupado || !aviso.pendiente || _cerrado) return;
    modificando = true;
    error = null;
    _notificar();
    try {
      final leido = await repository.leer(aviso.id);
      if (_cerrado) return;
      final p = paginaAvisos;
      if (p != null) {
        paginaAvisos = PaginaAvisos(
          items: p.items.map((a) => a.id == leido.id ? leido : a).toList(),
          pagina: p.pagina,
          total: p.total,
          pendientes: p.pendientes > 0 ? p.pendientes - 1 : 0,
        );
      }
      _reintento = null;
    } catch (e) {
      if (!_cerrado) _fallo(e, () => leer(aviso));
    } finally {
      modificando = false;
      _notificar();
    }
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) actualizar();
  }

  @override
  void dispose() {
    _cerrado = true;
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }
}

class SeguimientosScope extends InheritedNotifier<SeguimientosController> {
  const SeguimientosScope({
    super.key,
    required SeguimientosController controller,
    required super.child,
  }) : super(notifier: controller);
  static SeguimientosController? maybeOf(BuildContext context) =>
      context.dependOnInheritedWidgetOfExactType<SeguimientosScope>()?.notifier;
}

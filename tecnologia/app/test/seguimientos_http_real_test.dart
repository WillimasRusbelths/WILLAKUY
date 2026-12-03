// Solo se activa con el entorno aislado de acceptance_seguimientos.py.
import 'dart:convert';
import 'dart:io';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:willakuy_app/core/app_config.dart';
import 'package:willakuy_app/data/credencial_store.dart';
import 'package:willakuy_app/data/http_seguimientos_repository.dart';
import 'package:willakuy_app/domain/seguimientos_repository.dart';

class _CredencialPrueba implements CredencialStore {
  String? valor;
  @override
  Future<String?> leer() async => valor;
  @override
  Future<void> guardar(String v) async {
    valor = v;
  }

  @override
  Future<void> borrar() async {
    valor = null;
  }
}

void main() {
  const api = String.fromEnvironment('SEGUIMIENTOS_API_URL');
  const web = String.fromEnvironment('SEGUIMIENTOS_TEST_WEB');
  test(
    'API y PostgreSQL reales: dos instalaciones, repetición, aviso, lectura y baja',
    () async {
      HttpOverrides.global = null;
      final client = http.Client();
      addTearDown(client.close);
      final store = _CredencialPrueba();
      HttpSeguimientosRepository repo(CredencialStore s) =>
          HttpSeguimientosRepository(
            config: AppConfig(api),
            client: client,
            cookie: false,
            store: s,
          );
      final a = repo(store), b = repo(_CredencialPrueba());
      expect(await a.listar(), isEmpty);
      expect(await b.listar(), isEmpty);
      await a.seguir('demo-seguimiento', AlcanceSeguimiento.documento);
      await a.seguir('demo-seguimiento', AlcanceSeguimiento.documento);
      await a.seguir('demo-seguimiento', AlcanceSeguimiento.convocatoria);
      expect(await a.listar(), hasLength(2));
      expect(await b.listar(), isEmpty);
      Future<void> publicar(int version) async {
        final response = await client.post(
          Uri.parse('$web/__test__/publicar'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode({'version': version}),
        );
        expect(response.statusCode, 200);
      }

      await publicar(2);
      await publicar(2);
      final p = await a.avisos(1);
      expect(p.total, 1);
      expect(p.pendientes, 1);
      expect(p.items.single.motivo, 'nueva_version');
      expect((await b.avisos(1)).total, 0);
      final leido = await a.leer(p.items.single.id);
      expect(leido.pendiente, false);
      expect((await a.leer(leido.id)).leidoEn, leido.leidoEn);
      final reabierto = repo(store);
      expect((await reabierto.avisos(1)).pendientes, 0);
      expect(await reabierto.listar(), hasLength(2));
      await a.dejarDeSeguir('demo-seguimiento', AlcanceSeguimiento.documento);
      await a.dejarDeSeguir(
        'demo-seguimiento',
        AlcanceSeguimiento.convocatoria,
      );
      await a.dejarDeSeguir(
        'demo-seguimiento',
        AlcanceSeguimiento.convocatoria,
      );
      await publicar(3);
      expect((await a.avisos(1)).total, 1);
      expect(await a.listar(), isEmpty);
    },
    skip: api.isEmpty || web.isEmpty,
  );
}

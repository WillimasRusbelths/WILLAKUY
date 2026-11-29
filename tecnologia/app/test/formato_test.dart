import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:willakuy_app/app.dart';
import 'package:willakuy_app/domain/consulta_repository.dart';
import 'package:willakuy_app/presentation/formato.dart';
import 'fixtures.dart';

void main() {
  test('fechaLegible muestra día, mes abreviado y año en español', () {
    expect(fechaLegible('2027-01-04'), '4 ene 2027');
    expect(fechaLegible('2030-02-01'), '1 feb 2030');
    expect(fechaLegible('2026-09-30'), '30 sept 2026');
    expect(fechaLegible('2026-12-31'), '31 dic 2026');
  });

  test('fechaLegible conserva valores que no son AAAA-MM-DD', () {
    for (final valor in ['', '2027-1-4', '2027-13-01', '04/01/2027']) {
      expect(fechaLegible(valor), valor);
    }
  });

  test('contar concuerda el número con el sustantivo', () {
    expect(contar(0, 'plaza', 'plazas'), '0 plazas');
    expect(contar(1, 'plaza', 'plazas'), '1 plaza');
    expect(contar(2, 'plaza', 'plazas'), '2 plazas');
  });

  testWidgets('Plazas muestra singular, estado y cierre legible', (t) async {
    await t.pumpWidget(WillakuyApp(repository: FakeRepository()));
    await t.pumpAndSettle();
    await t.tap(find.text('Plazas').first);
    await t.pumpAndSettle();
    expect(find.text('1 plaza encontrada'), findsOneWidget);
    expect(find.text('Vigente'), findsOneWidget);
    expect(find.text('Cierra el 1 feb 2030'), findsOneWidget);
    expect(find.byTooltip('Página anterior'), findsOneWidget);
  });

  testWidgets('la tarjeta completa abre el detalle de la plaza', (t) async {
    final repo = FakeRepository();
    await t.pumpWidget(WillakuyApp(repository: repo));
    await t.pumpAndSettle();
    await t.tap(find.text('Plazas').first);
    await t.pumpAndSettle();
    await t.ensureVisible(find.text('Docente de prueba'));
    await t.pumpAndSettle();
    await t.tap(find.text('Docente de prueba'));
    await t.pumpAndSettle();
    expect(repo.ids, ['demo-001']);
    expect(find.text('Código: DEMO-001'), findsOneWidget);
    expect(find.text('Cierre: 1 feb 2030'), findsOneWidget);
    expect(find.text('Abrir fuente'), findsOneWidget);
  });

  testWidgets('cada dato del detalle tiene su propia etiqueta accesible', (
    t,
  ) async {
    final semantica = t.ensureSemantics();
    await t.pumpWidget(WillakuyApp(repository: FakeRepository()));
    await t.pumpAndSettle();
    await t.tap(find.text('Plazas').first);
    await t.pumpAndSettle();
    await t.ensureVisible(find.text('Ver detalle'));
    await t.pumpAndSettle();
    await t.tap(find.text('Ver detalle'));
    await t.pumpAndSettle();
    for (final etiqueta in [
      'Código: DEMO-001',
      'UGEL: UGEL-DEMO-A',
      'Estado: VIGENTE',
      'Cierre: 1 feb 2030',
    ]) {
      expect(find.bySemanticsLabel(etiqueta), findsOneWidget);
    }
    semantica.dispose();
  });

  testWidgets('un estado no vigente se distingue sin depender del color', (
    t,
  ) async {
    final repo = FakeRepository()
      ..onPlazas = (ugel, pagina) async => PaginaPlazas(
        total: 2,
        pagina: pagina,
        tamano: 20,
        plazas: [pruebaPlaza, pruebaPlaza.copyWithEstado('CERRADA')],
      );
    await t.pumpWidget(WillakuyApp(repository: repo));
    await t.pumpAndSettle();
    await t.tap(find.text('Plazas').first);
    await t.pumpAndSettle();
    expect(find.text('2 plazas encontradas'), findsOneWidget);
    expect(find.text('Cerrada'), findsOneWidget);
    expect(find.byType(Card), findsNWidgets(2));
  });
}

extension on Plaza {
  Plaza copyWithEstado(String estado) => Plaza(
    id: '$id-$estado',
    codigo: codigo,
    institucion: institucion,
    ugel: ugel,
    cargo: cargo,
    fechaPublicacion: fechaPublicacion,
    fechaCierre: fechaCierre,
    estado: estado,
    fuente: fuente,
  );
}

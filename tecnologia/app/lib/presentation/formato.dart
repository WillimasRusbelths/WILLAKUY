// Formatos de presentación compartidos. No alteran los datos del contrato HTTP.

const _meses = [
  'ene',
  'feb',
  'mar',
  'abr',
  'may',
  'jun',
  'jul',
  'ago',
  'sept',
  'oct',
  'nov',
  'dic',
];

/// Convierte `AAAA-MM-DD` en una fecha legible en español, por ejemplo `4 ene 2027`.
/// Si el valor no tiene ese formato se muestra tal como llegó.
String fechaLegible(String iso) {
  final partes = RegExp(r'^(\d{4})-(\d{2})-(\d{2})$').firstMatch(iso);
  if (partes == null) return iso;
  final mes = int.parse(partes.group(2)!);
  final dia = int.parse(partes.group(3)!);
  if (mes < 1 || mes > 12 || dia < 1 || dia > 31) return iso;
  return '$dia ${_meses[mes - 1]} ${partes.group(1)}';
}

/// Concuerda el número con su sustantivo: `1 plaza encontrada`, `3 plazas encontradas`.
String contar(int total, String singular, String plural) =>
    '$total ${total == 1 ? singular : plural}';

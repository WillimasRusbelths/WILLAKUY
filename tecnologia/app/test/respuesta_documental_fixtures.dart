import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;

// Ejemplos sintéticos compartidos con J1, leídos exclusivamente en pruebas.
Map<String, dynamic> ejemploRespuesta(int status, String caso) {
  final contrato = jsonDecode(
    File(
      '../backend/tests/fixtures/respuesta-documental/contrato.openapi.json',
    ).readAsStringSync(),
  );
  return contrato['paths']['/api/v1/documentos/responder']['post']['responses']['$status']['content']['application/json']['examples'][caso]['value']
      as Map<String, dynamic>;
}

http.Response respuestaHttp(int status, Object body) => http.Response.bytes(
  utf8.encode(jsonEncode(body)),
  status,
  headers: {'content-type': 'application/json; charset=utf-8'},
);

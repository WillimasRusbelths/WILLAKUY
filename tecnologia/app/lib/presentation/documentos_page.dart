import 'package:flutter/material.dart';

import '../domain/consulta_repository.dart';
import '../domain/respuesta_documental.dart';
import 'widgets/async_result.dart';
import 'widgets/pasaje_documental.dart';
import 'widgets/respuesta_documental_view.dart';

class DocumentosPage extends StatefulWidget {
  const DocumentosPage({super.key, required this.repository});
  final ConsultaRepository repository;

  @override
  State<DocumentosPage> createState() => _DocumentosPageState();
}

enum _Operacion {
  buscar('Fragmentos', 'Buscar evidencia', Icons.search),
  responder('Respuesta con citas', 'Responder', Icons.question_answer_outlined);

  const _Operacion(this.modo, this.accion, this.icono);

  final String modo;
  final String accion;
  final IconData icono;

  String normalizar(String texto) =>
      this == responder ? normalizarConsultaRespuesta(texto) : texto.trim();
}

typedef _Consulta = ({String texto, _Operacion operacion});

class _DocumentosPageState extends State<DocumentosPage> {
  final _controller = TextEditingController();
  final _formKey = GlobalKey<FormState>();
  _Operacion _operacion = _Operacion.buscar;
  _Consulta? _ultimaConsulta;
  Future<List<Fragmento>>? _busqueda;
  Future<RespuestaDocumental>? _respuesta;
  bool _pendiente = false;
  int _solicitud = 0;

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  void _seleccionar(_Operacion? operacion) {
    if (!mounted || _pendiente || operacion == null) return;
    setState(() => _operacion = operacion);
  }

  void _enviarBorrador() {
    if (!mounted || _pendiente || !_formKey.currentState!.validate()) return;
    _enviar((
      texto: _operacion.normalizar(_controller.text),
      operacion: _operacion,
    ));
  }

  void _enviar(_Consulta consulta) {
    if (!mounted || _pendiente) return;
    FocusScope.of(context).unfocus();
    _controller.value = TextEditingValue(
      text: consulta.texto,
      selection: TextSelection.collapsed(offset: consulta.texto.length),
    );
    final solicitud = ++_solicitud;
    setState(() {
      _pendiente = true;
      _ultimaConsulta = consulta;
      _operacion = consulta.operacion;
      _busqueda = null;
      _respuesta = null;
      switch (consulta.operacion) {
        case _Operacion.buscar:
          _busqueda = _observar(
            solicitud,
            () => widget.repository.buscar(consulta.texto),
          );
        case _Operacion.responder:
          _respuesta = _observar(
            solicitud,
            () => widget.repository.responder(consulta.texto),
          );
      }
    });
  }

  Future<T> _observar<T>(int solicitud, Future<T> Function() ejecutar) =>
      watchResult(
        Future<T>.sync(ejecutar).whenComplete(() {
          if (mounted && solicitud == _solicitud) {
            setState(() => _pendiente = false);
          }
        }),
      );

  String? _validar(String? value) {
    final texto = _operacion.normalizar(value ?? '');
    if (texto.isEmpty) return 'Escribe una consulta.';
    if (texto.runes.length > 500) {
      return 'Escribe una consulta de 1 a 500 caracteres.';
    }
    return null;
  }

  @override
  Widget build(BuildContext context) => ListView(
    padding: const EdgeInsets.all(24),
    children: [
      Text(
        'Consulta los documentos',
        style: Theme.of(context).textTheme.headlineSmall,
      ),
      const SizedBox(height: 8),
      const Text('Busca fragmentos o pide una respuesta con citas.'),
      const SizedBox(height: 24),
      Form(
        key: _formKey,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            TextFormField(
              controller: _controller,
              enabled: !_pendiente,
              maxLength: _operacion == _Operacion.buscar ? 500 : null,
              textInputAction: TextInputAction.search,
              decoration: const InputDecoration(
                labelText: 'Consulta documental',
                hintText: '¿Qué requisitos se indican para postular?',
                border: OutlineInputBorder(),
              ),
              validator: _validar,
              onFieldSubmitted: (_) => _enviarBorrador(),
            ),
            const SizedBox(height: 8),
            Wrap(
              alignment: WrapAlignment.end,
              crossAxisAlignment: WrapCrossAlignment.center,
              spacing: 12,
              runSpacing: 8,
              children: [
                Semantics(
                  label: 'Modo de consulta documental',
                  child: DropdownButton<_Operacion>(
                    value: _operacion,
                    onChanged: _pendiente ? null : _seleccionar,
                    items: [
                      for (final operacion in _Operacion.values)
                        DropdownMenuItem(
                          value: operacion,
                          child: Text(operacion.modo),
                        ),
                    ],
                  ),
                ),
                FilledButton.icon(
                  onPressed: _pendiente ? null : _enviarBorrador,
                  icon: Icon(_operacion.icono),
                  label: Text(_operacion.accion),
                ),
              ],
            ),
          ],
        ),
      ),
      const SizedBox(height: 24),
      if (_ultimaConsulta case final consulta?)
        ..._resultados(context, consulta)
      else
        const EmptyResult(
          message: 'Escribe tu consulta para buscar evidencia documental.',
        ),
    ],
  );

  List<Widget> _resultados(BuildContext context, _Consulta consulta) {
    final solicitud = _solicitud;
    void reintentar() {
      if (solicitud == _solicitud) _enviar(consulta);
    }

    return [
      Text(
        consulta.operacion == _Operacion.buscar
            ? 'Resultados para: ${consulta.texto}'
            : 'Respuesta para: ${consulta.texto}',
        style: Theme.of(context).textTheme.titleSmall,
      ),
      const SizedBox(height: 12),
      if (_busqueda case final busqueda?)
        AsyncResult<List<Fragmento>>(
          key: ValueKey(solicitud),
          future: busqueda,
          onRetry: reintentar,
          builder: _fragmentos,
        ),
      if (_respuesta case final respuesta?)
        AsyncResult<RespuestaDocumental>(
          key: ValueKey(solicitud),
          future: respuesta,
          onRetry: reintentar,
          errorDetails: (error) =>
              error is RespuestaFailure && error.fuentes.isNotEmpty
              ? EvidenciaDisponible(fuentes: error.fuentes.values)
              : null,
          builder: (datos) => RespuestaDocumentalView(respuesta: datos),
        ),
    ];
  }

  Widget _fragmentos(List<Fragmento> resultados) {
    if (resultados.isEmpty) {
      return const EmptyResult(
        message: 'No hay evidencia disponible para esta consulta.',
      );
    }
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const Text(
          'Fragmentos recuperados. Consulta las fuentes para comprobar su contexto.',
        ),
        const SizedBox(height: 12),
        for (final fragmento in resultados)
          Card(
            margin: const EdgeInsets.only(bottom: 16),
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: PasajeDocumental(
                titulo: fragmento.titulo,
                pagina: fragmento.pagina,
                texto: fragmento.texto,
                fuente: fragmento.fuente,
                identidad: (
                  id: fragmento.documentoId,
                  version: fragmento.version,
                ),
              ),
            ),
          ),
      ],
    );
  }
}

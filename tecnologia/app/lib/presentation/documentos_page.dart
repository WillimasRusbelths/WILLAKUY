import 'package:flutter/material.dart';

import '../domain/consulta_repository.dart';
import '../domain/respuesta_documental.dart';
import 'widgets/async_result.dart';
import 'widgets/home_intro.dart';
import 'theme.dart';
import 'widgets/pasaje_documental.dart';
import 'widgets/respuesta_documental_view.dart';

class DocumentosPage extends StatefulWidget {
  const DocumentosPage({
    super.key,
    required this.repository,
    this.usarPortada = false,
    this.respuestaInicial = false,
    this.onPlazas,
  });
  final bool usarPortada;
  final bool respuestaInicial;
  final VoidCallback? onPlazas;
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
  void initState() {
    super.initState();
    if (widget.respuestaInicial) _operacion = _Operacion.responder;
  }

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
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, size) {
      final compact = size.maxWidth < 700;
      final portada = widget.usarPortada && _ultimaConsulta == null;
      return ListView(
        primary: false,
        padding: EdgeInsets.symmetric(
          horizontal: compact ? 20 : 40,
          vertical: compact ? 28 : 44,
        ),
        children: [
          Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 1120),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  if (portada) ...[
                    HomeIntro(composer: _formulario()),
                    HomeGuide(onPlazas: widget.onPlazas),
                  ] else ...[
                    Text(
                      'Consulta los documentos',
                      style: Theme.of(context).textTheme.headlineSmall
                          ?.copyWith(
                            fontWeight: FontWeight.w700,
                            color: WillakuyColors.navy,
                          ),
                    ),
                    const SizedBox(height: 8),
                    const Text(
                      'Busca fragmentos o pide una respuesta con citas.',
                    ),
                    const SizedBox(height: 24),
                    _formulario(),
                    const SizedBox(height: 24),
                    if (_ultimaConsulta case final consulta?)
                      ..._resultados(context, consulta)
                    else
                      const EmptyResult(
                        message:
                            'Escribe tu consulta para buscar evidencia documental.',
                      ),
                  ],
                ],
              ),
            ),
          ),
        ],
      );
    },
  );

  Widget _formulario() => Form(
    key: _formKey,
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        TextFormField(
          controller: _controller,
          enabled: !_pendiente,
          maxLength: _operacion == _Operacion.buscar ? 500 : null,
          textInputAction: TextInputAction.search,
          decoration: InputDecoration(
            labelText: 'Consulta documental',
            hintText: '¿Qué necesitas saber?',
            border: OutlineInputBorder(borderRadius: BorderRadius.circular(28)),
            enabledBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(28),
              borderSide: const BorderSide(color: WillakuyColors.steel),
            ),
            focusedBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(28),
              borderSide: const BorderSide(
                color: WillakuyColors.steel,
                width: 2,
              ),
            ),
            suffixIcon: Padding(
              padding: const EdgeInsets.all(6),
              child: IconButton.filled(
                style: IconButton.styleFrom(
                  backgroundColor: WillakuyColors.navy,
                  foregroundColor: Colors.white,
                ),
                tooltip: _operacion.accion,
                onPressed: _pendiente ? null : _enviarBorrador,
                icon: const Icon(Icons.arrow_forward),
              ),
            ),
          ),
          validator: _validar,
          onFieldSubmitted: (_) => _enviarBorrador(),
        ),
        const SizedBox(height: 10),
        Wrap(
          alignment: WrapAlignment.spaceBetween,
          crossAxisAlignment: WrapCrossAlignment.center,
          spacing: 12,
          runSpacing: 8,
          children: [
            Semantics(
              label: 'Modo de consulta documental',
              child: SizedBox(
                width: 240,
                child: DropdownButton<_Operacion>(
                  isExpanded: true,
                  itemHeight: null,
                  underline: const SizedBox.shrink(),
                  borderRadius: BorderRadius.circular(12),
                  selectedItemBuilder: (context) => [
                    for (final operacion in _Operacion.values)
                      Align(
                        alignment: Alignment.centerLeft,
                        child: Text(
                          operacion.modo,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(
                            fontSize: 14,
                            color: WillakuyColors.muted,
                          ),
                        ),
                      ),
                  ],
                  value: _operacion,
                  onChanged: _pendiente ? null : _seleccionar,
                  items: [
                    for (final operacion in _Operacion.values)
                      DropdownMenuItem(
                        value: operacion,
                        child: Text(
                          operacion.modo,
                          style: const TextStyle(fontSize: 14),
                        ),
                      ),
                  ],
                ),
              ),
            ),
            FilledButton.icon(
              onPressed: _pendiente ? null : _enviarBorrador,
              icon: Icon(_operacion.icono, size: 18),
              label: Text(_operacion.accion),
            ),
          ],
        ),
        if (widget.usarPortada && _ultimaConsulta == null) ...[
          const SizedBox(height: 18),
          const Text(
            'Ejemplos de consulta',
            style: TextStyle(color: WillakuyColors.muted, fontSize: 12),
          ),
          const SizedBox(height: 8),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              for (final ejemplo in const {
                'Requisitos': '¿Qué requisitos se indican para postular?',
                'Cronogramas': '¿Qué fechas indica el cronograma?',
                'Resoluciones': '¿Qué establece la resolución?',
              }.entries)
                ActionChip(
                  avatar: const Icon(Icons.search, size: 16),
                  label: Text(ejemplo.key),
                  onPressed: _pendiente
                      ? null
                      : () {
                          _controller.value = TextEditingValue(
                            text: ejemplo.value,
                            selection: TextSelection.collapsed(
                              offset: ejemplo.value.length,
                            ),
                          );
                        },
                ),
            ],
          ),
        ],
      ],
    ),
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
              ? EvidenciaDisponible(
                  fuentes: error.fuentes.values,
                  mostrarPasajes: widget.usarPortada,
                )
              : null,
          builder: (datos) => RespuestaDocumentalView(
            respuesta: datos,
            mostrarFuentes: widget.usarPortada,
          ),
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

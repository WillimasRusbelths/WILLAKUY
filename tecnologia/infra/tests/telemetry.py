"""Instrumentación de aceptación: ejecuta el motor real y cuenta sus cargas por PID."""

import asyncio
import json
import os
import time
from pathlib import Path
from threading import RLock


def install(directory):
    from willakuy_backend import rag
    from willakuy_rag.embeddings import E5Encoder

    output = Path(directory)
    output.mkdir(parents=True, exist_ok=True)
    path = output / f"proceso-{os.getpid()}.json"
    lock = RLock()
    state = {"pid": os.getpid(), "estado": "iniciando", "cargas_e5": 0, "busquedas": 0}

    def save(**values):
        with lock:
            state.update(values)
            temporary = path.with_suffix(".tmp")
            temporary.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
            temporary.replace(path)

    build = E5Encoder._build

    def counted_build(encoder):
        model = build(encoder)
        with lock:
            save(cargas_e5=state["cargas_e5"] + 1)
        return model

    E5Encoder._build = counted_build
    load = rag.cargar_proveedor

    def measured_load(factory):
        started = time.monotonic()
        save(estado="preparando")
        try:
            provider = load(factory)
        except Exception:
            save(
                estado="fallido",
                tiempo_preparacion_ms=round((time.monotonic() - started) * 1000, 2),
            )
            raise
        retriever = provider.retriever
        prepare, search = retriever.preparar, retriever.buscar

        async def measured_prepare():
            try:
                await prepare()
            except Exception:
                save(estado="fallido")
                raise
            else:
                save(estado="listo")
            finally:
                save(tiempo_preparacion_ms=round((time.monotonic() - started) * 1000, 2))

        async def measured_search(query, limite=5):
            with lock:
                number = state["busquedas"] + 1
                save(busquedas=number)
            # La pausa solo se activa para observar los controles durante doble envío.
            # Primera búsqueda y búsquedas de recuperación no tienen esta pausa.
            delay = 0.75 if (output / "demorar-busqueda").exists() else 0
            if delay:
                await asyncio.sleep(delay)
            start = time.monotonic()
            try:
                return await search(query, limite=limite)
            finally:
                values = {
                    "latencia_ultima_busqueda_ms": round((time.monotonic() - start) * 1000, 2)
                }
                if number == 1:
                    values["latencia_primera_busqueda_ms"] = values["latencia_ultima_busqueda_ms"]
                save(**values)

        retriever.preparar = measured_prepare
        retriever.buscar = measured_search
        save(modelo=retriever.encoder.metadata, firma_modelo=retriever.encoder.signature)
        return provider

    rag.cargar_proveedor = measured_load
    save()

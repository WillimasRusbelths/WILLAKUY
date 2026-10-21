"""Dobles exclusivos de prueba: jamás son un motor RAG ni usan embeddings."""

from .core import cargar_datos


class Doble:
    evaluation_kind = "doble"

    def __init__(self, escenario="referencia"):
        self.suite, self.doc = cargar_datos()
        self.escenario = escenario
        self.casos = {c["consulta"]: c for c in self.suite["casos"]}

    async def buscar(self, consulta: str, limite: int = 5) -> list[dict]:
        if not isinstance(consulta, str) or not consulta.strip() or len(consulta) > 500:
            raise ValueError("Consulta inválida")
        if type(limite) is not int or not 1 <= limite <= 5:
            raise ValueError("Límite inválido")
        if self.escenario == "vacio":
            return []
        caso = self.casos[consulta]
        # Respuesta deliberadamente oracular: prueba el evaluador, no recuperación.
        pagina = (caso["paginas_esperadas"] or [1])[0]
        if self.escenario == "fallos":
            pagina = 2 if pagina == 1 else 1
        texto = next(p["texto"] for p in self.doc["paginas"] if p["pagina"] == pagina)
        resultado = {k: self.doc[k] for k in ("documento_id", "titulo", "version", "fuente_url")}
        resultado.update(pagina=pagina, texto=texto, puntuacion=0.8)
        if self.escenario == "fallos":
            if caso["id"] == "RAG-001":
                resultado["version"] = "0" * 64
            elif caso["id"] == "RAG-002":
                resultado["pagina"] = 99
            elif caso["id"] == "RAG-003":
                resultado["fuente_url"] = "https://example.org/otra-version.pdf"
            elif caso["id"] == "RAG-004":
                del resultado["titulo"]
        return [resultado][:limite]


def referencia():
    return Doble()


def vacio():
    return Doble("vacio")


def fallos():
    return Doble("fallos")

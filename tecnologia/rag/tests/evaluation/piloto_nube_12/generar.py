"""Generación offline de fixtures; requiere reportlab y PyMuPDF, solo para autoría."""

import hashlib
import io
import json
from pathlib import Path

import fitz
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[5]
FIXTURES = ROOT / "tecnologia/rag/tests/fixtures/piloto-nube-12"
SOURCE_BASE = "https://github.com/WillimasRusbelths/WILLAKUY/blob/"
BRANCH = "codex/elio-1-2-escaneos-20261126"


def generar():
    referencia = json.loads((FIXTURES / "referencia.json").read_text())
    inventario = {"schema_version": 1, "sintetico": True, "documentos": []}
    for doc in referencia["documentos"]:
        original = io.BytesIO()
        c = canvas.Canvas(original, pagesize=(595, 842), invariant=1)
        for page in doc["paginas"]:
            c.setFont("Helvetica-Bold", 13)
            c.drawString(38, 800, "WILLAKUY / LABORATORIO DE EVALUACIÓN")
            c.setFont("Helvetica-Bold", 10)
            c.drawString(38, 772, "DOCUMENTO SINTÉTICO - SIN VALIDEZ OFICIAL")
            c.setFont("Helvetica-Bold", 15)
            c.drawString(38, 728, doc["titulo"])
            c.setFont("Helvetica", 10)
            for i, line in enumerate(page["lineas"]):
                c.drawString(38, 682 - i * 31, line)
            if "tabla" in page:
                y = 540
                widths = [97, 150, 100, 138, 34]
                for row in [page["tabla"]["columnas"], *page["tabla"]["filas"]]:
                    x = 38
                    for text, width in zip(row, widths, strict=True):
                        c.rect(x, y - 45, width, 45)
                        c.setFont("Helvetica", 8)
                        # La especialidad larga se divide en dos líneas.
                        if len(text) > 23:
                            cut = text.rfind(" ", 0, 23)
                            c.drawString(x + 4, y - 17, text[:cut])
                            c.drawString(x + 4, y - 30, text[cut + 1 :])
                        else:
                            c.drawString(x + 4, y - 22, text)
                        x += width
                    y -= 45
            if doc["tipo"] == "resolucion":
                c.saveState()
                c.translate(420, 270)
                c.rotate(-13)
                c.setStrokeColorRGB(0.3, 0.3, 0.3)
                c.circle(0, 0, 64)
                c.circle(0, 0, 58)
                c.setFont("Helvetica-Bold", 12)
                c.drawCentredString(0, 16, "SELLO DE PRUEBA")
                c.setFont("Helvetica", 10)
                c.drawCentredString(0, -3, "SIN VALIDEZ")
                c.drawCentredString(0, -19, "DEMO / 2027")
                c.restoreState()
                c.line(50, 250, 230, 250)
                c.drawString(50, 234, "Firma simulada - no identifica a una persona")
            c.setFont("Helvetica", 9)
            c.drawString(38, 60, "Material ficticio para pruebas de OCR. Sin datos personales.")
            c.drawRightString(557, 40, f"Página {page['pagina']} de {len(doc['paginas'])}")
            c.showPage()
        c.save()
        scanned = io.BytesIO()
        output = canvas.Canvas(scanned, pagesize=(595, 842), invariant=1)
        with fitz.open(stream=original.getvalue(), filetype="pdf") as pdf:
            for page in pdf:
                pix = page.get_pixmap(dpi=180, colorspace=fitz.csGRAY, alpha=False)
                output.drawImage(ImageReader(io.BytesIO(pix.tobytes("png"))), 0, 0, 595, 842)
                output.showPage()
        output.save()
        body = scanned.getvalue()
        (FIXTURES / doc["archivo"]).write_bytes(body)
        inventario["documentos"].append(
            {
                "documento_id": doc["id"],
                "archivo": doc["archivo"],
                "titulo": doc["titulo"],
                "tipo": doc["tipo"],
                "paginas": len(doc["paginas"]),
                "sha256": hashlib.sha256(body).hexdigest(),
                "fuente_url": SOURCE_BASE + BRANCH + "/tecnologia/rag/tests/fixtures/"
                "piloto-nube-12/" + doc["archivo"],
                "referencia_local": doc["archivo"],
                "origen": doc["origen"],
                "uso_permitido": doc["uso_permitido"],
                "convocatoria_id": referencia["convocatoria_id"],
                "corrige_documento_id": "pn12-cronograma" if doc["tipo"] == "fe_erratas" else None,
            }
        )
    (FIXTURES / "inventario.json").write_text(
        json.dumps(inventario, ensure_ascii=False, indent=2) + "\n"
    )


if __name__ == "__main__":
    generar()

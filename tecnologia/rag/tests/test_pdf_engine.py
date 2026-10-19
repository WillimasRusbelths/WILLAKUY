import asyncio
import hashlib
import json
from dataclasses import replace

import pytest
from pypdf import PdfWriter
from willakuy_rag.chunking import split_pages
from willakuy_rag.cli import main
from willakuy_rag.config import Settings
from willakuy_rag.ingestion import Page, extract_pdf
from willakuy_rag.retrieval import Retriever, crear_retriever
from willakuy_rag.utils import PdfIngestionError, RagUnavailableError

from .conftest import FIXTURES, TestOnlyEncoder, WordTokenizer


def test_pdf_preserves_physical_pages_text_and_sha(pdf_path, pdf_metadata):
    document = extract_pdf(pdf_path, **pdf_metadata)
    expected = json.loads((FIXTURES / "api.json").read_text())["documento"]
    assert (
        document.version == expected["version"] == hashlib.sha256(pdf_path.read_bytes()).hexdigest()
    )
    assert [p.number for p in document.pages] == [1, 2, 3]
    assert [p.text.strip() for p in document.pages] == [p["texto"] for p in expected["paginas"]]


@pytest.mark.parametrize("kind", ["invalid", "blank", "encrypted", "missing"])
def test_reject_pdf_without_usable_text(tmp_path, pdf_metadata, kind):
    path = tmp_path / "input.pdf"
    if kind == "invalid":
        path.write_text("esto no es un PDF")
    elif kind in {"blank", "encrypted"}:
        writer = PdfWriter()
        writer.add_blank_page(width=100, height=100)
        if kind == "encrypted":
            writer.encrypt("clave_sintetica")
        writer.write(path)
    with pytest.raises(PdfIngestionError):
        extract_pdf(path, **pdf_metadata)


@pytest.mark.parametrize(
    "url",
    [
        "",
        "javascript:alert(1)",
        "https://:clave@example.org/a",
        "https://usuario:clave@example.org/a",
        "file:///tmp/doc.pdf",
    ],
)
def test_reject_source_without_safe_http_provenance(pdf_path, pdf_metadata, url):
    with pytest.raises(PdfIngestionError):
        extract_pdf(pdf_path, **{**pdf_metadata, "source_url": url})


def test_chunks_overlap_and_never_cross_pages(pdf_path, pdf_metadata):
    original = extract_pdf(pdf_path, **pdf_metadata)
    text = " ".join(f"palabra{i}" for i in range(40))
    document = replace(original, pages=(Page(1, text), Page(2, ""), Page(3, "Texto final.")))
    chunks = split_pages(document, WordTokenizer(), tokens=16, overlap=4)
    assert [c.page for c in chunks] == [1, 1, 1, 3]
    assert [c.ordinal for c in chunks] == [0, 1, 2, 3]
    assert chunks[0].text.split()[-4:] == chunks[1].text.split()[:4]
    assert chunks[1].text.split()[-4:] == chunks[2].text.split()[:4]
    assert all(c.text in document.pages[c.page - 1].text for c in chunks)
    assert chunks[-1].text == "Texto final."


def test_cli_extract_does_not_need_model_or_database(pdf_path, pdf_metadata, capsys, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("RAG_MODEL_MANIFEST", raising=False)
    code = main(
        [
            "extraer",
            str(pdf_path),
            "--documento-id",
            pdf_metadata["document_id"],
            "--titulo",
            pdf_metadata["title"],
            "--fuente-url",
            pdf_metadata["source_url"],
        ]
    )
    result = json.loads(capsys.readouterr().out)
    assert code == 0 and len(result["pages"]) == 3
    assert "formulario DEMO-A" in result["pages"][1]["text"]


def test_cli_failure_does_not_disclose_secret(monkeypatch, capsys):
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:secreto_sintetico@localhost/demo")
    monkeypatch.setenv("RAG_MODEL_MANIFEST", "/modelo-inexistente.json")
    assert main(["buscar", "consulta"]) == 3
    output = capsys.readouterr().out
    assert "SERVICIO_NO_DISPONIBLE" in output and "secreto_sintetico" not in output


@pytest.mark.parametrize(
    "consulta,limite",
    [("", 5), (" ", 5), ("x" * 501, 5), (None, 5), ("hola", 0), ("hola", 6), ("hola", True)],
)
def test_validate_contract_before_io(tmp_path, consulta, limite):
    provider = Retriever(
        Settings("postgresql://localhost/no_connection", tmp_path), encoder=TestOnlyEncoder()
    )
    with pytest.raises(ValueError):
        asyncio.run(provider.buscar(consulta, limite))


def test_config_normalizes_sqlalchemy_url_and_hides_credentials(tmp_path):
    settings = Settings("postgresql+psycopg://user:secreto@localhost/test", tmp_path)
    assert settings.database_url.startswith("postgresql://")
    assert "secreto" not in repr(settings)


def test_factory_reports_missing_configuration(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(RagUnavailableError):
        crear_retriever()

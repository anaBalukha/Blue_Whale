"""Regression coverage for the retrospective Lab 4 corpus."""

from pathlib import Path

import pytest

from src import index as index_module
from src import retrieve, offline
from src.chunk import load_corpus
from src.source_security import suspicious_source


ROOT = Path(__file__).resolve().parents[1] / "data" / "corpus"

CASES = [
    (
        "What is the maximum image size before preprocessing?",
        "reference/multimodal-input",
    ),
    (
        "How does the confidence routing policy handle unrelated documents?",
        "reference/confidence-routing",
    ),
    (
        "What is the document chunk target in characters?",
        "reference/document-chunking",
    ),
    (
        "Do shared tool schemas reject Unicode line separators?",
        "reference/tool-validation",
    ),
    (
        "What SSE events does the streaming interface emit?",
        "reference/streaming-events",
    ),
    (
        "What is the retention period for operational logs?",
        "reference/operational-retention",
    ),
    (
        "Does citation validation establish semantic entailment?",
        "reference/citation-validation",
    ),
]


def local_embed(texts):
    return offline.embed(
        texts,
        log=lambda *args, **kwargs: None,
    )


@pytest.fixture
def corpus_index(monkeypatch):
    monkeypatch.setattr(index_module, "embed", local_embed)
    monkeypatch.setattr(retrieve, "embed", local_embed)
    monkeypatch.setattr(
        index_module,
        "embed_model_name",
        lambda: offline.MODEL,
    )

    return index_module.build(load_corpus(ROOT))


def test_corpus_contains_required_documents(corpus_index):
    documents = {chunk.doc_id for chunk in corpus_index.chunks}

    assert len(documents) >= 10

    for _, expected in CASES:
        assert expected in documents


def test_reference_sources_are_screened():
    for path in (ROOT / "reference").glob("*.md"):
        text = path.read_text(encoding="utf-8")
        assert "Source: docs/" in text
        assert not suspicious_source(text), path.name


@pytest.mark.parametrize("question,expected", CASES)
def test_reference_document_retrieved(
    corpus_index,
    question,
    expected,
):
    hits = retrieve.hybrid(corpus_index, question, k=5)

    assert expected in {
        hit.chunk.doc_id for hit in hits
    }

import os

import pytest

from src.multimodal import (
    DecisionExtraction,
    ExtractionUnavailable,
    extract_decisions,
    preprocess_image,
)

# Updated for issue #105. The old tests asserted the defects being fixed:
# preprocess_image wrote a "_processed" file next to the input, and offline
# extraction returned the same invented "Blue Whale" result for any image.


def test_preprocess_image():
    img_path = "tests/images/clean.jpg"
    assert os.path.exists(img_path)
    before = sorted(os.listdir("tests/images"))
    processed = preprocess_image(img_path, max_size=500)
    assert processed.mime == "image/jpeg"
    assert max(processed.width, processed.height) == 500
    assert sorted(os.listdir("tests/images")) == before


def test_extract_decisions_offline_does_not_invent_a_result():
    with pytest.raises(ExtractionUnavailable):
        extract_decisions("tests/images/clean.jpg")


def test_extract_decisions_injected_mock():
    """Hand-written simulation of what clean.jpg shows; not a real extraction."""
    simulated = {
        "document_type": "decision_sheet",
        "project": {"value": "Blue Whale", "evidence": "Project: Blue Whale", "confidence": 0.9},
        "database": {"value": "PostgreSQL", "evidence": "Database: PostgreSQL", "confidence": 0.85},
        "framework": {"value": "FastAPI", "evidence": "Framework: FastAPI", "confidence": 0.88},
    }
    res = extract_decisions("tests/images/clean.jpg", llm_complete_func=lambda _img: simulated)
    assert isinstance(res, DecisionExtraction)
    assert res.project.value == "Blue Whale"
    assert res.database.confidence >= 0.6

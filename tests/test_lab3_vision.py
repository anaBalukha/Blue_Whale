"""Lab 3 vision regressions (issue #105). Offline only: no model or network call.

Every extraction here is hand-written or produced by a mocked transport.
Nothing in this file is evidence of real image-extraction quality.
"""

import hashlib
import json
from io import BytesIO
from types import SimpleNamespace

import pytest
from PIL import Image
from pydantic import ValidationError

import src.confidence as conf
import src.llm as llm
import src.multimodal as mm

FIELDS = ("project", "database", "framework")


def field(value, evidence, confidence=0.9):
    return {"value": value, "evidence": evidence, "confidence": confidence}


def clean(**overrides):
    data = {
        "document_type": "decision_sheet",
        "project": field("Blue Whale", "Project: Blue Whale"),
        "database": field("PostgreSQL", "Database: PostgreSQL"),
        "framework": field("FastAPI", "Framework: FastAPI"),
    }
    data.update(overrides)
    return data


# ---------------------------------------------------------------- routing ---

def test_clean_extraction_is_accepted_without_flags():
    res = conf.decide(clean())
    assert res["route"] == "accepted"
    assert res["flags"] == {}
    assert res["fields"]["database"]["value"] == "PostgreSQL"


def test_confidence_exactly_at_threshold_is_accepted():
    res = conf.decide(clean(database=field("PostgreSQL", "Database: PostgreSQL", 0.6)))
    assert res["route"] == "accepted"


def test_confidence_just_below_threshold_needs_confirmation():
    res = conf.decide(clean(database=field("PostgreSQL", "Database: PostgreSQL", 0.5999)))
    assert res["route"] == "confirm"
    assert res["flags"] == {"database": ["low_confidence"]}
    # Soft fields stay prefilled as a draft for the user to confirm.
    assert res["fields"]["database"]["value"] == "PostgreSQL"
    assert any("PostgreSQL" in r for r in res["reasons"])


@pytest.mark.parametrize("value", [None, "", "   "])
def test_missing_value_with_high_confidence_is_never_accepted(value):
    res = conf.decide(clean(database=field(value, "Database: PostgreSQL", 0.99)))
    assert res["route"] == "review"
    assert "missing" in res["flags"]["database"]
    assert res["fields"]["database"]["value"] is None


@pytest.mark.parametrize("evidence", [None, "", "  \t "])
def test_missing_evidence_is_a_hard_failure_with_blank_field(evidence):
    res = conf.decide(clean(project=field("Blue Whale", evidence, 0.95)))
    assert res["route"] == "review"
    assert "no_evidence" in res["flags"]["project"]
    assert res["fields"]["project"]["value"] is None


def test_value_contradicting_its_evidence_is_not_accepted():
    res = conf.decide(clean(database=field("MongoDB", "Database: PostgreSQL", 0.95)))
    assert res["route"] == "review"
    assert "evidence_mismatch" in res["flags"]["database"]
    assert res["fields"]["database"]["value"] is None


def test_degraded_text_with_corrected_value_is_not_accepted():
    # Mirrors the historical synthetic degraded fixture ("Database: P0stgreSQl").
    res = conf.decide(clean(database=field("PostgreSQL", "Database: P0stgreSQl", 0.95)))
    assert res["route"] == "review"
    assert res["flags"] == {"database": ["evidence_mismatch"]}


def test_consistency_check_ignores_case_and_surrounding_whitespace():
    res = conf.decide(clean(database=field("  postgresql ", "Database: PostgreSQL", 0.9)))
    assert res["route"] == "accepted"


def test_alternatives_in_evidence_need_confirmation():
    # Mirrors tests/images/ambiguous.jpg ("Database: MongoDB or PostgreSQL").
    res = conf.decide(clean(database=field("PostgreSQL", "Database: MongoDB or PostgreSQL", 0.9)))
    assert res["route"] == "confirm"
    assert res["flags"] == {"database": ["ambiguous"]}


def test_hard_flag_wins_over_soft_flag_and_keeps_valid_fields():
    res = conf.decide(clean(
        project=field("Blue Whale", "Project: Blue Whale", 0.3),
        database=field(None, None, 0.0),
    ))
    assert res["route"] == "review"
    assert res["fields"]["database"]["value"] is None
    assert res["fields"]["framework"]["value"] == "FastAPI"


@pytest.mark.parametrize("doc_type", ["unrelated", "unreadable"])
def test_not_applicable_documents_are_rejected(doc_type):
    res = conf.decide({
        "document_type": doc_type,
        "project": field(None, None, 0.0),
        "database": field(None, None, 0.0),
        "framework": field(None, None, 0.0),
    })
    assert res["route"] == "rejected"
    assert res["fields"] == {}


@pytest.mark.parametrize("bad", [
    {"document_type": "invoice"},
    {"database": field("PostgreSQL", "Database: PostgreSQL", -0.1)},
    {"database": field("PostgreSQL", "Database: PostgreSQL", 1.5)},
    {"database": field("PostgreSQL", "Database: PostgreSQL", float("nan"))},
    {"database": field("PostgreSQL", "Database: PostgreSQL", float("inf"))},
    {"database": {"value": "PostgreSQL", "evidence": "Database: PostgreSQL",
                  "confidence": 0.9, "approved": True}},
    {"framework": "FastAPI"},
])
def test_invalid_extraction_schema_routes_to_review_with_blank_fields(bad):
    res = conf.decide(clean(**bad))
    assert res["route"] == "review"
    assert all(res["fields"][f]["value"] is None for f in FIELDS)
    assert res["reasons"]


def test_missing_required_field_is_invalid():
    data = clean()
    del data["framework"]
    assert conf.decide(data)["route"] == "review"


@pytest.mark.parametrize("value", [-0.1, 1.0000001, float("nan"), float("inf"), float("-inf")])
def test_schema_refuses_non_finite_or_out_of_range_confidence(value):
    with pytest.raises(ValidationError):
        mm.ExtractedField(value="x", evidence="x", confidence=value)


@pytest.mark.parametrize("value", [0.0, 1.0])
def test_schema_accepts_confidence_bounds(value):
    assert mm.ExtractedField(value="x", evidence="x", confidence=value).confidence == value


def test_decide_accepts_a_validated_model():
    model = mm.DecisionExtraction.model_validate(clean())
    assert conf.decide(model)["route"] == "accepted"


# ---------------------------------------------------------- preprocessing ---

def _save(path, size=(800, 600), fmt="PNG", mode="RGB"):
    Image.new(mode, size, "white").save(path, format=fmt)
    return path


def _digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _decoded(prepared):
    img = Image.open(BytesIO(prepared.data))
    return img.format, img.size


def test_large_png_is_downscaled_in_memory_as_jpeg(tmp_path):
    folder = tmp_path / "my.project.v1"
    folder.mkdir()
    src = _save(folder / "photo.v2.png", size=(3000, 1500))
    before = _digest(src)

    prepared = mm.preprocess_image(str(src))

    assert prepared.mime == "image/jpeg"
    assert prepared.data[:3] == b"\xff\xd8\xff"
    assert _decoded(prepared) == ("JPEG", (1024, 512))
    assert _digest(src) == before
    assert sorted(p.name for p in folder.iterdir()) == ["photo.v2.png"]


def test_small_jpeg_keeps_its_size(tmp_path):
    src = _save(tmp_path / "small.jpg", size=(800, 600), fmt="JPEG")
    assert _decoded(mm.preprocess_image(str(src))) == ("JPEG", (800, 600))


def test_tall_image_keeps_aspect_ratio(tmp_path):
    src = _save(tmp_path / "tall.png", size=(600, 2400))
    assert _decoded(mm.preprocess_image(str(src)))[1] == (256, 1024)


def test_png_bytes_with_jpg_name_are_sent_as_real_jpeg(tmp_path):
    src = _save(tmp_path / "mislabelled.jpg", fmt="PNG", mode="RGBA")
    prepared = mm.preprocess_image(str(src))
    assert prepared.source_format == "PNG"
    assert _decoded(prepared)[0] == "JPEG"


def test_repeated_calls_leave_no_files_behind(tmp_path):
    src = _save(tmp_path / "clean.png")
    first = mm.preprocess_image(str(src))
    second = mm.preprocess_image(str(src))
    assert first.data == second.data
    assert [p.name for p in tmp_path.iterdir()] == ["clean.png"]


def test_corrupt_image_fails_clearly_and_leaves_nothing(tmp_path):
    src = tmp_path / "broken.png"
    src.write_bytes(b"\x89PNG\r\n\x1a\n" + b"not really a png")
    with pytest.raises(mm.ImageInputError):
        mm.preprocess_image(str(src))
    assert [p.name for p in tmp_path.iterdir()] == ["broken.png"]


def test_file_at_or_over_two_megabytes_is_refused(tmp_path):
    src = tmp_path / "huge.jpg"
    src.write_bytes(b"\xff\xd8\xff" + b"\0" * (2 * 1024 * 1024))
    with pytest.raises(mm.ImageInputError, match="2 MB"):
        mm.preprocess_image(str(src))


def test_unsupported_format_is_refused(tmp_path):
    src = _save(tmp_path / "anim.gif", fmt="GIF", mode="P")
    with pytest.raises(mm.ImageInputError):
        mm.preprocess_image(str(src))


def test_missing_file_is_refused(tmp_path):
    with pytest.raises(mm.ImageInputError):
        mm.preprocess_image(str(tmp_path / "nope.png"))


# ------------------------------------------------------------- extraction ---

def _forbid_provider(*_args, **_kwargs):
    raise AssertionError("no provider request may be made")


def test_offline_without_injected_extractor_is_unavailable(monkeypatch):
    monkeypatch.setattr(llm, "OFFLINE", True)
    monkeypatch.setattr(llm, "complete_json", _forbid_provider)
    with pytest.raises(mm.ExtractionUnavailable):
        mm.extract_decisions("tests/images/not-applicable.jpg")


def test_missing_key_is_unavailable_not_a_clean_result(monkeypatch):
    monkeypatch.setattr(llm, "OFFLINE", False)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.setattr(llm, "complete_json", _forbid_provider)
    with pytest.raises(mm.ExtractionUnavailable):
        mm.extract_decisions("tests/images/clean.jpg")


def test_injected_extractor_receives_prepared_jpeg_and_result_is_validated():
    seen = []

    def fake(prepared):
        seen.append(prepared)
        return clean()

    res = mm.extract_decisions("tests/images/clean.jpg", llm_complete_func=fake)
    assert isinstance(res, mm.DecisionExtraction)
    assert seen[0].mime == "image/jpeg" and seen[0].data[:2] == b"\xff\xd8"


def test_injected_result_with_invalid_confidence_is_refused():
    bad = clean(database=field("PostgreSQL", "Database: PostgreSQL", 2.0))
    with pytest.raises(ValidationError):
        mm.extract_decisions("tests/images/clean.jpg", llm_complete_func=lambda _p: bad)


def test_invalid_image_is_refused_before_any_extractor_runs(tmp_path):
    src = tmp_path / "broken.jpg"
    src.write_bytes(b"garbage")
    with pytest.raises(mm.ImageInputError):
        mm.extract_decisions(str(src), llm_complete_func=_forbid_provider)


def test_fixture_images_are_never_rewritten():
    before = {f: _digest_path(f) for f in _FIXTURES}
    mm.extract_decisions("tests/images/clean.jpg", llm_complete_func=lambda _p: clean())
    assert {f: _digest_path(f) for f in _FIXTURES} == before


_FIXTURES = [f"tests/images/{n}.jpg" for n in ("clean", "degraded", "ambiguous", "not-applicable")]


def _digest_path(p):
    with open(p, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def test_mocked_gateway_request_uses_jpeg_data_url_schema_and_logs_metadata_only(
    monkeypatch, tmp_path
):
    """Mock transport through the real llm.complete_json: no network, no key value used."""
    captured = {}

    def fake_create(**kwargs):
        captured.update(kwargs)
        return SimpleNamespace(
            model="mock/vision",
            usage=SimpleNamespace(prompt_tokens=11, completion_tokens=7, cost=None, model_extra={}),
            choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(clean())))],
        )

    log = tmp_path / "usage.jsonl"
    monkeypatch.setattr(llm, "OFFLINE", False)
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-placeholder-not-a-key")
    monkeypatch.setattr(llm, "LOG_PATH", log)
    monkeypatch.setattr(llm, "client", SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=fake_create))))

    res = mm.extract_decisions("tests/images/clean.jpg")

    assert conf.decide(res)["route"] == "accepted"
    image_part = captured["messages"][0]["content"][1]["image_url"]["url"]
    assert image_part.startswith("data:image/jpeg;base64,/9j/")
    schema = captured["response_format"]["json_schema"]["schema"]
    assert schema == mm.DecisionExtraction.model_json_schema()
    assert schema["additionalProperties"] is False

    line = json.loads(log.read_text().strip().splitlines()[-1])
    assert line["tokens_in"] == 11 and line["tokens_out"] == 7
    assert "base64" not in log.read_text()
    assert "Blue Whale" not in log.read_text()

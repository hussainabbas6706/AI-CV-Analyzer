from types import SimpleNamespace

import pytest
from groq import RateLimitError

from app.core.groq import analyze_cv_sync


def _fake_groq(content: str | None = None, error: Exception | None = None):
    class FakeCompletions:
        def create(self, **kwargs):
            assert kwargs["response_format"] == {"type": "json_object"}
            if error is not None:
                raise error
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=content))]
            )

    class FakeGroq:
        def __init__(self, *, api_key, timeout):
            assert api_key == "test-key"
            assert timeout == 30.0
            self.chat = SimpleNamespace(completions=FakeCompletions())

    return FakeGroq


def _patch_settings(monkeypatch, *, api_key: str | None = "test-key") -> None:
    monkeypatch.setattr(
        "app.core.groq.get_settings",
        lambda: SimpleNamespace(
            groq_api_key=api_key,
            groq_model="test-model",
        ),
    )


def test_analyze_cv_sync_validates_structured_output(monkeypatch) -> None:
    monkeypatch.setattr(
        "app.core.groq.Groq",
        _fake_groq(
            '{"candidate_name":"Test Candidate","candidate_email":null,"candidate_phone":null,"extracted_data":{"skills":["Python"]},"match_score":75,"requirement_results":[{"requirement_text":"Python","importance":"mandatory","status":"matched","evidence":"Python","reasoning":"Listed","score":1}],"reasoning_summary":"Strong match","score_breakdown":{"mandatory":75,"preferred":0}}'
        ),
    )
    _patch_settings(monkeypatch)

    result = analyze_cv_sync(
        cv_text="Python developer",
        criteria={"required_skills": ["Python"]},
    )

    assert result.candidate_name == "Test Candidate"
    assert result.match_score == 75
    assert result.requirement_results[0].status == "matched"


def test_analyze_cv_sync_fills_missing_evidence_and_reasoning(monkeypatch) -> None:
    monkeypatch.setattr(
        "app.core.groq.Groq",
        _fake_groq(
            '{"candidate_name":null,"candidate_email":null,"candidate_phone":null,"extracted_data":{},"match_score":50,"requirement_results":[{"requirement_text":"React","importance":"preferred","status":"partial","evidence":null,"reasoning":"","score":0.5}],"reasoning_summary":"Partial match","score_breakdown":{}}'
        ),
    )
    _patch_settings(monkeypatch)

    result = analyze_cv_sync(cv_text="Some CV", criteria={})

    assert result.requirement_results[0].evidence == "No CV evidence provided"
    assert result.requirement_results[0].reasoning == "No reasoning provided"


def test_analyze_cv_sync_raises_when_api_key_missing(monkeypatch) -> None:
    _patch_settings(monkeypatch, api_key=None)

    with pytest.raises(RuntimeError, match="GROQ_API_KEY is missing"):
        analyze_cv_sync(cv_text="CV", criteria={})


def test_analyze_cv_sync_rejects_empty_and_invalid_json(monkeypatch) -> None:
    _patch_settings(monkeypatch)

    monkeypatch.setattr("app.core.groq.Groq", _fake_groq(content=""))
    with pytest.raises(ValueError, match="empty response"):
        analyze_cv_sync(cv_text="CV", criteria={})

    monkeypatch.setattr("app.core.groq.Groq", _fake_groq(content="not-json"))
    with pytest.raises(ValueError, match="invalid JSON"):
        analyze_cv_sync(cv_text="CV", criteria={})

    monkeypatch.setattr("app.core.groq.Groq", _fake_groq(content='["array"]'))
    with pytest.raises(ValueError, match="JSON object"):
        analyze_cv_sync(cv_text="CV", criteria={})


def test_analyze_cv_sync_maps_rate_limit_error(monkeypatch) -> None:
    _patch_settings(monkeypatch)
    rate_limit = RateLimitError.__new__(RateLimitError)
    monkeypatch.setattr("app.core.groq.Groq", _fake_groq(error=rate_limit))

    with pytest.raises(RuntimeError, match="rate limit"):
        analyze_cv_sync(cv_text="CV", criteria={})

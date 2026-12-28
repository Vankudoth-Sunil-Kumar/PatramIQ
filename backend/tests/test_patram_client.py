"""Unit tests for Patram 1.5 configuration and adapter."""

import json
from pathlib import Path
import sys

import httpx
import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import Settings
from app.services.patram_client import PatramClient, PatramInferenceError


def test_safe_public_summary_never_exposes_secrets() -> None:
    settings = Settings(
        patram_api_key="super-secret-patram-key",
        hf_token="hf_secret_token_123",
        answer_api_key="secret-answer-key",
    )
    summary = settings.safe_public_summary()
    serialized = json.dumps(summary)
    assert "super-secret-patram-key" not in serialized
    assert "hf_secret_token_123" not in serialized
    assert "secret-answer-key" not in serialized
    assert summary["hf_token_configured"] is True


def test_fixture_mode_is_explicitly_labelled_simulated(tmp_path: Path) -> None:
    img = tmp_path / "page_1.png"
    img.write_bytes(b"fake-png-bytes")

    settings = Settings(patram_mode="fixture")
    client = PatramClient(settings)

    status = client.check_connectivity()
    assert status.ready is True
    assert status.is_live_patram is False
    assert status.provider_mode == "fixture"

    result = client.extract_page(
        image_path=img,
        document_id="doc-1",
        page_number=1,
        fixture_hint={
            "headings": ["Scholarship Notice 2026"],
            "extracted_text": "Minimum CGPA required is 8.0.",
            "structured_fields": {"min_cgpa": "8.0"},
        },
    )
    assert result.is_simulated is True
    assert result.provider_mode == "fixture"
    assert result.headings == ["Scholarship Notice 2026"]
    assert "Minimum CGPA required is 8.0." in result.extracted_text


def test_vllm_openai_adapter_parses_structured_json(tmp_path: Path) -> None:
    img = tmp_path / "page_1.png"
    img.write_bytes(b"fake-png-bytes")

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/models"):
            return httpx.Response(200, json={"data": [{"id": "bharatgenai/Patram1.5-7B"}]})
        body = json.loads(request.content.decode("utf-8"))
        assert body["model"] == "bharatgenai/Patram1.5-7B"
        content_parts = body["messages"][0]["content"]
        assert content_parts[1]["type"] == "image_url"
        assert content_parts[1]["image_url"]["url"].startswith("data:image/png;base64,")
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "headings": ["Eligibility Criteria"],
                                    "extracted_text": "Applicants must have family income below INR 4,50,000.",
                                    "tables": [],
                                    "structured_fields": {"income_limit": "INR 4,50,000"},
                                }
                            )
                        }
                    }
                ]
            },
        )

    transport = httpx.MockTransport(handler)
    settings = Settings(
        patram_mode="vllm_openai",
        patram_api_base_url="http://localhost:8000/v1",
        patram_max_retries=0,
    )
    client = PatramClient(settings, http_transport=transport)

    status = client.check_connectivity()
    assert status.ready is True
    assert status.is_live_patram is True

    result = client.extract_page(image_path=img, document_id="doc-2", page_number=1)
    assert result.is_simulated is False
    assert result.provider_mode == "vllm_openai"
    assert result.structured_fields["income_limit"] == "INR 4,50,000"


def test_vllm_openai_adapter_raises_after_retries(tmp_path: Path) -> None:
    img = tmp_path / "page_1.png"
    img.write_bytes(b"fake-png-bytes")

    def failing_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"error": "Service Unavailable"})

    settings = Settings(
        patram_mode="vllm_openai",
        patram_api_base_url="http://localhost:8000/v1",
        patram_max_retries=1,
    )
    client = PatramClient(
        settings,
        http_transport=httpx.MockTransport(failing_handler),
        retry_backoff_seconds=0.0,
    )

    with pytest.raises(PatramInferenceError):
        client.extract_page(image_path=img, document_id="doc-3", page_number=1)


def test_vllm_connectivity_false_when_model_missing(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"data": [{"id": "some-other-model"}]})

    settings = Settings(
        patram_mode="vllm_openai",
        patram_api_base_url="http://localhost:8000/v1",
    )
    client = PatramClient(settings, http_transport=httpx.MockTransport(handler))
    status = client.check_connectivity()
    assert status.ready is False
    assert status.is_live_patram is False
    assert "not found" in status.message


def test_vllm_does_not_retry_on_400_bad_request(tmp_path: Path) -> None:
    img = tmp_path / "page_1.jpg"
    img.write_bytes(b"fake-jpg-bytes")
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(400, json={"error": "Bad request"})

    settings = Settings(
        patram_mode="vllm_openai",
        patram_api_base_url="http://localhost:8000/v1",
        patram_max_retries=3,
    )
    client = PatramClient(
        settings,
        http_transport=httpx.MockTransport(handler),
        retry_backoff_seconds=0.0,
    )
    with pytest.raises(PatramInferenceError):
        client.extract_page(image_path=img, document_id="doc-4", page_number=1)
    assert calls == 1


def test_parse_patram_output_handles_prose_fenced_json_and_non_dict() -> None:
    client = PatramClient(Settings(patram_mode="fixture"))
    fenced = 'Here is the extracted result:\n```json\n{"headings": ["H1"], "extracted_text": "Hello"}\n```'
    parsed = client._parse_patram_output(
        raw_text=fenced,
        document_id="d1",
        page_number=1,
        provider_mode="vllm_openai",
        is_simulated=False,
        latency_ms=10.0,
    )
    assert parsed.headings == ["H1"]
    assert parsed.extracted_text == "Hello"

    non_dict = client._parse_patram_output(
        raw_text="[1, 2, 3]",
        document_id="d1",
        page_number=1,
        provider_mode="vllm_openai",
        is_simulated=False,
        latency_ms=10.0,
    )
    assert non_dict.extracted_text == "[1, 2, 3]"
    assert non_dict.warnings

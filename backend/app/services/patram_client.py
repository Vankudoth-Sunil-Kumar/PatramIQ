"""Verified Patram 1.5 document understanding adapter.

Supports three explicit modes:
1. `vllm_openai`: Connects to a live vLLM OpenAI-compatible server running
   `bharatgenai/Patram1.5-7B` (as documented in BharatGen's vllm_patch).
2. `huggingface_local`: Runs `bharatgenai/Patram1.5-7B` locally via
   `transformers.AutoModelForImageTextToText` + `AutoProcessor` with `trust_remote_code=True`.
3. `fixture`: Clearly labelled offline test fixture adapter used when neither
   GPU+HF_TOKEN nor a live Patram vLLM endpoint is available. Never masquerades
   as live Patram 1.5 inference.
"""

from __future__ import annotations

import base64
import json
import logging
import mimetypes
import re
import time
from pathlib import Path
from typing import Any

import httpx

from app.core.config import Settings
from app.schemas.patram import PatramConnectivityStatus, PatramPageExtraction, PatramTable

logger = logging.getLogger("patramiq.patram_client")

PATRAM_OCR3_PROMPT = (
    "You are Patram 1.5, a document understanding model. "
    "Read this document page image carefully and return a valid JSON object with keys: "
    '"headings" (list of section headings), '
    '"extracted_text" (complete reading-order text preserving facts, numbers, and dates), '
    '"tables" (list of objects with "title", "headers", "rows", "markdown"), and '
    '"structured_fields" (key-value pairs of important entities, IDs, dates, or amounts). '
    "Do not invent text that is not visible on the page."
)


class PatramInferenceError(RuntimeError):
    """Raised when Patram inference fails after configured retries."""


class PatramClient:
    """Adapter for BharatGen Patram 1.5 page-image document understanding."""

    def __init__(
        self,
        settings: Settings,
        http_transport: httpx.BaseTransport | None = None,
        retry_backoff_seconds: float = 0.5,
    ) -> None:
        self.settings = settings
        self._http_transport = http_transport
        self._retry_backoff_seconds = retry_backoff_seconds
        self._hf_model: Any = None
        self._hf_processor: Any = None

    def check_connectivity(self) -> PatramConnectivityStatus:
        """Verify whether Patram 1.5 is reachable in the configured mode."""
        mode = self.settings.patram_mode
        model_id = self.settings.patram_model_id

        if mode == "fixture":
            return PatramConnectivityStatus(
                provider_mode="fixture",
                model_id=model_id,
                ready=True,
                is_live_patram=False,
                message=(
                    "Running in clearly labelled OFFLINE FIXTURE mode. "
                    "No live Patram 1.5 GPU or vLLM endpoint is connected."
                ),
                details={"simulated": True},
            )

        if mode == "vllm_openai":
            url = f"{self.settings.patram_api_base_url.rstrip('/')}/models"
            headers = self._build_auth_headers()
            try:
                with httpx.Client(
                    timeout=10.0, transport=self._http_transport
                ) as client:
                    resp = client.get(url, headers=headers)
                    resp.raise_for_status()
                    payload = resp.json()
                available_models = [
                    m.get("id") for m in payload.get("data", []) if isinstance(m, dict)
                ]
                model_present = model_id in available_models
                return PatramConnectivityStatus(
                    provider_mode="vllm_openai",
                    model_id=model_id,
                    ready=model_present,
                    is_live_patram=model_present,
                    message=(
                        "Connected to live Patram 1.5 vLLM OpenAI-compatible endpoint."
                        if model_present
                        else f"Endpoint reachable, but model '{model_id}' not found in /models."
                    ),
                    details={
                        "endpoint": url,
                        "models_count": len(available_models),
                        "model_present": model_present,
                    },
                )
            except Exception as exc:
                return PatramConnectivityStatus(
                    provider_mode="vllm_openai",
                    model_id=model_id,
                    ready=False,
                    is_live_patram=False,
                    message=f"Patram vLLM endpoint unreachable: {exc}",
                    details={"endpoint": url},
                )

        # huggingface_local
        try:
            import importlib.util

            has_transformers = importlib.util.find_spec("transformers") is not None
            has_torch = importlib.util.find_spec("torch") is not None
            if not (has_transformers and has_torch):
                return PatramConnectivityStatus(
                    provider_mode="huggingface_local",
                    model_id=model_id,
                    ready=False,
                    is_live_patram=False,
                    message="Missing torch or transformers for local Hugging Face Patram inference.",
                )
            import torch

            cuda_available = torch.cuda.is_available()
            has_token = bool(self.settings.hf_token)
            ready = cuda_available and has_token
            msg = (
                "Local GPU and HF_TOKEN ready for Patram 1.5."
                if ready
                else "Local Patram 1.5 requires a CUDA GPU and HF_TOKEN."
            )
            return PatramConnectivityStatus(
                provider_mode="huggingface_local",
                model_id=model_id,
                ready=ready,
                is_live_patram=ready,
                message=msg,
                details={"cuda_available": cuda_available, "hf_token_configured": has_token},
            )
        except Exception as exc:
            return PatramConnectivityStatus(
                provider_mode="huggingface_local",
                model_id=model_id,
                ready=False,
                is_live_patram=False,
                message=f"Failed to inspect local Hugging Face environment: {exc}",
            )

    def extract_page(
        self,
        image_path: Path,
        document_id: str,
        page_number: int,
        prompt: str = PATRAM_OCR3_PROMPT,
        fixture_hint: dict[str, Any] | None = None,
    ) -> PatramPageExtraction:
        """Extract structured content from a rendered document page image."""
        if not image_path.exists():
            raise FileNotFoundError(f"Page image not found: {image_path}")

        mode = self.settings.patram_mode
        if mode == "vllm_openai":
            return self._extract_via_vllm(image_path, document_id, page_number, prompt)
        if mode == "huggingface_local":
            return self._extract_via_hf_local(image_path, document_id, page_number, prompt)
        return self._extract_via_fixture(
            image_path=image_path,
            document_id=document_id,
            page_number=page_number,
            fixture_hint=fixture_hint,
        )

    def _build_auth_headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.settings.patram_api_key:
            headers["Authorization"] = f"Bearer {self.settings.patram_api_key}"
        return headers

    def _extract_via_vllm(
        self,
        image_path: Path,
        document_id: str,
        page_number: int,
        prompt: str,
    ) -> PatramPageExtraction:
        image_b64 = base64.b64encode(image_path.read_bytes()).decode("ascii")
        mime_type, _ = mimetypes.guess_type(str(image_path))
        if not mime_type or not mime_type.startswith("image/"):
            mime_type = "image/png"
        url = f"{self.settings.patram_api_base_url.rstrip('/')}/chat/completions"
        payload = {
            "model": self.settings.patram_model_id,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:{mime_type};base64,{image_b64}"},
                        },
                    ],
                }
            ],
            "max_tokens": self.settings.patram_max_new_tokens,
            "temperature": 0.0,
        }

        last_error: Exception | None = None
        attempts = max(1, self.settings.patram_max_retries + 1)
        for attempt in range(1, attempts + 1):
            start = time.perf_counter()
            try:
                with httpx.Client(
                    timeout=float(self.settings.patram_timeout_seconds),
                    transport=self._http_transport,
                ) as client:
                    response = client.post(
                        url, headers=self._build_auth_headers(), json=payload
                    )
                    response.raise_for_status()
                    data = response.json()
                latency_ms = (time.perf_counter() - start) * 1000.0
                raw_text = data["choices"][0]["message"]["content"]
                return self._parse_patram_output(
                    raw_text=raw_text,
                    document_id=document_id,
                    page_number=page_number,
                    provider_mode="vllm_openai",
                    is_simulated=False,
                    latency_ms=latency_ms,
                )
            except httpx.HTTPStatusError as exc:
                last_error = exc
                status_code = exc.response.status_code
                logger.warning(
                    "Patram vLLM HTTP %s on attempt %s/%s for doc=%s page=%s",
                    status_code,
                    attempt,
                    attempts,
                    document_id,
                    page_number,
                )
                if status_code < 500 and status_code != 429:
                    break
            except (httpx.TimeoutException, httpx.TransportError, KeyError, ValueError) as exc:
                last_error = exc
                logger.warning(
                    "Patram vLLM attempt %s/%s failed for doc=%s page=%s: %s",
                    attempt,
                    attempts,
                    document_id,
                    page_number,
                    exc,
                )
            if attempt < attempts and self._retry_backoff_seconds > 0:
                time.sleep(self._retry_backoff_seconds * (2 ** (attempt - 1)))
        raise PatramInferenceError(
            f"Patram vLLM inference failed after {attempts} attempts: {last_error}"
        )

    def _extract_via_hf_local(
        self,
        image_path: Path,
        document_id: str,
        page_number: int,
        prompt: str,
    ) -> PatramPageExtraction:
        try:
            import torch
            from PIL import Image
            from transformers import AutoModelForImageTextToText, AutoProcessor
        except ImportError as exc:
            raise PatramInferenceError(
                "Local Hugging Face Patram inference requires torch, pillow, and transformers."
            ) from exc

        if self._hf_processor is None or self._hf_model is None:
            device = "cuda" if torch.cuda.is_available() else "cpu"
            token = self.settings.hf_token or None
            self._hf_processor = AutoProcessor.from_pretrained(
                self.settings.patram_model_id,
                trust_remote_code=True,
                token=token,
            )
            self._hf_model = AutoModelForImageTextToText.from_pretrained(
                self.settings.patram_model_id,
                trust_remote_code=True,
                torch_dtype=torch.bfloat16 if device == "cuda" else torch.float32,
                device_map=device,
                token=token,
            ).eval()

        start = time.perf_counter()
        image = Image.open(image_path).convert("RGB")
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "image", "image": image},
                    {"type": "text", "text": prompt},
                ],
            }
        ]
        text_prompt = self._hf_processor.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        inputs = self._hf_processor(
            text=[text_prompt], images=[image], return_tensors="pt"
        ).to(self._hf_model.device)
        with torch.no_grad():
            output_ids = self._hf_model.generate(
                **inputs,
                max_new_tokens=self.settings.patram_max_new_tokens,
                do_sample=False,
            )
        prompt_len = inputs["input_ids"].shape[1]
        raw_text = self._hf_processor.batch_decode(
            output_ids[:, prompt_len:], skip_special_tokens=True
        )[0]
        latency_ms = (time.perf_counter() - start) * 1000.0
        return self._parse_patram_output(
            raw_text=raw_text,
            document_id=document_id,
            page_number=page_number,
            provider_mode="huggingface_local",
            is_simulated=False,
            latency_ms=latency_ms,
        )

    def _extract_via_fixture(
        self,
        image_path: Path,
        document_id: str,
        page_number: int,
        fixture_hint: dict[str, Any] | None = None,
    ) -> PatramPageExtraction:
        """Offline test-fixture extraction. Always sets `is_simulated=True`."""
        start = time.perf_counter()
        hint = fixture_hint or {}
        tables = [PatramTable(**t) for t in hint.get("tables", [])]
        raw_payload = json.dumps(
            {
                "fixture": True,
                "image_path": str(image_path.name),
                "headings": hint.get("headings", []),
                "extracted_text": hint.get("extracted_text", ""),
                "tables": [t.model_dump() for t in tables],
                "structured_fields": hint.get("structured_fields", {}),
            },
            ensure_ascii=False,
        )
        latency_ms = (time.perf_counter() - start) * 1000.0
        return PatramPageExtraction(
            document_id=document_id,
            page_number=page_number,
            model_id=self.settings.patram_model_id,
            provider_mode="fixture",
            is_simulated=True,
            headings=hint.get("headings", []),
            extracted_text=hint.get(
                "extracted_text",
                f"[FIXTURE MODE] Simulated page extraction for {document_id} page {page_number}.",
            ),
            tables=tables,
            structured_fields=hint.get("structured_fields", {}),
            raw_output=raw_payload,
            latency_ms=latency_ms,
            warnings=[
                "Generated by offline Patram test fixture (PATRAM_MODE=fixture), not live Patram 1.5 inference."
            ],
        )

    def _parse_patram_output(
        self,
        raw_text: str,
        document_id: str,
        page_number: int,
        provider_mode: str,
        is_simulated: bool,
        latency_ms: float,
    ) -> PatramPageExtraction:
        """Parse JSON (including markdown-fenced JSON) or fallback plain-text output."""
        cleaned = raw_text.strip()
        fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned)
        if fence_match:
            cleaned = fence_match.group(1).strip()

        warnings: list[str] = []
        try:
            parsed = json.loads(cleaned)
            if not isinstance(parsed, dict):
                raise ValueError("Parsed JSON root is not an object.")
            tables = [
                PatramTable(**t) if isinstance(t, dict) else PatramTable(markdown=str(t))
                for t in parsed.get("tables", [])
            ]
            return PatramPageExtraction(
                document_id=document_id,
                page_number=page_number,
                model_id=self.settings.patram_model_id,
                provider_mode=provider_mode,  # type: ignore[arg-type]
                is_simulated=is_simulated,
                headings=[str(h) for h in parsed.get("headings", [])],
                extracted_text=str(parsed.get("extracted_text", "")),
                tables=tables,
                structured_fields=parsed.get("structured_fields", {}) or {},
                raw_output=raw_text,
                latency_ms=latency_ms,
                warnings=warnings,
            )
        except (json.JSONDecodeError, ValueError):
            warnings.append("Patram output was not a valid JSON object; stored as raw extracted_text.")
            return PatramPageExtraction(
                document_id=document_id,
                page_number=page_number,
                model_id=self.settings.patram_model_id,
                provider_mode=provider_mode,  # type: ignore[arg-type]
                is_simulated=is_simulated,
                extracted_text=raw_text,
                raw_output=raw_text,
                latency_ms=latency_ms,
                warnings=warnings,
            )

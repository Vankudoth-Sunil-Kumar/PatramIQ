# PatramIQ — Technical Write-Up (Track 2: Read, Then Retrieve)

**Product:** PatramIQ — *Intelligent Document Knowledge Engine* (`bharatgenai/Patram1.5-7B`)  
**Tagline:** *Read Anything. Retrieve Everything. Trust Every Answer.*

---

## 1. Problem & Proposed Solution
Institutional PDFs—circulars, fee schedules, addenda, and academic calendars—contain multi-column layouts, tables, and cross-document policy updates. Plain-text PDF extraction breaks table rows and loses layout context, causing downstream RAG systems to hallucinate or miss updated clauses. **PatramIQ** renders PDF pages to images, processes them with **BharatGen Patram 1.5**, indexes page-aware atomic chunks via hybrid Dense + BM25 retrieval, and produces citation-verified answers with explicit abstention.

## 2. Synthetic Corpus & Privacy
No real personal, Aadhaar, PAN, bank, or medical records are used. We created a 4-document, 6-page synthetic corpus (`data/sample_documents/`): `merit_scholarship_2026.pdf`, `merit_scholarship_addendum_2026.pdf` (intentional policy update/conflict), `hostel_allotment_circular_2026.pdf`, and `academic_calendar_2026_27.pdf`.

## 3. Why Patram 1.5 & Architecture
`PatramClient` (`backend/app/services/patram_client.py`) supports `vllm_openai` (OpenAI-compatible multimodal endpoint), `huggingface_local` (`AutoModelForImageTextToText` with `trust_remote_code=True`, `do_sample=False`), and `fixture` (explicitly labelled offline sanity check, `is_simulated=True`).

```text
User -> Streamlit UI -> FastAPI Backend -> Document Ingestion (SHA-256 Dedup)
  -> PyMuPDF Page Rendering (150 DPI PNG) -> Patram 1.5 Visual Inference
  -> Structured Extraction -> Page-Aware Atomic Table Indexing -> Hybrid Retrieval (Dense + BM25 + RRF)
  -> Evidence Validation & Conflict Check -> Grounded Answer / Abstention -> Page-Level Citations
```

## 4. Retrieval, Grounding & Evaluation Protocol
- **Atomic Table Chunking:** Tables are never split mid-row (`chunker.py`).
- **Hybrid Retrieval:** L2-normalized dense similarity + stopword-filtered `BM25Okapi` with saturating normalization (`bm25 / (bm25 + 4.0)`), query-term coverage, and RRF (`k=60`).
- **Dev-Split Abstention Tuning:** On a separate 10-question dev split (`patramiq-dev-v1.0`), sweeping `ABSTENTION_MIN_SCORE` (`0.18`, `0.25`, `0.28`, `0.32`) identified `0.28` as optimal (unanswerable abstention rose `0.20 → 0.60` with `0.00` false abstentions).
- **Fair Baseline:** Both `plain_text_baseline` and Patram read the exact same full-content synthetic PDFs on the 32-question benchmark (`patramiq-synth-v1.0`).

## 5. Evaluation Results & Hardware Disclosure
> **Important Hardware Disclosure:** This workstation has CPU-only PyTorch (`2.8.0+cpu`, no CUDA GPU) and no live vLLM endpoint. Therefore, **live `bharatgenai/Patram1.5-7B` inference could not be executed here** (`experiments/live_eval_report.json` is intentionally absent). The table below reports the **fixture sanity-check run** (`experiments/fixture_eval_report.json`, `PATRAM_MODE=fixture`, `ABSTENTION_MIN_SCORE=0.28`).

| Metric | Plain-Text Baseline | Patram (`fixture` sanity check) |
| --- | ---: | ---: |
| Recall@K (K=5) | 1.0000 | 1.0000 |
| MRR | 0.8642 | 0.9753 |
| Answer Accuracy | 0.5185 | 1.0000 |
| Citation Correctness | 0.8519 | 1.0000 |
| Abstention Accuracy | 0.8750 | 0.9688 |
| Unanswerable Abstention Acc | 1.0000 | 0.8000 |
| False Abstention Rate | 0.1481 | 0.0000 |
| Unsupported Answer Rate | 0.0000 | 0.2000 |
| Selective Risk | 0.3913 | 0.0357 |

## 6. Failure Analysis, Limitations & Future Work
- **Failure Case:** 1 of 5 unanswerable questions still exceeded `0.28` due to domain-shared keywords (`"scholarship"`, `"student"`). A cross-encoder reranker would filter topical-but-unanswered passages.
- **Limitations:** Live 7B BF16 inference requires a 20 GB+ GPU or vLLM server; offline runs use `HashedDenseEncoder` rather than neural embeddings.
- **Future Work:** Execute `scripts/run_evaluation.py` with `PATRAM_MODE=vllm_openai` on A100/H100 and persist `experiments/live_eval_report.json`.

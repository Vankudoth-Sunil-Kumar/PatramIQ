# PatramIQ — Technical Write-Up (Track 2: Read, Then Retrieve)

**Product:** PatramIQ — *Intelligent Document Knowledge Engine*  
**Tagline:** *Read Anything. Retrieve Everything. Trust Every Answer.*  
**Core Model:** BharatGen Patram 1.5 (`bharatgenai/Patram1.5-7B`)

---

## 1. Problem & Impact
Indian academic, government, and enterprise institutions rely on multi-page circulars, fee schedules, addenda, and policy notices containing dense tables and cross-document updates. Traditional OCR + naive chunking pipelines break table structure, lose page provenance, and hallucinate answers when policies are missing or superseded. **PatramIQ** turns Patram 1.5's vision-first page understanding into an auditable, citation-verified retrieval system that answers accurately across documents and explicitly abstains when evidence is absent.

## 2. Document Collection (Safe Synthetic Corpus)
To respect privacy and hackathon data rules (no real Aadhaar, PAN, bank, or medical records), we constructed a 4-document, 6-page synthetic institutional corpus (`data/sample_documents/` & `data/evaluation/patramiq_benchmark_v1.json`):
1. `merit_scholarship_2026.pdf` (2 pages: eligibility rules + 3-tier CGPA/stipend table)
2. `merit_scholarship_addendum_2026.pdf` (1 page: **intentional policy conflict** raising the income ceiling from INR 4,50,000 to INR 6,00,000 and extending the deadline)
3. `hostel_allotment_circular_2026.pdf` (2 pages: room/mess fee table + withdrawal refund policy)
4. `academic_calendar_2026_27.pdf` (1 page: semester schedule table + 75% attendance condonation rule)

## 3. Patram 1.5 Integration & Architecture
`PatramClient` (`backend/app/services/patram_client.py`) separates page-image reading from retrieval and supports three explicit modes:
- `vllm_openai`: Connects to a live vLLM OpenAI-compatible server (`bharatgenai/Patram1.5-7B`) with base64 PNG page images, OCR 3.0 JSON prompt, dynamic MIME types, `/models` verification, and transient-error retries.
- `huggingface_local`: Runs `AutoProcessor` + `AutoModelForImageTextToText` (`trust_remote_code=True`, `do_sample=False`) on CUDA GPUs with `HF_TOKEN`.
- `fixture`: Clearly labelled offline test fixture (`is_simulated=True`) used when no 20 GB+ GPU or live endpoint is present—never masquerading as live Patram inference.

```mermaid
flowchart LR
  A[PDF Upload + SHA-256 Dedup] --> B[PyMuPDF 150 DPI PNG Render]
  B --> C[Patram 1.5 Page Understanding]
  C --> D[Page-Aware Chunker + Atomic Tables]
  D --> E[Hybrid Index: Dense + BM25 + RRF]
  E --> F[Grounded QA + Conflict Check + Abstention]
  F --> G[Verified Document & Page Citations]
```

## 4. Retrieval & Grounded Answering Methodology
- **Atomic Table Chunking (`chunker.py`):** Each `PatramTable` is preserved as an indivisible chunk alongside `document_id`, `document_name`, `page_number`, and `section_heading`.
- **Hybrid Retrieval (`retriever.py`):** Combines L2-normalized dense similarity with stopword-filtered `BM25Okapi` using saturating normalization (`bm25 / (bm25 + 4.0)`), query-term coverage, and Reciprocal Rank Fusion (`k=60`).
- **Abstention & Conflict Detection (`qa_service.py`):** Queries scoring below `ABSTENTION_MIN_SCORE` (`0.18`) trigger explicit abstention (`"Not found in the uploaded documents"`). Differing numeric values across retrieved documents raise a `has_conflicts` warning rather than silently choosing one source.

## 5. Evaluation Methodology & Actual Results
We evaluated a **fixed 32-question benchmark** (`patramiq-synth-v1.0`: 8 direct factual, 8 table, 8 multi-page, 3 conflict, 5 unanswerable) comparing **Plain-Text Baseline** (`page.get_text("text")`) against **Patram 1.5** using the identical chunker, retriever, and abstention threshold via `python scripts/run_evaluation.py`.

> **Provenance Note:** The run below was executed in `PATRAM_MODE=fixture` (`is_simulated_patram=True`) on a CPU-only laptop; live GPU/vLLM evaluation uses the exact same script with `PATRAM_MODE=vllm_openai`.

| Metric | Plain-Text Baseline | Patram 1.5 (`fixture`) |
| --- | ---: | ---: |
| **Recall@K (K=5)** | 1.0000 | 1.0000 |
| **MRR** | 0.8148 | **0.9753** |
| **Answer Accuracy** | 0.1852 | **1.0000** |
| **Citation Correctness** | 0.9630 | **1.0000** |
| **Abstention Accuracy** | 0.9375 | 0.9062 |
| **Unsupported Answer Rate** | 0.2000 | 0.6000 |
| **Avg Retrieval Latency (ms)** | 0.548 | 0.580 |

## 6. Failure Cases, Limitations & Future Improvements
- **Observed Failure Case:** 3 of 5 unanswerable questions contained generic domain words (`"student"`, `"fee"`, `"campus"`) that matched indexed documents and scored ~0.20–0.23, slightly above `ABSTENTION_MIN_SCORE=0.18`. Raising `ABSTENTION_MIN_SCORE` to `0.25` or adding a cross-encoder reranker would eliminate these false positives.
- **Limitations:** Current offline runs use `PATRAM_MODE=fixture` and `HashedDenseEncoder` due to CPU-only hardware; full `bharatgenai/Patram1.5-7B` BF16 inference requires a 20 GB+ GPU or vLLM endpoint.
- **Future Work:** Run live `vllm_openai` benchmarks on A100/H100, add Indic-language query translation tests, and integrate `sentence-transformers` + `faiss` persistence for 10,000+ page repositories.

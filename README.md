# PatramIQ — Intelligent Document Knowledge Engine

**Tagline:** *Read Anything. Retrieve Everything. Trust Every Answer.*  
**Hackathon:** BharatGen Patram Innovision — Track 2: *Read, Then Retrieve*  
**Core Model:** `bharatgenai/Patram1.5-7B`

---

## Overview

PatramIQ is a document intelligence platform that renders complex document pages as images, extracts structured knowledge (text, tables, headings, and key-value fields) using **BharatGen Patram 1.5**, indexes page-aware chunks with hybrid dense + BM25 retrieval, and produces evidence-grounded answers with exact document and page citations—explicitly abstaining when evidence is insufficient.

## Repository Structure

```text
patramiq/
  backend/
    app/
      core/         # Configuration & structured logging
      schemas/      # Pydantic request/response contracts
      services/     # Patram 1.5 client & document processing
    tests/          # Unit and end-to-end tests
    requirements.txt
  .env.example
  pyproject.toml
  README.md
```

## Quick Start (Milestone 1)

```bash
cp .env.example .env
pip install -r backend/requirements.txt
python -m pytest -v
```

> **Note on Patram 1.5 Modes:** Set `PATRAM_MODE=vllm_openai` (for a live vLLM Patram 1.5 server), `PATRAM_MODE=huggingface_local` (for local CUDA GPU inference with `HF_TOKEN`), or `PATRAM_MODE=fixture` (clearly labelled offline test fixture mode).

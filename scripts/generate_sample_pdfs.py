"""Generate the 4 synthetic sample PDFs into data/sample_documents/ for live demos.

Usage:
    python scripts/generate_sample_pdfs.py
"""

import json
from pathlib import Path

import pymupdf as fitz

REPO_ROOT = Path(__file__).resolve().parents[1]
BENCHMARK_PATH = REPO_ROOT / "data" / "evaluation" / "patramiq_benchmark_v1.json"
OUT_DIR = REPO_ROOT / "data" / "sample_documents"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    dataset = json.loads(BENCHMARK_PATH.read_text(encoding="utf-8"))
    for doc_spec in dataset["documents"]:
        doc = fitz.open()
        for page_spec in doc_spec["pages"]:
            page = doc.new_page()
            ext = page_spec["fixture_extraction"]
            lines = []
            if ext.get("headings"):
                lines.append(" | ".join(ext["headings"]))
                lines.append("")
            lines.append(ext.get("extracted_text", page_spec["pdf_text"]))
            for tbl in ext.get("tables", []):
                lines.append("")
                lines.append(f"TABLE: {tbl.get('title', '')}")
                if tbl.get("headers"):
                    lines.append(" | ".join(tbl["headers"]))
                for row in tbl.get("rows", []):
                    lines.append(" | ".join(row))
            page.insert_text((50, 60), "\n".join(lines), fontsize=10)
        out_path = OUT_DIR / doc_spec["filename"]
        doc.save(str(out_path))
        doc.close()
        print(f"Generated: {out_path}")


if __name__ == "__main__":
    main()

"""Central configuration & secret-safe environment loader for Spring_agents_resumes."""

from __future__ import annotations

import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
CORPUS_DIR = ROOT_DIR / "corpus"
PDF_DIR = ROOT_DIR / "generated_pdfs"
RUNS_DIR = ROOT_DIR / "runs"
REPORTS_DIR = ROOT_DIR / "reports"

TARGET_REPO_DIR = Path(r"D:\ProductionByAsher\ResumeValidatorConsolidated")
TARGET_ML_DIR = TARGET_REPO_DIR / "ml-service"
TARGET_BACKEND_DIR = TARGET_REPO_DIR / "backend"

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
# Recommended 6GB-VRAM-safe lightweight model (never OOMs an RTX 4050 6GB)
OLLAMA_MODEL = os.environ.get("AGENT_OLLAMA_MODEL", "qwen2.5:3b")

for _d in (CORPUS_DIR, PDF_DIR, RUNS_DIR, REPORTS_DIR):
    _d.mkdir(parents=True, exist_ok=True)


def load_github_token() -> str:
    """Reads GITHUB_TOKEN from environment or local dev .env without ever persisting it."""
    tok = os.environ.get("GITHUB_TOKEN", "").strip()
    if tok:
        return tok
    for env_candidate in (
        ROOT_DIR / ".env",
        Path(r"D:\coding\resumematcher\.env"),
        TARGET_REPO_DIR / ".env",
    ):
        if env_candidate.exists():
            try:
                for line in env_candidate.read_text(encoding="utf-8").splitlines():
                    line = line.strip()
                    if line.startswith("GITHUB_TOKEN="):
                        val = line.split("=", 1)[1].strip().strip('"').strip("'")
                        if val:
                            return val
            except Exception:
                pass
    return ""

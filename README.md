# Spring_agents_resumes — Autonomous Multi-Agent QA & Red-Team Harness

An independent, zero-production-impact **6-Agent Autonomous Testing & Adversarial QA System** built to continuously stress-test `ResumeValidatorConsolidated` across **100+ real-profile & adversarial resume PDFs**.

> **Strict Safety Rule (Orchestrator Gatekeeper):** None of the helper agents can ever directly modify `ResumeValidatorConsolidated`. Every vulnerability idea, bug report, or suggested fix is emitted as a structured review ticket and gated by the Orchestrator — risky/regressive proposals are explicitly rejected with fault feedback, and only verified zero-regression fixes are applied.

---

## Multi-Agent Architecture

```mermaid
flowchart LR
    S["01 · Scout Agent<br/>(OpenAlex + GitHub + LeetCode)"] -->|"100 Ground-Truth Profiles"| F["02 · PDF Forge Agent<br/>(5 Realistic Templates + Optional Ollama 3B)"]
    F -->|"100 Realistic & Adversarial PDFs"| R["03 · Pipeline Runner Agent<br/>(Real ML Sidecar + Java Engines)"]
    R -->|"Full Telemetry JSON"| J["04 · Judge & Critic Agent<br/>(12 Objective Rubrics)"]
    J -->|"Pass/Fail + Defect Tickets"| V["05 · Vulnerability Hunter Agent<br/>(New Attack & Edge-Case Ideation)"]
    V -->|"New Torture Cases (Round N+1)"| F
    J -->|"Review Queue"| O["06 · Orchestrator Gatekeeper<br/>(Approve Safe Fixes / Reject Risky Ideas)"]
    V -->|"Review Queue"| O
```

### Agent Roles
1. **`agents/scout_agent.py` (Scout):** Queries public **OpenAlex** CS/ML/Systems research papers, matches real public **GitHub** developers/repositories, and probes real public **LeetCode** GraphQL profiles to build a diverse 100-profile Ground-Truth Corpus (Real Researchers + Real GitHub Devs + Partial-Link Profiles + Controlled Cheaters + Layout/Edge-Case Torture Profiles).
2. **`agents/pdf_forge_agent.py` (PDF Forge):** Generates realistic, varied PDF resumes using **5 distinct rendering engines/templates** (`classic_latex`, `modern_two_col`, `compact_ats`, `minimalist_creative`, `adversarial_stealth`) via ReportLab and PyMuPDF with real clickable hyperlinks, DOI links, dark banners, 2-column sidebars, and optional local Ollama enrichment.
3. **`agents/pipeline_runner_agent.py` (Pipeline Runner):** Executes all 100 PDFs through the real `ResumeValidatorConsolidated` Python ML engines (`pdf_forensics`, `pdf_processor`, `extractor`, `matcher`, `skill_dag`) and Java verification/timeline/anchor engines.
4. **`agents/judge_agent.py` (Judge & Critic):** Grades every single resume against ground truth across 12 rubrics (Name, GitHub/LeetCode anchors, Skills precision/recall, YOE/Experience, Publications/DOIs, PDF X-Ray FP/FN, Timeline FP/FN, Matcher sanity, Skill-DAG monotonicity) and sends actionable feedback back to Forge & Orchestrator.
5. **`agents/vuln_hunter_agent.py` (Vulnerability Hunter):** Analyzes Judge failure clusters and generates new real-world edge-case & adversarial scenarios for the next round (Round 2, Round 3, ...).
6. **`agents/orchestrator.py` (Orchestrator Gatekeeper):** Coordinates multi-round back-and-forth loops, audits every agent proposal for regression/false-positive risk, rejects flawed proposals with explicit reasoning, and outputs an approved fix queue.

## Hardware & Local Ollama Note (6 GB VRAM RTX 4050)
- Designed to run **blazingly fast even with Ollama stopped** (deterministic synthesis from real GitHub repo READMEs/descriptions & OpenAlex paper abstracts).
- Optional `--use-ollama` flag supports lightweight 6 GB VRAM-safe models (`qwen2.5:3b` or `llama3.2:3b`, ~2.0 GB VRAM) with automatic 5-second fallback if Ollama is offline.

## Quick Start
```bash
python -m agents.orchestrator --rounds 2 --target-count 100
```

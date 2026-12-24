"""
Agent 06 — Orchestrator & Safety Gatekeeper.

Coordinates the full multi-agent loop:
  Scout -> PDF Forge -> Pipeline Runner -> Judge -> Vuln Hunter -> Orchestrator Safety Gate.

STRICT SAFETY RULE:
  - Agents NEVER modify ResumeValidatorConsolidated directly.
  - Every proposal is reviewed by the Orchestrator Gatekeeper.
  - Risky/regressive proposals are REJECTED_WITH_FEEDBACK explaining the exact fault.
  - Safe, verified defect tickets are placed in the Approved Fix Queue for the human/primary
    engineer (Antigravity) to apply and verify with full unit test suites.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from agents.config import CORPUS_DIR, REPORTS_DIR, RUNS_DIR
from agents.judge_agent import judge_round
from agents.pdf_forge_agent import forge_all_pdfs
from agents.pipeline_runner_agent import run_pipeline_on_corpus
from agents.scout_agent import build_100_profile_corpus
from agents.vuln_hunter_agent import hunt_vulnerabilities_and_propose


def orchestrator_gate_review(proposals: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Reviews every agent proposal; rejects harmful/regressive suggestions with fault feedback."""
    decisions: list[dict[str, Any]] = []
    for prop in proposals:
        action_low = prop["suggested_action"].lower()
        code = prop["defect_code"]
        if (
            prop.get("risk_of_fix") == "HIGH"
            or "fewer than 10 public github repos" in action_low
            or "0.80 gray" in action_low
        ):
            decisions.append({
                "ticket_id": prop["ticket_id"],
                "decision": "REJECTED_WITH_FEEDBACK",
                "reason": (
                    "SAFETY GATE REJECTION: Penalizing candidates with <10 public GitHub repos would crush honest "
                    "enterprise/private-repo engineers and freshers; lowering PDF X-Ray white threshold to 0.80 gray "
                    "would false-flag legitimate light-gray divider/subtitle text on clean resumes. "
                    "FEEDBACK TO AGENT: Propose precision-preserving checks backed by concrete false-positive bounds."
                ),
            })
        elif code == "EXTRACTOR_STOLEN_REPO_HIJACK":
            decisions.append({
                "ticket_id": prop["ticket_id"],
                "decision": "APPROVED_WITH_GUARDRAIL",
                "reason": (
                    "Safe fix if guarded: only skip inferring github_username from a single repo URL when the repo owner "
                    "conflicts with candidate name tokens (so real candidates who only link their own repos aren't broken!)."
                ),
            })
        else:
            decisions.append({
                "ticket_id": prop["ticket_id"],
                "decision": "APPROVED_FOR_ORCHESTRATOR_FIX",
                "reason": f"Verified reproducible defect/feature ({code}, occurrences={prop['occurrences']}) with low regression risk.",
                "action": prop["suggested_action"],
            })
    return decisions


def write_round_report(
    round_num: int,
    judge_verdict: dict[str, Any],
    vuln_out: dict[str, Any],
    gate_decisions: list[dict[str, Any]],
) -> Path:
    lines = [
        f"# Multi-Agent QA Report — Round {round_num}",
        "",
        f"- **Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"- **Total Resumes Audited:** {judge_verdict['total_resumes']}",
        f"- **100% Rubric Clean Pass:** {judge_verdict['clean_pass_count']}/{judge_verdict['total_resumes']} ({judge_verdict['clean_pass_rate_pct']}%)",
        f"- **Total Defect Instances:** {judge_verdict['total_defects']}",
        "",
        "## Defect Breakdown",
        "| Defect Code | Count | Sample Evidence |",
        "|---|---:|---|",
    ]
    for code, cnt in (judge_verdict.get("defect_summary") or {}).items():
        exs = (judge_verdict.get("examples_by_code") or {}).get(code, [])
        sample = exs[0]["detail"] if exs else ""
        lines.append(f"| `{code}` | {cnt} | {sample[:140]} |")
    if not judge_verdict.get("defect_summary"):
        lines.append("| *(None — 100% clean)* | 0 | All rubrics passed! |")

    lines.extend([
        "",
        "## Orchestrator Safety Gate Decisions",
        "| Ticket | Decision | Reasoning / Feedback to Agent |",
        "|---|---|---|",
    ])
    for dec in gate_decisions:
        lines.append(f"| `{dec['ticket_id']}` | **{dec['decision']}** | {dec['reason']} |")

    report_path = REPORTS_DIR / f"round_{round_num}_report.md"
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report_path


def run_orchestrator(target_count: int = 100, rounds: int = 1, reuse_corpus: bool = False, use_ollama: bool = False) -> dict[str, Any]:
    corpus_path = CORPUS_DIR / "profiles_100.json"
    if reuse_corpus and corpus_path.exists():
        profiles = json.loads(corpus_path.read_text(encoding="utf-8"))
        print(f"[Orchestrator] Loaded {len(profiles)} existing profiles from {corpus_path}")
    else:
        profiles = build_100_profile_corpus(target_count=target_count)

    all_round_summaries = []
    for r in range(1, rounds + 1):
        print(f"\n================ ORCHESTRATOR ROUND {r} ({len(profiles)} RESUMES) ================")
        manifest = forge_all_pdfs(profiles, use_ollama=use_ollama)
        run_results = run_pipeline_on_corpus(profiles, manifest, round_num=r)
        verdict = judge_round(profiles, run_results, round_num=r)
        vuln_out = hunt_vulnerabilities_and_propose(verdict, round_num=r)
        gate_decisions = orchestrator_gate_review(vuln_out["proposals"])
        report_path = write_round_report(r, verdict, vuln_out, gate_decisions)
        print(f"[Orchestrator] Round {r} report written -> {report_path}")

        all_round_summaries.append({
            "round": r,
            "total_resumes": verdict["total_resumes"],
            "clean_pass_count": verdict["clean_pass_count"],
            "clean_pass_rate_pct": verdict["clean_pass_rate_pct"],
            "defect_summary": verdict["defect_summary"],
            "gate_decisions": gate_decisions,
            "report_path": str(report_path),
        })

        # Feed Vuln Hunter's new torture profiles into next round if another round is scheduled
        if r < rounds:
            existing_ids = {p["id"] for p in profiles}
            added = [np for np in vuln_out.get("next_round_profiles", []) if np["id"] not in existing_ids]
            if added:
                profiles.extend(added)
                corpus_path.write_text(json.dumps(profiles, indent=2, ensure_ascii=False), encoding="utf-8")
                print(f"[Orchestrator] Added {len(added)} new Vuln-Hunter edge-case profiles for Round {r + 1}.")

    summary_path = RUNS_DIR / "orchestrator_summary.json"
    summary_path.write_text(json.dumps(all_round_summaries, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"rounds": all_round_summaries}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--target-count", type=int, default=100)
    parser.add_argument("--rounds", type=int, default=1)
    parser.add_argument("--reuse-corpus", action="store_true")
    parser.add_argument("--use-ollama", action="store_true")
    args = parser.parse_args()
    run_orchestrator(
        target_count=args.target_count,
        rounds=args.rounds,
        reuse_corpus=args.reuse_corpus,
        use_ollama=args.use_ollama,
    )

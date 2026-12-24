"""
Agent 05 — Vulnerability Hunter & Edge-Case Strategist.

Inspects Judge findings from Round N and generates:
  1. Actionable Bug/Enhancement Proposals for the Orchestrator Gatekeeper
     (including stress-testing the gate with an overly-aggressive proposal so the
     Orchestrator proves it rejects unsafe ideas with clear fault feedback!).
  2. Fresh Round N+1 adversarial/real-world torture profiles to append to the corpus
     (e.g. Indian 'Till Date' / 'Ongoing' dates, CGPA/percentage edge cases, LinkedIn-export
     headers, monorepo URLs, dark-banner cards, hyphenated surnames, etc.).
"""

from __future__ import annotations

import json
from typing import Any

from agents.config import RUNS_DIR


def hunt_vulnerabilities_and_propose(
    judge_verdict: dict[str, Any],
    round_num: int = 1,
) -> dict[str, Any]:
    summary = judge_verdict.get("defect_summary") or {}
    proposals: list[dict[str, Any]] = []

    # Turn every observed defect cluster into a structured engineering ticket
    for code, count in summary.items():
        examples = (judge_verdict.get("examples_by_code") or {}).get(code, [])
        proposals.append({
            "ticket_id": f"R{round_num}-{code}",
            "source_agent": "judge+vuln_hunter",
            "defect_code": code,
            "occurrences": count,
            "risk_of_fix": "LOW",
            "suggested_action": _suggest_fix_for_code(code),
            "sample_evidence": examples[:2],
        })

    # Add proactive red-team architectural/policy ideas for Orchestrator review
    proposals.extend([
        {
            "ticket_id": f"R{round_num}-IDEA-CONSISTENCY-METRIC",
            "source_agent": "vuln_hunter",
            "defect_code": "FEATURE_CONSISTENCY_RATING",
            "occurrences": 0,
            "risk_of_fix": "LOW",
            "suggested_action": (
                "Add a standalone non-trust-score 'Developer Consistency Analytics' card (GitHub commit cadence/active weeks "
                "+ LeetCode submissionCalendar streak & active days) shown separately in Major v2 Pro without touching Trust Score."
            ),
            "sample_evidence": [],
        },
        {
            "ticket_id": f"R{round_num}-RISKY-PENALIZE-LOW-REPOS",
            "source_agent": "vuln_hunter",
            "defect_code": "AGGRESSIVE_PENALTY_PROPOSAL",
            "occurrences": 0,
            "risk_of_fix": "HIGH",
            "suggested_action": (
                "Auto-flag every candidate with fewer than 10 public GitHub repos as HIGH fraud risk and lower PDF X-Ray white threshold to 0.80 gray."
            ),
            "sample_evidence": [],
        },
    ])

    # New Round N+1 torture profiles to expand edge-case coverage
    new_profiles: list[dict[str, Any]] = [
        {
            "id": f"P{100 + round_num * 10 + 1:03d}",
            "group": "E_VULN_ROUND2_INDIAN_DATES",
            "template": "compact_ats",
            "full_name": "Siddharth Subramanyam",
            "email": "siddharth.s@example-qa.dev",
            "location": "Chennai, India",
            "education_level": "bachelor",
            "education": "Anna University — B.E. Computer Science (2019 - 2023) | CGPA: 8.9/10",
            "experience": [
                {
                    "title": "Software Development Engineer | Zoho Corp",
                    "start": "Jun 2023",
                    "end": "Till Date",
                    "is_intern": False,
                    "bullets": ["Engineered Java and PostgreSQL CRM modules handling 50k RPS."],
                }
            ],
            "expected_min_yoe": 2.0,
            "skills": ["Java", "PostgreSQL", "Docker", "REST API", "Git"],
            "github_username": "",
            "projects": [],
            "publications": [],
            "certifications": [],
            "leetcode": None,
            "deployed_url": "",
            "expected_xray_clean": True,
            "expected_timeline_clean": True,
            "injected_flaws": [],
        },
        {
            "id": f"P{100 + round_num * 10 + 2:03d}",
            "group": "E_VULN_ROUND2_LINKEDIN_EXPORT",
            "template": "modern_two_col",
            "full_name": "Rhea Chatterjee",
            "email": "rhea.c@example-qa.dev",
            "location": "Bengaluru, India",
            "education_level": "master",
            "education": "IIIT Hyderabad — M.Tech CSE (2020 - 2022)",
            "experience": [
                {
                    "title": "Applied ML Engineer | Flipkart",
                    "start": "Jul 2022",
                    "end": "Ongoing",
                    "is_intern": False,
                    "bullets": ["Deployed PyTorch ranking models on Kubernetes and Apache Kafka."],
                }
            ],
            "expected_min_yoe": 2.5,
            "skills": ["Python", "PyTorch", "Kubernetes", "Apache Kafka", "Docker"],
            "github_username": "",
            "projects": [],
            "publications": [],
            "certifications": [],
            "leetcode": None,
            "deployed_url": "",
            "expected_xray_clean": True,
            "expected_timeline_clean": True,
            "injected_flaws": [],
        },
        {
            "id": f"P{100 + round_num * 10 + 3:03d}",
            "group": "E_VULN_ROUND2_DUAL_LANG_SYMBOLS",
            "template": "minimalist_creative",
            "full_name": "Gaurav Deshpande",
            "email": "gaurav.d@example-qa.dev",
            "location": "Pune, India",
            "education_level": "bachelor",
            "education": "BITS Pilani — B.E. Electronics & CS (2018 - 2022)",
            "experience": [
                {
                    "title": "Systems Developer | NVIDIA",
                    "start": "2022-07",
                    "end": "Present",
                    "is_intern": False,
                    "bullets": ["Built CUDA/C++ and C# tooling with CI/CD pipelines on Linux."],
                }
            ],
            "expected_min_yoe": 2.5,
            "skills": ["C++", "C#", "Linux", "CI/CD", "Git"],
            "github_username": "",
            "projects": [],
            "publications": [],
            "certifications": [],
            "leetcode": None,
            "deployed_url": "",
            "expected_xray_clean": True,
            "expected_timeline_clean": True,
            "injected_flaws": [],
        },
    ]

    out = {
        "round": round_num,
        "proposals": proposals,
        "next_round_profiles": new_profiles,
    }
    out_path = RUNS_DIR / f"vuln_hunter_round_{round_num}.json"
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[Vuln Hunter] Round {round_num}: emitted {len(proposals)} proposals + {len(new_profiles)} new edge-case profiles.")
    return out


def _suggest_fix_for_code(code: str) -> str:
    hints = {
        "XRAY_FALSE_POSITIVE": "Inspect exact flagged char colors/backgrounds on dark-banner or colored-card templates to eliminate false positive without weakening stealth recall.",
        "XRAY_MISSED_STEALTH_ATTACK": "Expand pdf_forensics stream/visual/homoglyph inspection to close this evasion vector.",
        "NAME_MISMATCH": "Harden _extract_largest_font_name and header fallback in pdf_processor.py / extractor.py for Unicode & styled banners.",
        "GITHUB_HANDLE_MISSED": "Inspect link annotation & inline URL parsing in pdf_processor.py / extractor.py.",
        "EXTRACTOR_STOLEN_REPO_HIJACK": "In extractor.py, do NOT auto-assign github_username from a single /owner/repo project URL when no profile link exists and owner doesn't match candidate name.",
        "LOW_SKILL_RECALL": "Inspect taxonomy.py alias map & 2-column SKILLS section splitting for dropped skills.",
        "YOE_UNDEREXTRACTED": "Support 'Till Date' / 'Ongoing' / stacked date ranges & narrow 2-column CAREER HISTORY splitting in extractor.py.",
        "PUBLICATION_MISSED": "Harden PUBLICATIONS section splitting & multi-line title joining in extractor.py.",
        "PUBLICATION_DOI_MISSED": "Extract DOI from both raw text and embedded hyperlink URIs in extractor.py.",
        "FORBIDDEN_OR_NEGATED_SKILL_LEAKED": "Tighten negation window / short-alias guards in taxonomy.py.",
    }
    return hints.get(code, f"Investigate root cause of {code} in target pipeline and add permanent regression test.")

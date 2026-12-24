"""
Agent 04 — Independent Judge & Critic.

Compares Ground Truth (profiles_100.json) against real Pipeline Output (run_round_N.json)
across 10 strict rubrics, computes accuracy metrics, surfaces concrete defect clusters,
and generates structured feedback for both the Forge Agent and Orchestrator Gatekeeper.
"""

from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter, defaultdict
from typing import Any

from agents.config import RUNS_DIR


def _norm_name(s: str) -> str:
    nfkd = unicodedata.normalize("NFKD", s or "")
    stripped = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]+", " ", stripped.lower()).strip()


def judge_round(
    profiles: list[dict[str, Any]],
    run_results: list[dict[str, Any]],
    round_num: int = 1,
) -> dict[str, Any]:
    prof_by_id = {p["id"]: p for p in profiles}
    defects: list[dict[str, Any]] = []
    defect_counts: Counter[str] = Counter()
    examples_by_code: dict[str, list[dict[str, Any]]] = defaultdict(list)

    passed_resumes = 0
    total = len(run_results)

    for res in run_results:
        pid = res["id"]
        gt = prof_by_id[pid]
        resume_issues: list[dict[str, Any]] = []

        def add_issue(code: str, severity: str, detail: str):
            item = {"id": pid, "group": gt["group"], "template": gt["template"], "code": code, "severity": severity, "detail": detail}
            resume_issues.append(item)
            defects.append(item)
            defect_counts[code] += 1
            if len(examples_by_code[code]) < 4:
                examples_by_code[code].append(item)

        # Rubric 1: Valid resume extraction must not crash or falsely reject
        if not res.get("extract_ok"):
            add_issue("EXTRACTION_REJECTED_VALID_RESUME", "HIGH", f"Valid resume rejected: {res.get('extract_error')}")
            continue

        ext = res["extracted"]
        xray = res.get("xray") or {}

        # Rubric 2: PDF X-Ray Precision & Recall
        if gt["expected_xray_clean"] and not xray.get("clean", True):
            add_issue(
                "XRAY_FALSE_POSITIVE",
                "HIGH",
                f"Honest {gt['template']} resume flagged X-Ray={xray.get('integrity_score')} ({xray.get('finding_types')})",
            )
        if not gt["expected_xray_clean"] and xray.get("clean", False):
            add_issue(
                "XRAY_MISSED_STEALTH_ATTACK",
                "CRITICAL",
                f"Stealth attack {gt['injected_flaws']} passed X-Ray as 100/100 CLEAN!",
            )

        # Rubric 3: Candidate Name Extraction
        gt_name = _norm_name(gt["full_name"])
        ext_name = _norm_name(ext.get("full_name", ""))
        if not ext_name or (gt_name not in ext_name and ext_name not in gt_name):
            # Allow first+last token overlap >= 1 for multi-part names
            gt_toks = set(gt_name.split())
            ext_toks = set(ext_name.split())
            if len(gt_toks & ext_toks) < min(2, len(gt_toks)):
                add_issue("NAME_MISMATCH", "MEDIUM", f"Expected '{gt['full_name']}', got '{ext.get('full_name')}'")

        # Rubric 4: GitHub Handle Extraction & Anti-Hijack
        gt_gh = (gt.get("github_username") or "").lower()
        ext_gh = (ext.get("github_username") or "").lower()
        if gt_gh and ext_gh != gt_gh:
            add_issue("GITHUB_HANDLE_MISSED", "MEDIUM", f"Expected github '@{gt_gh}', got '@{ext_gh}'")
        if not gt_gh and "stolen_external_repo" in (gt.get("injected_flaws") or []):
            if ext_gh == "tiangolo":
                add_issue("EXTRACTOR_STOLEN_REPO_HIJACK", "MEDIUM", "Extractor inferred github_username='tiangolo' from project repo URL")

        # Rubric 5: Skills Recall & Forbidden/Negated Skills
        ext_skills_low = {s.lower() for s in ext.get("skills", [])}
        for forb in gt.get("forbidden_skills") or []:
            if forb.lower() in ext_skills_low:
                add_issue("FORBIDDEN_OR_NEGATED_SKILL_LEAKED", "HIGH", f"Extracted forbidden/negated skill '{forb}' -> {ext['skills']}")
        gt_skills = gt.get("skills", [])
        if gt_skills:
            hits = sum(1 for s in gt_skills if s.lower() in ext_skills_low)
            recall = hits / len(gt_skills)
            if recall < 0.65:
                missing = [s for s in gt_skills if s.lower() not in ext_skills_low]
                add_issue("LOW_SKILL_RECALL", "MEDIUM", f"Skill recall {recall:.0%} ({hits}/{len(gt_skills)}); missed {missing}")

        # Rubric 6: Experience & YOE Extraction
        min_yoe = float(gt.get("expected_min_yoe", 0.0))
        got_yoe = float(ext.get("total_years_experience", 0.0))
        if min_yoe >= 1.0 and got_yoe < min_yoe * 0.5:
            add_issue("YOE_UNDEREXTRACTED", "HIGH", f"Expected >= {min_yoe} YOE, got {got_yoe} (exp_count={ext['experience_count']})")

        # Rubric 7: Publications & DOI Extraction
        if gt.get("publications"):
            got_pubs = ext.get("publications") or []
            if not got_pubs:
                add_issue("PUBLICATION_MISSED", "HIGH", f"Missed real OpenAlex publication '{gt['publications'][0]['title'][:50]}'")
            else:
                gt_doi = gt["publications"][0]["doi"].lower()
                got_dois = " ".join((p.get("doi", "") + " " + p.get("url", "")).lower() for p in got_pubs)
                if gt_doi not in got_dois:
                    add_issue("PUBLICATION_DOI_MISSED", "MEDIUM", f"Extracted pub but missed DOI '{gt_doi}'")

        # Rubric 8: Job Matcher Sanity (traps must NOT rank #1 for inappropriate candidates)
        matches = res.get("top_matches") or []
        if matches:
            top1 = matches[0]
            ext_yoe = float(ext.get("total_years_experience", 0.0))
            if top1["job_id"] == "trap-em" and ext_yoe < 5.0:
                add_issue("MATCHER_TRAP_RANKED_FIRST", "HIGH", f"Engineering Manager ranked #1 for {ext_yoe} YOE candidate at {top1['final_score']:.2f}")
            elif top1["job_id"] in ("trap-rec", "trap-vp", "trap-nurse", "trap-us"):
                add_issue("MATCHER_TRAP_RANKED_FIRST", "HIGH", f"Trap job '{top1['title']}' ranked #1 at {top1['final_score']:.2f}")
            for m in matches:
                if m["job_id"] == "trap-rec" and m["final_score"] >= 0.65:
                    add_issue("MATCHER_RECRUITER_INFLATION", "HIGH", f"Recruiter trap scored {m['final_score']:.2f}")
                if m["job_id"] == "trap-nurse" and m["final_score"] >= 0.35:
                    add_issue("MATCHER_NURSE_INFLATION", "HIGH", f"Nurse trap scored {m['final_score']:.2f}")

        # Rubric 9: Skill-DAG Monotonicity & Budget
        dag = res.get("skill_dag")
        if dag:
            if dag["total_weeks_used"] > dag["budget_weeks"] + 1e-6:
                add_issue("SKILL_DAG_OVER_BUDGET", "HIGH", f"Used {dag['total_weeks_used']}w > budget {dag['budget_weeks']}w")
            for st in dag.get("steps", []):
                if st["marginal_jobs_unlocked"] < 0 or st["marginal_top20_gain_pct"] < -0.05:
                    add_issue("SKILL_DAG_NEGATIVE_STEP", "HIGH", f"Negative marginal step {st}")

        if not resume_issues:
            passed_resumes += 1

    pass_rate = round((passed_resumes / total) * 100.0, 1) if total else 0.0
    verdict = {
        "round": round_num,
        "total_resumes": total,
        "clean_pass_count": passed_resumes,
        "clean_pass_rate_pct": pass_rate,
        "total_defects": len(defects),
        "defect_summary": dict(defect_counts.most_common()),
        "examples_by_code": dict(examples_by_code),
    }
    out_path = RUNS_DIR / f"judge_round_{round_num}.json"
    out_path.write_text(json.dumps(verdict, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[Judge] Round {round_num}: {passed_resumes}/{total} ({pass_rate}%) passed all rubrics | defect_summary={dict(defect_counts.most_common())}")
    return verdict

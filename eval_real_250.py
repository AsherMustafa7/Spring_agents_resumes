r"""
Stage 1 Evaluation: Run ALL 250 harvested real-world tech resumes through the EXACT
production Python ML/Forensic pipeline (pdf_forensics + pdf_processor + extractor)
and audit:
  1. Crash / parse failure rate on wild real-world PDFs (LaTeX, Overleaf, Canva, Word, etc.)
  2. PDF Forensic X-Ray FALSE POSITIVE rate on genuine honest real-world PDFs!
  3. Extraction recall: GitHub username, Papers/DOIs, Certs, LeetCode, Candidate Name, Skills
  4. Exact failure examples so we can spot real bugs immediately!
"""

from __future__ import annotations

import json
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, r"D:\ProductionByAsher\ResumeValidatorConsolidated\ml-service")

from app.extractor import extract_resume_profile
from app.pdf_processor import extract_pdf_document, validate_pdf_bytes
from app.pro.pdf_forensics import analyze_pdf_forensics

MANIFEST_PATH = Path(r"D:\Spring_agents_resumes\real_dataset_resumes\manifest.json")
OUT_REPORT = Path(r"D:\Spring_agents_resumes\runs\real_250_ml_eval.json")


def main():
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    resumes = manifest["resumes"]
    t0 = time.time()

    results = []
    crashes = []
    xray_flags = Counter()
    xray_nonclean = []
    gh_expected = gh_found = 0
    paper_expected = paper_found = 0
    cert_expected = cert_found = 0
    lc_expected = lc_found = 0
    empty_names = []
    low_skills = []

    for idx, item in enumerate(resumes, 1):
        p = Path(item["pdf_path"])
        raw_bytes = p.read_bytes()
        rec = {
            "id": item["id"],
            "source": item["source"],
            "repo": item.get("repo", ""),
            "pdf_path": str(p),
            "expected_gh": item.get("github_users", []),
            "expected_papers": item.get("paper_urls", []),
            "expected_certs": item.get("cert_urls", []),
            "expected_lc": item.get("leetcode_users", []),
        }
        try:
            validate_pdf_bytes(raw_bytes)
            fx = analyze_pdf_forensics(raw_bytes)
            doc = extract_pdf_document(raw_bytes, decode_qr=False)
            prof = extract_resume_profile(
                doc["raw_text"],
                doc["urls"],
                doc["qr_urls"],
                doc["page_count"],
                doc["line_links"],
                doc["name_hint"],
            )
            pi = prof.get("personal_info") or {}
            name = (pi.get("full_name") or "").strip()
            ext_gh = (pi.get("github_username") or "").strip()
            ext_urls = prof.get("urls") or []
            ext_pubs = prof.get("publications") or []
            ext_certs = prof.get("certifications") or []
            ext_skills = prof.get("skills") or []

            rec.update({
                "ok": True,
                "xray_score": fx["integrity_score"],
                "xray_risk": fx["tamper_risk"],
                "xray_clean": fx["clean"],
                "xray_findings": [f["type"] for f in fx.get("findings", [])],
                "xray_details": [f.get("detail", "")[:140] for f in fx.get("findings", [])],
                "candidate_name": name,
                "extracted_gh": ext_gh,
                "extracted_urls_count": len(ext_urls),
                "extracted_pubs_count": len(ext_pubs),
                "extracted_certs_count": len(ext_certs),
                "extracted_skills_count": len(ext_skills),
                "extracted_skills_sample": ext_skills[:10],
                "has_lc_url": any("leetcode.com/" in u.lower() for u in ext_urls),
            })

            if not fx["clean"]:
                for ft in rec["xray_findings"]:
                    xray_flags[ft] += 1
                xray_nonclean.append({
                    "id": item["id"],
                    "source": item["source"],
                    "score": fx["integrity_score"],
                    "risk": fx["tamper_risk"],
                    "findings": rec["xray_findings"],
                    "details": rec["xray_details"],
                })

            if item.get("github_users"):
                gh_expected += 1
                if ext_gh or any("github.com/" in u.lower() for u in ext_urls):
                    gh_found += 1
            if item.get("paper_urls"):
                paper_expected += 1
                if ext_pubs or any(k in " ".join(ext_urls).lower() for k in ("doi.org", "arxiv.org", "ieee.org", "acm.org", "openreview", "scholar.google")):
                    paper_found += 1
            if item.get("cert_urls"):
                cert_expected += 1
                if ext_certs or any(k in " ".join(ext_urls).lower() for k in ("coursera.org", "credly.com", "nptel", "udemy.com", "learn.microsoft")):
                    cert_found += 1
            if item.get("leetcode_users"):
                lc_expected += 1
                if rec["has_lc_url"]:
                    lc_found += 1

            if not name or name.lower() in ("unknown", "candidate", "resume", "curriculum vitae"):
                empty_names.append({"id": item["id"], "source": item["source"], "name": name})
            if len(ext_skills) < 3:
                low_skills.append({"id": item["id"], "source": item["source"], "skills": ext_skills, "expected_tech": item.get("tech_hits", [])})

        except Exception as ex:
            rec["ok"] = False
            rec["error"] = f"{type(ex).__name__}: {ex}"
            crashes.append({"id": item["id"], "source": item["source"], "error": rec["error"]})

        results.append(rec)
        if idx % 50 == 0 or idx == len(resumes):
            print(f"[{idx}/{len(resumes)}] elapsed={time.time()-t0:.1f}s crashes={len(crashes)} xray_nonclean={len(xray_nonclean)}")

    summary = {
        "total": len(resumes),
        "elapsed_sec": round(time.time() - t0, 1),
        "parsed_ok": len(resumes) - len(crashes),
        "crashes": len(crashes),
        "xray_clean_count": sum(1 for r in results if r.get("ok") and r.get("xray_clean")),
        "xray_flagged_count": len(xray_nonclean),
        "xray_finding_types": dict(xray_flags),
        "gh_recall": f"{gh_found}/{gh_expected} ({100*gh_found/max(1,gh_expected):.1f}%)",
        "gh_username_extracted": sum(1 for r in results if r.get("extracted_gh")),
        "paper_recall": f"{paper_found}/{paper_expected} ({100*paper_found/max(1,paper_expected):.1f}%)",
        "cert_recall": f"{cert_found}/{cert_expected} ({100*cert_found/max(1,cert_expected):.1f}%)",
        "lc_recall": f"{lc_found}/{lc_expected} ({100*lc_found/max(1,lc_expected):.1f}%)",
        "empty_or_generic_names": len(empty_names),
        "low_skills_lt3": len(low_skills),
        "avg_skills_extracted": round(sum(r.get("extracted_skills_count", 0) for r in results if r.get("ok")) / max(1, len(resumes) - len(crashes)), 1),
    }

    OUT_REPORT.write_text(
        json.dumps({
            "summary": summary,
            "crashes": crashes[:20],
            "xray_nonclean_samples": xray_nonclean[:25],
            "empty_names_samples": empty_names[:15],
            "low_skills_samples": low_skills[:15],
            "results": results,
        }, indent=2),
        encoding="utf-8",
    )
    print("\n=== REAL 250 ML/FORENSIC EVALUATION SUMMARY ===")
    print(json.dumps(summary, indent=2))
    if xray_nonclean:
        print("\n=== X-RAY FLAGGED REAL PDFs (FIRST 12) ===")
        for x in xray_nonclean[:12]:
            print(f"  {x['id']:26s} | score={x['score']:3d} | {x['risk']:8s} | {x['findings']} | {x['details'][:1]}")


if __name__ == "__main__":
    main()

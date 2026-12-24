r"""
Harvest 200-260 REAL-WORLD tech resumes with REAL verifiable links:
  Source A (200 PDFs): Genuine, modern public developer & academic resume PDFs from GitHub
            repositories (LaTeX resumes, academic CVs, github.io portfolios), filtered to
            1-5 pages, tech content, and at least one real verifiable link
            (GitHub, LeetCode, arXiv/DOI/IEEE/ACM paper, or Credly/Coursera/NPTEL cert).
  Source B (60 PDFs): Live-GitHub-verified tech resumes from florex/resume_corpus
            (verified HTTP 200 on github.com/<user> to exclude dead 2018 accounts).

Saves cleanly into D:\Spring_agents_resumes\real_dataset_resumes\ with manifest.json.
"""

from __future__ import annotations

import concurrent.futures
import json
import re
import subprocess
import time
import urllib.parse
import zipfile
from pathlib import Path
from typing import Any

import fitz
import httpx
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
from xml.sax.saxutils import escape

OUT_DIR = Path(r"D:\Spring_agents_resumes\real_dataset_resumes")
GH_PDF_DIR = OUT_DIR / "github_real_pdfs"
FLOREX_PDF_DIR = OUT_DIR / "florex_verified_pdfs"
MANIFEST_PATH = OUT_DIR / "manifest.json"

TARGET_GH_PDFS = 200
TARGET_FLOREX = 60

TECH_RE = re.compile(
    r"\b(python|java|javascript|typescript|c\+\+|react|node\.js|docker|kubernetes|"
    r"machine learning|deep learning|software engineer|computer science|developer|"
    r"sql|postgresql|mongodb|aws|git|linux|fastapi|spring|pytorch|tensorflow|golang|rust)\b",
    re.I,
)
GH_USER_RE = re.compile(
    r"(?:https?://(?:www\.)?)?github\.com/([A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?)(?:/([A-Za-z0-9_.-]+))?",
    re.I,
)
GH_RESERVED = {
    "features", "topics", "explore", "marketplace", "pricing", "about", "login",
    "join", "orgs", "settings", "issues", "pulls", "notifications", "sponsors",
    "collections", "events", "trending", "apps", "enterprise", "security", "site",
    "sponsors", "new", "search", "stars", "gist",
}
LC_RE = re.compile(r"(?:https?://(?:www\.)?)?leetcode\.com/(?:u/)?([A-Za-z0-9_-]+)", re.I)
LC_RESERVED = {"problems", "contest", "discuss", "explore", "studyplan", "submissions", "accounts", "tag", "u"}
PAPER_RE = re.compile(
    r"(?:https?://(?:dx\.)?doi\.org/10\.\d{4,9}/[^\s\"'<>)]+|"
    r"https?://arxiv\.org/(?:abs|pdf)/\d{4}\.\d{4,5}(?:v\d+)?|"
    r"https?://(?:ieeexplore\.ieee\.org|dl\.acm\.org|aclanthology\.org|openreview\.net|proceedings\.neurips\.cc|scholar\.google\.com)[^\s\"'<>)]*)",
    re.I,
)
CERT_RE = re.compile(
    r"https?://(?:www\.)?(?:coursera\.org/account/accomplishments/[^\s\"'<>)]+|"
    r"credly\.com/badges/[^\s\"'<>)]+|"
    r"archive\.nptel\.ac\.in/[^\s\"'<>)]+|"
    r"learn\.microsoft\.com/[^\s\"'<>)]+|"
    r"udemy\.com/certificate/[^\s\"'<>)]+)",
    re.I,
)
PORTFOLIO_RE = re.compile(
    r"https?://[A-Za-z0-9_.-]+\.(?:vercel\.app|netlify\.app|onrender\.com|github\.io|herokuapp\.com|pages\.dev)(?:/[^\s\"'<>)]*)?",
    re.I,
)


def extract_links_and_tech(pdf_bytes: bytes) -> dict[str, Any] | None:
    if not pdf_bytes.startswith(b"%PDF"):
        return None
    try:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    except Exception:
        return None
    pages = len(doc)
    if pages < 1 or pages > 5:
        doc.close()
        return None
    texts = []
    annot_urls = []
    for p in doc:
        texts.append(p.get_text("text") or "")
        for ln in p.get_links():
            uri = ln.get("uri")
            if uri and isinstance(uri, str) and uri.startswith(("http://", "https://")):
                annot_urls.append(uri.strip())
    doc.close()

    full_text = "\n".join(texts).strip()
    if len(full_text) < 250:
        return None
    tech_hits = sorted({m.group(1).lower() for m in TECH_RE.finditer(full_text)})
    if len(tech_hits) < 2:
        return None

    blob = full_text + "\n" + "\n".join(annot_urls)
    gh_users = []
    gh_urls = []
    for m in GH_USER_RE.finditer(blob):
        u = m.group(1)
        if u.lower() not in GH_RESERVED:
            if u not in gh_users:
                gh_users.append(u)
            raw_u = m.group(0).rstrip(".,);")
            if not raw_u.lower().startswith("http"):
                raw_u = "https://" + raw_u
            gh_urls.append(raw_u)

    lc_users = []
    for m in LC_RE.finditer(blob):
        u = m.group(1)
        if u.lower() not in LC_RESERVED and u not in lc_users:
            lc_users.append(u)

    papers = sorted({m.group(0).rstrip(".,);") for m in PAPER_RE.finditer(blob)})
    certs = sorted({m.group(0).rstrip(".,);") for m in CERT_RE.finditer(blob)})
    portfolios = sorted({m.group(0).rstrip(".,);") for m in PORTFOLIO_RE.finditer(blob)})

    if not (gh_users or lc_users or papers or certs):
        return None

    return {
        "pages": pages,
        "text_chars": len(full_text),
        "tech_hits": tech_hits[:12],
        "annot_url_count": len(annot_urls),
        "github_users": gh_users[:5],
        "github_urls": sorted(set(gh_urls))[:8],
        "leetcode_users": lc_users[:3],
        "paper_urls": papers[:8],
        "cert_urls": certs[:8],
        "portfolio_urls": portfolios[:5],
    }


def pick_best_pdf_path(tree: list[dict[str, Any]]) -> str | None:
    pdfs = []
    for x in tree:
        if x.get("type") != "blob":
            continue
        p = x.get("path", "")
        sz = x.get("size", 0)
        if not p.lower().endswith(".pdf") or not (5000 <= sz <= 1_500_000):
            continue
        low = p.lower()
        # Skip template/example/cover-letter PDFs
        if any(bad in low for bad in ("template", "example", "sample", "cover", "letter", "invoice", "cheat", "book", "slides")):
            continue
        score = 0
        if "resume" in low or "cv" in low or "vitae" in low:
            score += 10
        if "/" not in p:
            score += 3
        pdfs.append((score, sz, p))
    if not pdfs:
        return None
    pdfs.sort(key=lambda t: (-t[0], t[1]))
    return pdfs[0][2]


def harvest_github_pdfs() -> list[dict[str, Any]]:
    GH_PDF_DIR.mkdir(parents=True, exist_ok=True)
    token = subprocess.check_output(["gh", "auth", "token"], text=True).strip()
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}

    queries = [
        "in:name resume language:TeX fork:false",
        "in:name cv language:TeX fork:false",
        "in:name curriculum-vitae language:TeX fork:false",
        "github.io resume in:description fork:false",
        "in:name resume-latex fork:false",
        "in:name academic-cv fork:false",
    ]

    repos: list[dict[str, Any]] = []
    seen_owners: set[str] = set()

    with httpx.Client(headers=headers, timeout=20, follow_redirects=True) as client:
        for q in queries:
            for page in (1, 2):
                if len(repos) >= 460:
                    break
                try:
                    r = client.get(
                        "https://api.github.com/search/repositories",
                        params={"q": q, "sort": "updated", "per_page": 100, "page": page},
                    )
                    if r.status_code != 200:
                        print(f"[GH] Search HTTP {r.status_code} on '{q}' p{page}")
                        break
                    items = r.json().get("items", [])
                    if not items:
                        break
                    for it in items:
                        owner = (it.get("owner") or {}).get("login", "")
                        if not owner or owner.lower() in seen_owners or it.get("fork"):
                            continue
                        seen_owners.add(owner.lower())
                        repos.append({
                            "owner": owner,
                            "full_name": it["full_name"],
                            "default_branch": it.get("default_branch") or "main",
                            "pushed_at": it.get("pushed_at", ""),
                        })
                    time.sleep(0.5)
                except Exception as ex:
                    print(f"[GH] Query err {q} p{page}: {ex}")
                    break

    print(f"[GH] Collected {len(repos)} unique-owner real resume/CV repos; inspecting trees & downloading PDFs...")

    def inspect_repo(repo: dict[str, Any]) -> dict[str, Any] | None:
        fn = repo["full_name"]
        br = repo["default_branch"]
        try:
            tr = httpx.get(
                f"https://api.github.com/repos/{fn}/git/trees/{br}?recursive=1",
                headers=headers,
                timeout=15,
            )
            if tr.status_code != 200:
                return None
            pdf_path = pick_best_pdf_path(tr.json().get("tree", []))
            if not pdf_path:
                return None
            quoted = urllib.parse.quote(pdf_path, safe="/")
            raw_url = f"https://raw.githubusercontent.com/{fn}/{br}/{quoted}"
            resp = httpx.get(raw_url, follow_redirects=True, timeout=15)
            if resp.status_code != 200 or not resp.content.startswith(b"%PDF"):
                return None
            meta = extract_links_and_tech(resp.content)
            if not meta:
                return None
            safe_owner = re.sub(r"[^A-Za-z0-9_-]", "_", repo["owner"])[:30]
            out_path = GH_PDF_DIR / f"gh_{safe_owner}.pdf"
            out_path.write_bytes(resp.content)
            return {
                "id": f"gh_{safe_owner}",
                "source": "github_real_pdf",
                "repo": fn,
                "repo_path": pdf_path,
                "pushed_at": repo["pushed_at"],
                "raw_url": raw_url,
                "pdf_path": str(out_path),
                "size_bytes": len(resp.content),
                **meta,
            }
        except Exception:
            return None

    accepted: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=14) as pool:
        futs = [pool.submit(inspect_repo, r) for r in repos]
        for fut in concurrent.futures.as_completed(futs):
            res = fut.result()
            if res:
                accepted.append(res)
                if len(accepted) % 25 == 0:
                    print(f"[GH] Accepted {len(accepted)} / {TARGET_GH_PDFS} real tech PDFs...")
                if len(accepted) >= TARGET_GH_PDFS:
                    for f in futs:
                        f.cancel()
                    break

    accepted = accepted[:TARGET_GH_PDFS]
    print(f"[GH] Finished: {len(accepted)} genuine original tech resume PDFs saved.")
    return accepted


def render_text_resume_pdf(text: str, out_path: Path, title: str) -> None:
    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=title,
    )
    styles = getSampleStyleSheet()
    body = ParagraphStyle("Body", parent=styles["BodyText"], fontSize=8.5, leading=11.5)
    # Strip control characters that break ReportLab XML parser
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", text)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()[:5500]

    # Break into safe <=420 char paragraphs so no single Flowable can ever exceed A4 page height
    words = cleaned.split(" ")
    story = []
    buf = []
    buf_len = 0
    for w in words:
        if buf_len + len(w) + 1 > 420 and buf:
            story.append(Paragraph(escape(" ".join(buf)), body))
            story.append(Spacer(1, 2 * mm))
            buf = [w]
            buf_len = len(w)
        else:
            buf.append(w)
            buf_len += len(w) + 1
    if buf:
        story.append(Paragraph(escape(" ".join(buf)), body))
    doc.build(story)


def harvest_florex_verified() -> list[dict[str, Any]]:
    FLOREX_PDF_DIR.mkdir(parents=True, exist_ok=True)
    cache_zip = OUT_DIR / "_florex_resume_samples.zip"
    if not cache_zip.exists():
        print("[FLOREX] Downloading resume_samples.zip...")
        r = httpx.get(
            "https://raw.githubusercontent.com/florex/resume_corpus/master/resume_samples.zip",
            follow_redirects=True,
            timeout=60,
        )
        r.raise_for_status()
        cache_zip.write_bytes(r.content)

    zf = zipfile.ZipFile(cache_zip)
    raw = zf.read(zf.namelist()[0]).decode("utf-8", errors="ignore")
    lines = raw.splitlines()

    tech_with_gh = []
    seen_gh = set()
    for line in lines:
        parts = line.split(":::", 2)
        if len(parts) < 3:
            continue
        rid, occs, body = parts[0].strip(), parts[1].strip(), parts[2].strip()
        if len(body) < 400:
            continue
        m = GH_USER_RE.search(body)
        if not m:
            continue
        gh_user = m.group(1)
        if gh_user.lower() in GH_RESERVED or gh_user.lower() in seen_gh:
            continue
        tech_hits = sorted({tm.group(1).lower() for tm in TECH_RE.finditer(body)})
        if len(tech_hits) < 3:
            continue
        seen_gh.add(gh_user.lower())
        tech_with_gh.append((rid, occs, body, gh_user, tech_hits))

    print(f"[FLOREX] Found {len(tech_with_gh)} unique-GitHub tech resumes; verifying live GitHub accounts...")

    def verify_and_render(item):
        rid, occs, body, gh_user, tech_hits = item
        try:
            r = httpx.head(f"https://github.com/{gh_user}", follow_redirects=True, timeout=8)
            if r.status_code != 200:
                return None
            safe_u = re.sub(r"[^A-Za-z0-9_-]", "_", gh_user)[:24]
            out_path = FLOREX_PDF_DIR / f"florex_{rid}_{safe_u}.pdf"
            render_text_resume_pdf(body, out_path, f"Florex Resume {rid}")
            papers = sorted({pm.group(0).rstrip(".,);") for pm in PAPER_RE.finditer(body)})
            certs = sorted({cm.group(0).rstrip(".,);") for cm in CERT_RE.finditer(body)})
            return {
                "id": f"florex_{rid}",
                "source": "florex_resume_corpus",
                "occupations": occs,
                "pdf_path": str(out_path),
                "size_bytes": out_path.stat().st_size,
                "pages": 1,
                "text_chars": len(body),
                "tech_hits": tech_hits[:12],
                "github_users": [gh_user],
                "github_urls": [f"https://github.com/{gh_user}"],
                "leetcode_users": [],
                "paper_urls": papers[:5],
                "cert_urls": certs[:5],
                "portfolio_urls": [],
            }
        except Exception as ex:
            print(f"[FLOREX] Err {rid}/{gh_user}: {ex}")
            return None

    accepted = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
        futs = [pool.submit(verify_and_render, x) for x in tech_with_gh[:180]]
        for fut in concurrent.futures.as_completed(futs):
            res = fut.result()
            if res:
                accepted.append(res)
                if len(accepted) >= TARGET_FLOREX:
                    for f in futs:
                        f.cancel()
                    break

    accepted = accepted[:TARGET_FLOREX]
    print(f"[FLOREX] Finished: {len(accepted)} live-GitHub-verified florex resumes rendered to PDF.")
    return accepted


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    gh_res = harvest_github_pdfs()
    florex_res = harvest_florex_verified()
    all_items = gh_res + florex_res

    summary = {
        "total": len(all_items),
        "github_real_pdfs": len(gh_res),
        "florex_verified_pdfs": len(florex_res),
        "with_github": sum(1 for x in all_items if x["github_users"]),
        "with_leetcode": sum(1 for x in all_items if x["leetcode_users"]),
        "with_papers": sum(1 for x in all_items if x["paper_urls"]),
        "with_certs": sum(1 for x in all_items if x["cert_urls"]),
        "with_portfolios": sum(1 for x in all_items if x["portfolio_urls"]),
    }
    MANIFEST_PATH.write_text(
        json.dumps({"summary": summary, "resumes": all_items}, indent=2),
        encoding="utf-8",
    )
    print("\n=== HARVEST SUMMARY ===")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

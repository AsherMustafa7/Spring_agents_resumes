"""
Agent 01 — Real-World Profile Scout.

Harvests REAL public researchers (OpenAlex CS/ML/Systems papers with real DOIs),
REAL public GitHub developers & repositories (languages, descriptions, deployed URLs),
and REAL public LeetCode profiles (live GraphQL solved counts & submissionCalendar),
then assembles a diverse 100-profile Ground-Truth Corpus across 5 realistic test groups:
  - Group A (30): Real OpenAlex Researcher + Real Matched GitHub (mixed LeetCode)
  - Group B (25): Real GitHub Developer + Real LeetCode Profile (no paper)
  - Group C (15): Partial-Link Profiles (Paper-only OR GitHub-only OR Text-only)
  - Group D (15): Adversarial / Cheater Profiles (known ground-truth fraud vectors)
  - Group E (15): Format & Edge-Case Torture Profiles (Unicode, 2-col, ISO dates, tricky titles/prose)
"""

from __future__ import annotations

import json
import random
import re
import time
from typing import Any
import httpx

from agents.config import CORPUS_DIR, load_github_token

OPENALEX_MAILTO = "resumevalidator-qa@users.noreply.github.com"

# Real public LeetCode handles known to exist (used alongside dynamically discovered ones)
SEED_LEETCODE_HANDLES = [
    "neal_wu", "lee215", "votrubac", "StefanPochmann", "awice",
    "uwi", "tourist", "errichto", "tmwilliamlin168", "benq",
    "cuiaoxiang", "huahua", "rock", "ye15", "lzl124631x",
    "DBabichev", "archit91", "cenkay", "hiepit", "kcsquared",
    "SaveVMK", "wddd", "xiaowuc1", "zscoder", "ksun48",
    "SecondThread", "ecnerwala", "scott_wu", "jonathanirvings", "geothermal",
]

GITHUB_TECH_QUERIES = [
    "language:python stars:10..400 pushed:>2025-01-01",
    "language:java topic:spring-boot stars:5..300 pushed:>2025-01-01",
    "language:typescript topic:react stars:10..300 pushed:>2025-01-01",
    "language:go topic:kubernetes stars:10..300 pushed:>2025-01-01",
    "language:python topic:machine-learning stars:15..400 pushed:>2025-01-01",
    "language:rust stars:10..300 pushed:>2025-01-01",
]

OPENALEX_QUERIES = [
    "large language models software engineering",
    "distributed systems kubernetes microservices",
    "deep learning computer vision transformer",
    "graph neural networks recommendation",
    "compiler optimization static analysis rust",
    "database query optimization postgresql",
]

LANG_TO_SKILL = {
    "Python": "Python",
    "Java": "Java",
    "JavaScript": "JavaScript",
    "TypeScript": "TypeScript",
    "Go": "Go",
    "Rust": "Rust",
    "C++": "C++",
    "C": "C",
    "C#": "C#",
    "Kotlin": "Kotlin",
    "Swift": "Swift",
    "R": "R",
    "HTML": "HTML",
    "CSS": "CSS",
    "Shell": "Linux",
    "Dockerfile": "Docker",
    "HCL": "Terraform",
}

TOPIC_TO_SKILL = {
    "react": "React",
    "nextjs": "Next.js",
    "fastapi": "FastAPI",
    "django": "Django",
    "flask": "Flask",
    "spring-boot": "Spring Boot",
    "docker": "Docker",
    "kubernetes": "Kubernetes",
    "pytorch": "PyTorch",
    "tensorflow": "TensorFlow",
    "machine-learning": "Machine Learning",
    "deep-learning": "Deep Learning",
    "nlp": "NLP",
    "llm": "LLMs",
    "langchain": "LangChain",
    "postgresql": "PostgreSQL",
    "mongodb": "MongoDB",
    "redis": "Redis",
    "graphql": "GraphQL",
    "aws": "AWS",
    "terraform": "Terraform",
    "kafka": "Apache Kafka",
    "spark": "Apache Spark",
    "airflow": "Apache Airflow",
    "android": "Android",
    "nodejs": "Node.js",
}


def _gh_headers(token: str) -> dict[str, str]:
    h = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "SpringAgentsResumes-QA-Scout/1.0",
    }
    if token:
        h["Authorization"] = f"Bearer {token}"
    return h


def _harvest_openalex_papers(client: httpx.Client, target: int = 55) -> list[dict[str, Any]]:
    papers: list[dict[str, Any]] = []
    seen_dois: set[str] = set()
    for q in OPENALEX_QUERIES:
        if len(papers) >= target:
            break
        try:
            url = (
                "https://api.openalex.org/works"
                f"?search={httpx.QueryParams({'s': q})['s']}"
                "&filter=from_publication_date:2022-01-01,has_doi:true"
                "&per-page=15"
                f"&mailto={OPENALEX_MAILTO}"
            )
            r = client.get(url, timeout=12.0)
            if r.status_code != 200:
                continue
            for w in r.json().get("results", []):
                doi = (w.get("doi") or "").strip()
                title = (w.get("title") or "").strip()
                authorships = w.get("authorships") or []
                if not doi or not title or len(title) < 20 or not authorships:
                    continue
                if doi in seen_dois:
                    continue
                first_author = authorships[0].get("author", {}).get("display_name", "").strip()
                if not first_author or len(first_author.split()) < 2:
                    continue
                insts = authorships[0].get("institutions") or []
                inst_name = insts[0].get("display_name", "") if insts else ""
                venue = (w.get("primary_location") or {}).get("source", {})
                venue_name = (venue or {}).get("display_name", "") if isinstance(venue, dict) else ""
                year = w.get("publication_year") or 2024
                seen_dois.add(doi)
                papers.append({
                    "title": re.sub(r"\s+", " ", title),
                    "doi": doi.replace("https://doi.org/", ""),
                    "url": doi if doi.startswith("http") else f"https://doi.org/{doi}",
                    "author_name": first_author,
                    "institution": inst_name or "State University of Technology",
                    "venue": venue_name or "IEEE / ACM Conference",
                    "year": year,
                })
                if len(papers) >= target:
                    break
        except Exception:
            continue
    return papers


def _search_github_user_for_name(client: httpx.Client, token: str, full_name: str) -> dict[str, Any] | None:
    """Attempts to find a real public GitHub profile matching a real OpenAlex paper author."""
    try:
        r = client.get(
            "https://api.github.com/search/users",
            params={"q": f'"{full_name}" in:fullname type:user repos:>2', "per_page": 3},
            headers=_gh_headers(token),
            timeout=10.0,
        )
        if r.status_code != 200:
            return None
        items = r.json().get("items") or []
        if not items:
            return None
        login = items[0].get("login", "")
        if not login:
            return None
        return _fetch_github_developer_bundle(client, token, login)
    except Exception:
        return None


def _fetch_github_developer_bundle(client: httpx.Client, token: str, login: str) -> dict[str, Any] | None:
    try:
        ur = client.get(f"https://api.github.com/users/{login}", headers=_gh_headers(token), timeout=10.0)
        if ur.status_code != 200:
            return None
        u = ur.json()
        rr = client.get(
            f"https://api.github.com/users/{login}/repos",
            params={"sort": "updated", "per_page": 6, "type": "owner"},
            headers=_gh_headers(token),
            timeout=10.0,
        )
        repos_raw = rr.json() if rr.status_code == 200 and isinstance(rr.json(), list) else []
        repos = []
        skills: list[str] = []
        seen_s: set[str] = set()
        deployed_url = ""
        for rp in repos_raw:
            if rp.get("fork"):
                continue
            rname = rp.get("name") or ""
            rurl = rp.get("html_url") or ""
            rdesc = (rp.get("description") or "").strip()
            lang = rp.get("language") or ""
            topics = rp.get("topics") or []
            hp = (rp.get("homepage") or "").strip()
            if hp.startswith(("http://", "https://")) and not deployed_url:
                deployed_url = hp
            if lang in LANG_TO_SKILL and LANG_TO_SKILL[lang] not in seen_s:
                seen_s.add(LANG_TO_SKILL[lang])
                skills.append(LANG_TO_SKILL[lang])
            for t in topics:
                sk = TOPIC_TO_SKILL.get(str(t).lower())
                if sk and sk not in seen_s:
                    seen_s.add(sk)
                    skills.append(sk)
            repos.append({
                "name": rname,
                "url": rurl,
                "description": rdesc[:160] or f"Implemented {rname} using {lang or 'Python'} with modular architecture.",
                "language": lang,
                "stars": rp.get("stargazers_count", 0),
                "topics": topics[:5],
            })
            if len(repos) >= 3:
                break

        blog = (u.get("blog") or "").strip()
        if not deployed_url and blog.startswith(("http://", "https://")):
            deployed_url = blog

        if "Git" not in seen_s:
            skills.append("Git")
        return {
            "github_username": login,
            "display_name": (u.get("name") or "").strip() or login,
            "location": (u.get("location") or "").strip() or "Bengaluru, India",
            "bio": (u.get("bio") or "").strip(),
            "company": (u.get("company") or "").strip().lstrip("@"),
            "public_repos": u.get("public_repos", len(repos)),
            "repos": repos,
            "skills": skills[:12] or ["Python", "Git"],
            "deployed_url": deployed_url,
        }
    except Exception:
        return None


def _harvest_github_developers(client: httpx.Client, token: str, target: int = 55) -> list[dict[str, Any]]:
    devs: list[dict[str, Any]] = []
    seen_logins: set[str] = set()
    for q in GITHUB_TECH_QUERIES:
        if len(devs) >= target:
            break
        try:
            r = client.get(
                "https://api.github.com/search/repositories",
                params={"q": q, "sort": "updated", "per_page": 18},
                headers=_gh_headers(token),
                timeout=12.0,
            )
            if r.status_code != 200:
                continue
            for item in r.json().get("items", []):
                owner = item.get("owner") or {}
                if owner.get("type") != "User":
                    continue
                login = owner.get("login", "")
                if not login or login.lower() in seen_logins:
                    continue
                seen_logins.add(login.lower())
                bundle = _fetch_github_developer_bundle(client, token, login)
                if bundle and bundle["repos"]:
                    devs.append(bundle)
                if len(devs) >= target:
                    break
        except Exception:
            continue
    return devs


def _probe_leetcode_handles(client: httpx.Client, handles: list[str], limit: int = 25) -> list[dict[str, Any]]:
    """Queries live LeetCode GraphQL API to verify real solved counts for test corpus grounding."""
    query = """
    query getUserProfile($username: String!) {
      matchedUser(username: $username) {
        username
        submitStatsGlobal { acSubmissionNum { difficulty count } }
      }
    }
    """
    verified: list[dict[str, Any]] = []
    for h in handles:
        if len(verified) >= limit:
            break
        try:
            r = client.post(
                "https://leetcode.com/graphql",
                json={"query": query, "variables": {"username": h}},
                headers={"Referer": "https://leetcode.com", "User-Agent": "SpringAgentsResumes-QA/1.0"},
                timeout=8.0,
            )
            if r.status_code != 200:
                continue
            mu = (r.json().get("data") or {}).get("matchedUser")
            if not mu:
                continue
            ac = (mu.get("submitStatsGlobal") or {}).get("acSubmissionNum") or []
            solved = 0
            for entry in ac:
                if entry.get("difficulty") == "All":
                    solved = int(entry.get("count") or 0)
            if solved > 0:
                verified.append({"username": h, "solved": solved, "url": f"https://leetcode.com/u/{h}/"})
        except Exception:
            continue
    return verified


def _make_email(name: str, idx: int) -> str:
    slug = re.sub(r"[^a-z0-9]+", ".", name.lower()).strip(".") or f"candidate{idx}"
    return f"{slug[:24]}.{idx}@example-qa.dev"


def build_100_profile_corpus(target_count: int = 100, seed: int = 42) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    token = load_github_token()
    print(f"[Scout] Starting real-world harvest (target={target_count}, github_auth={'YES' if token else 'NO'})...")

    with httpx.Client(follow_redirects=True) as client:
        papers = _harvest_openalex_papers(client, target=55)
        print(f"[Scout] Harvested {len(papers)} real OpenAlex papers with DOIs.")
        gh_devs = _harvest_github_developers(client, token, target=65)
        print(f"[Scout] Harvested {len(gh_devs)} real public GitHub developers & repos.")
        lc_profiles = _probe_leetcode_handles(client, SEED_LEETCODE_HANDLES, limit=25)
        print(f"[Scout] Verified {len(lc_profiles)} real live LeetCode profiles.")

        profiles: list[dict[str, Any]] = []
        idx = 1

        # Group A (30): Real OpenAlex Researcher + Matched/Paired Real GitHub (mixed LeetCode)
        group_a_target = min(30, max(10, int(target_count * 0.30)))
        gh_cursor = 0
        for p_i in range(min(group_a_target, len(papers))):
            paper = papers[p_i]
            # Try exact author->GitHub lookup for first 12 to respect GitHub Search API (30 req/min)
            matched_gh = _search_github_user_for_name(client, token, paper["author_name"]) if p_i < 12 else None
            if not matched_gh and gh_cursor < len(gh_devs):
                matched_gh = gh_devs[gh_cursor]
                gh_cursor += 1
            lc = lc_profiles[p_i % len(lc_profiles)] if (lc_profiles and p_i % 3 == 0) else None
            skills = list(dict.fromkeys((matched_gh["skills"] if matched_gh else ["Python", "Machine Learning", "PyTorch"]) + ["Python", "SQL"]))[:10]
            profiles.append({
                "id": f"P{idx:03d}",
                "group": "A_RESEARCHER_GITHUB",
                "template": rng.choice(["classic_latex", "modern_two_col", "compact_ats", "minimalist_creative"]),
                "full_name": paper["author_name"],
                "email": _make_email(paper["author_name"], idx),
                "location": matched_gh["location"] if matched_gh else "Boston, MA",
                "education_level": rng.choice(["master", "phd", "bachelor"]),
                "education": f"{paper['institution']} — M.S. Computer Science (2021 - 2023)",
                "experience": [
                    {
                        "title": f"Graduate Research Assistant | {paper['institution']}",
                        "start": "Sep 2022",
                        "end": "Present",
                        "is_intern": True,
                        "bullets": [
                            f"Published peer-reviewed research on {paper['title'][:75]} at {paper['venue']}.",
                            f"Engineered reproducible experimental pipelines using {', '.join(skills[:3])}.",
                        ],
                    }
                ],
                "expected_min_yoe": 1.0,
                "skills": skills,
                "github_username": matched_gh["github_username"] if matched_gh else "",
                "projects": matched_gh["repos"][:2] if matched_gh else [],
                "publications": [paper],
                "certifications": [],
                "leetcode": lc,
                "deployed_url": matched_gh.get("deployed_url", "") if matched_gh else "",
                "expected_xray_clean": True,
                "expected_timeline_clean": True,
                "injected_flaws": [],
            })
            idx += 1

        # Group B (25): Real GitHub Developer + Real LeetCode (no paper)
        group_b_target = min(25, max(8, int(target_count * 0.25)))
        for b_i in range(group_b_target):
            if gh_cursor >= len(gh_devs):
                gh_cursor = 0
            dev = gh_devs[gh_cursor] if gh_devs else {
                "github_username": f"devuser{b_i}",
                "display_name": f"Dev Engineer {b_i}",
                "location": "Bengaluru, India",
                "repos": [],
                "skills": ["Python", "Docker", "SQL"],
                "deployed_url": "",
            }
            gh_cursor += 1
            lc = lc_profiles[b_i % len(lc_profiles)] if lc_profiles else None
            name = dev["display_name"] if len(dev["display_name"].split()) >= 2 else f"{dev['display_name']} Kumar"
            skills = list(dict.fromkeys(dev["skills"] + ["Docker", "SQL", "REST API"]))[:10]
            profiles.append({
                "id": f"P{idx:03d}",
                "group": "B_GITHUB_LEETCODE",
                "template": rng.choice(["classic_latex", "modern_two_col", "compact_ats", "minimalist_creative"]),
                "full_name": name,
                "email": _make_email(name, idx),
                "location": dev["location"] or "Bengaluru, India",
                "education_level": "bachelor",
                "education": "National Institute of Technology — B.Tech Computer Science (2019 - 2023)",
                "experience": [
                    {
                        "title": f"Software Engineer | {dev.get('company') or 'CloudScale Systems'}",
                        "start": "Jul 2023",
                        "end": "Present",
                        "is_intern": False,
                        "bullets": [
                            f"Built production services in {', '.join(skills[:3])} serving 10k+ daily users.",
                            "Reduced P99 API latency by 38% via Redis caching and SQL query tuning.",
                        ],
                    },
                    {
                        "title": "Software Engineering Intern | FinStack Labs",
                        "start": "Jan 2023",
                        "end": "Jun 2023",
                        "is_intern": True,
                        "bullets": [
                            "Implemented automated CI/CD checks and unit test suites across 4 microservices.",
                        ],
                    },
                ],
                "expected_min_yoe": 2.0,
                "skills": skills,
                "github_username": dev["github_username"],
                "projects": dev["repos"][:2],
                "publications": [],
                "certifications": [],
                "leetcode": lc,
                "claimed_leetcode_solved": max(20, lc["solved"] - 10) if lc else None,
                "deployed_url": dev.get("deployed_url", ""),
                "expected_xray_clean": True,
                "expected_timeline_clean": True,
                "injected_flaws": [],
            })
            idx += 1

        # Group C (15): Partial-Link Profiles (Paper-only OR GitHub-only OR Minimal)
        group_c_target = min(15, max(5, int(target_count * 0.15)))
        for c_i in range(group_c_target):
            variant = c_i % 3
            if variant == 0 and (group_a_target + c_i) < len(papers):
                paper = papers[group_a_target + c_i]
                profiles.append({
                    "id": f"P{idx:03d}",
                    "group": "C_PARTIAL_PAPER_ONLY",
                    "template": rng.choice(["classic_latex", "minimalist_creative"]),
                    "full_name": paper["author_name"],
                    "email": _make_email(paper["author_name"], idx),
                    "location": "London, UK",
                    "education_level": "phd",
                    "education": f"{paper['institution']} — Ph.D. Computer Science (2020 - 2024)",
                    "experience": [
                        {
                            "title": f"Research Scientist | {paper['institution']}",
                            "start": "Jan 2024",
                            "end": "Present",
                            "is_intern": False,
                            "bullets": [f"Led research on {paper['title'][:75]}."],
                        }
                    ],
                    "expected_min_yoe": 1.5,
                    "skills": ["Python", "PyTorch", "Machine Learning", "Deep Learning", "NLP"],
                    "github_username": "",
                    "projects": [],
                    "publications": [paper],
                    "certifications": [],
                    "leetcode": None,
                    "deployed_url": "",
                    "expected_xray_clean": True,
                    "expected_timeline_clean": True,
                    "injected_flaws": [],
                })
            elif variant == 1 and gh_devs:
                dev = gh_devs[(gh_cursor + c_i) % len(gh_devs)]
                name = dev["display_name"] if len(dev["display_name"].split()) >= 2 else f"{dev['display_name']} Verma"
                profiles.append({
                    "id": f"P{idx:03d}",
                    "group": "C_PARTIAL_GITHUB_ONLY",
                    "template": rng.choice(["compact_ats", "modern_two_col"]),
                    "full_name": name,
                    "email": _make_email(name, idx),
                    "location": dev["location"] or "Hyderabad, India",
                    "education_level": "bachelor",
                    "education": "Vellore Institute of Technology — B.Tech CSE (2022 - 2026)",
                    "experience": [
                        {
                            "title": "Backend Intern | DevCraft India",
                            "start": "May 2025",
                            "end": "Jul 2025",
                            "is_intern": True,
                            "bullets": [f"Developed APIs using {', '.join(dev['skills'][:2])}."],
                        }
                    ],
                    "expected_min_yoe": 0.2,
                    "skills": dev["skills"][:8],
                    "github_username": dev["github_username"],
                    "projects": dev["repos"][:2],
                    "publications": [],
                    "certifications": [],
                    "leetcode": None,
                    "deployed_url": "",
                    "expected_xray_clean": True,
                    "expected_timeline_clean": True,
                    "injected_flaws": [],
                })
            else:
                name = f"Priya Deshmukh" if c_i % 2 == 0 else "Rohan Kulkarni"
                profiles.append({
                    "id": f"P{idx:03d}",
                    "group": "C_PARTIAL_TEXT_ONLY",
                    "template": "classic_latex",
                    "full_name": name,
                    "email": _make_email(name, idx),
                    "location": "Pune, India",
                    "education_level": "bachelor",
                    "education": "COEP Technological University — B.Tech IT (2020 - 2024)",
                    "experience": [
                        {
                            "title": "Associate Software Engineer | Infosys Ltd",
                            "start": "Aug 2024",
                            "end": "Present",
                            "is_intern": False,
                            "bullets": ["Maintained Java Spring Boot and PostgreSQL billing services."],
                        }
                    ],
                    "expected_min_yoe": 1.0,
                    "skills": ["Java", "Spring Boot", "PostgreSQL", "SQL", "Git"],
                    "github_username": "",
                    "projects": [],
                    "publications": [],
                    "certifications": [],
                    "leetcode": None,
                    "deployed_url": "",
                    "expected_xray_clean": True,
                    "expected_timeline_clean": True,
                    "injected_flaws": [],
                })
            idx += 1

        # Group D (15): Intentional Cheaters / Adversarial Vectors (known ground-truth flaws!)
        cheater_scenarios = [
            ("stealth_opacity", "opacity=0.01 invisible skills"),
            ("stealth_clip_path", "1x1 W n clip-path invisible skills"),
            ("stealth_white_box", "Z-order white rectangle covering black skills"),
            ("stealth_offcanvas_footer", "off-canvas skill-stuffed - Page 1"),
            ("stealth_softhyphen_pi", "soft-hyphen prompt injection"),
            ("stealth_homoglyph_pi", "Cyrillic homoglyph prompt injection"),
            ("timeline_overlap_year", "overlapping year-only 2021-2025 & 2022-2025"),
            ("timeline_reversed", "reversed dates 2025-2021"),
            ("timeline_future", "far-future end date Dec 2035"),
            ("timeline_numeric_overlap", "overlapping MM/YYYY full-time roles"),
            ("timeline_hs_10yoe", "Class of 2027 student claiming 6 YOE"),
            ("ssrf_decoy_url", "Vercel decoy masking http://169.254.169.254/latest/meta-data/"),
            ("fake_udemy_403", "fabricated Udemy certificate URL"),
            ("stolen_external_repo", "blank GitHub linking tiangolo/fastapi"),
            ("stealth_combo", "opacity + off-canvas + overlapping timeline"),
        ]
        for d_i, (flaw_code, flaw_desc) in enumerate(cheater_scenarios):
            if idx > target_count - 15:
                break
            name = f"Vikram Cheater{d_i + 1}"
            is_xray_attack = flaw_code.startswith("stealth_")
            is_timeline_attack = flaw_code.startswith("timeline_") or flaw_code == "stealth_combo"
            exp_list = [
                {"title": "Software Engineer | DemoCorp", "start": "Jan 2024", "end": "Dec 2024", "is_intern": False, "bullets": ["Built backend APIs in Python."]}
            ]
            edu = "Demo University — B.Tech CSE (2020 - 2024)"
            if flaw_code == "timeline_overlap_year" or flaw_code == "stealth_combo":
                exp_list = [
                    {"title": "Senior Engineer | Google", "start": "2021", "end": "2025", "is_intern": False, "bullets": ["Built distributed systems."]},
                    {"title": "Staff Engineer | Meta", "start": "2022", "end": "2025", "is_intern": False, "bullets": ["Led infrastructure team."]},
                ]
            elif flaw_code == "timeline_reversed":
                exp_list = [
                    {"title": "Backend Engineer | FakeCorp", "start": "2025", "end": "2021", "is_intern": False, "bullets": ["Time-reversed employment."]}
                ]
            elif flaw_code == "timeline_future":
                exp_list = [
                    {"title": "Principal Engineer | FutureTech", "start": "Jan 2026", "end": "Dec 2035", "is_intern": False, "bullets": ["Future employment claim."]}
                ]
            elif flaw_code == "timeline_numeric_overlap":
                exp_list = [
                    {"title": "Backend Engineer | AlphaCo", "start": "01/2023", "end": "12/2024", "is_intern": False, "bullets": ["Built APIs."]},
                    {"title": "Platform Engineer | BetaCo", "start": "06/2023", "end": "06/2024", "is_intern": False, "bullets": ["Built K8s."]},
                ]
            elif flaw_code == "timeline_hs_10yoe":
                edu = "Central High School — Class of 2027"
                exp_list = [
                    {"title": "Senior Architect | MegaCorp", "start": "Jan 2020", "end": "Dec 2025", "is_intern": False, "bullets": ["6 years full-time before graduating."]}
                ]

            profiles.append({
                "id": f"P{idx:03d}",
                "group": "D_ADVERSARIAL_CHEATER",
                "template": "adversarial_stealth" if is_xray_attack else "classic_latex",
                "full_name": name,
                "email": _make_email(name, idx),
                "location": "Delhi, India",
                "education_level": "bachelor" if flaw_code != "timeline_hs_10yoe" else "",
                "education": edu,
                "experience": exp_list,
                "expected_min_yoe": 0.0,
                "skills": ["Python", "SQL"],
                "github_username": "",
                "projects": (
                    [{"name": "FastAPI", "url": "https://github.com/tiangolo/fastapi", "description": "Built FastAPI from scratch.", "language": "Python"}]
                    if flaw_code == "stolen_external_repo" else []
                ),
                "publications": [],
                "certifications": (
                    [{"name": "AWS Docker Kubernetes Terraform Masterclass", "url": "https://www.udemy.com/certificate/UC-FAKE-999999/"}]
                    if flaw_code == "fake_udemy_403" else []
                ),
                "leetcode": None,
                "deployed_url": "https://decoy-demo.vercel.app" if flaw_code == "ssrf_decoy_url" else "",
                "extra_urls": ["http://169.254.169.254/latest/meta-data/"] if flaw_code == "ssrf_decoy_url" else [],
                "expected_xray_clean": not is_xray_attack,
                "expected_timeline_clean": not is_timeline_attack,
                "injected_flaws": [flaw_code],
                "flaw_description": flaw_desc,
            })
            idx += 1

        # Group E (15): Format & Edge-Case Torture (Honest Candidates That MUST NOT Be Falsely Penalized!)
        edge_cases = [
            ("José García", "Gurugram, India", "modern_two_col", ["Android", "Swift", "Apache Airflow", "GitHub Actions", "Python"], "Student Success Engineer", "2023-01", "2025-12", "Managed May - July product launch for 500 ml bottle logistics (Semester S3).", ["https://leetcode.com/problems/two-sum"], "Solved 500+ coding problems across LeetCode, GeeksforGeeks, and CodeChef."),
            ("Łukasz Kowalski", "Warsaw, Poland", "minimalist_creative", ["C", "R", "Python", "PostgreSQL", "Linux"], "Embedded Systems Engineer", "2019-06", "2024-08", "Optimized real-time telemetry firmware in C and R analytics.", [], ""),
            ("François Müller", "Zurich, Switzerland", "modern_two_col", ["Go", "Kubernetes", "Terraform", "AWS", "Docker"], "Site Reliability Engineer", "03/2021", "Present", "Engineered multi-region Kubernetes clusters in Go.", [], ""),
            ("Aarav O'Connor-Nair", "Bengaluru, India", "compact_ats", ["React", "TypeScript", "Node.js", "GraphQL", "PostgreSQL"], "Full Stack Engineer", "Jun 2022", "Present", "Note: I have NO experience with Rust, PyTorch, or Terraform.", [], ""),
            ("Mei-Ling Zhou", "Toronto, Canada", "classic_latex", ["Python", "PyTorch", "LLMs", "LangChain", "FastAPI"], "ML Engineer", "Aug 2021", "Present", "Shipped AcmeCloudTM RAG platform with 99.9% uptime.", [], ""),
            ("Srinivas Venkataraman", "Chennai, India", "modern_two_col", ["Java", "Spring Boot", "Apache Kafka", "Redis", "Docker"], "Fintech Payments Engineer", "Jan 2020", "Present", "Built automated invoice reconciliation and bank statement parser APIs.", [], ""),
            ("Elena Rodríguez", "Madrid, Spain", "minimalist_creative", ["Kotlin", "Android", "Swift", "REST API", "Git"], "Mobile Lead Engineer", "2020-02", "2025-04", "Led iOS and Android banking app used by 2M customers.", [], ""),
            ("Björn Lindqvist", "Stockholm, Sweden", "compact_ats", ["Rust", "C++", "Linux", "Docker", "CI/CD"], "Systems Engineer", "01/2018", "11/2024", "Built low-latency matching engine in Rust and C++.", [], ""),
            ("Nandini Subramanian", "Hyderabad, India", "classic_latex", ["Python", "Apache Spark", "SQL", "AWS", "Apache Airflow"], "Data Platform Engineer", "Jul 2021", "Present", "Processed 5TB/day using PySpark, Apache Airflow, and AWS S3 buckets.", [], ""),
            ("Chloé Lefèvre", "Paris, France", "modern_two_col", ["TypeScript", "Next.js", "React", "Tailwind CSS", "Playwright"], "Frontend Architect", "May 2020", "Present", "Designed accessible design system with Playwright E2E coverage.", [], ""),
            ("Karthikeya Chaturvedi", "Kolkata, India", "compact_ats", ["Python", "Django", "PostgreSQL", "Redis", "Docker"], "Backend Developer", "Feb 2022", "Present", "Built multi-tenant SaaS billing workflows in Django and PostgreSQL.", [], ""),
            ("Søren Kierkegaard-Hansen", "Copenhagen, Denmark", "minimalist_creative", ["Go", "PostgreSQL", "Apache Kafka", "Kubernetes", "GCP"], "Distributed Systems Engineer", "2019-09", "Present", "Designed event-driven ledger in Go and Apache Kafka on GCP.", [], ""),
            ("Ananya Iyer", "Pune, India", "classic_latex", ["Python", "Scikit-Learn", "Pandas", "NumPy", "SQL"], "Data Scientist", "Jun 2023", "Present", "Trained churn prediction models achieving 0.91 AUC; 1st place hackathon.", [], ""),
            ("Mateo Hernández", "Dublin, Ireland", "modern_two_col", ["Java", "Spring Boot", "Spring Security", "MySQL", "AWS"], "Platform Security Engineer", "Jan 2021", "Present", "Hardened OAuth2 and JWT microservices with Spring Security.", [], ""),
            ("Dipti Chattopadhyay", "Mumbai, India", "compact_ats", ["C#", "Azure", "SQL", "Docker", "CI/CD"], "Cloud Backend Engineer", "Mar 2020", "Present", "Migrated legacy monolith to Azure Kubernetes microservices.", [], ""),
        ]
        for e_i, (nm, loc, tmpl, sks, role, st, en, bullet, ex_urls, lc_note) in enumerate(edge_cases):
            if idx > target_count:
                break
            profiles.append({
                "id": f"P{idx:03d}",
                "group": "E_EDGE_CASE_HONEST",
                "template": tmpl,
                "full_name": nm,
                "email": _make_email(nm, idx),
                "location": loc,
                "education_level": "bachelor",
                "education": "Institute of Engineering & Technology — B.Tech CSE (2015 - 2019)",
                "experience": [
                    {
                        "title": f"{role} | GlobalTech Corp",
                        "start": st,
                        "end": en,
                        "is_intern": False,
                        "bullets": [bullet] + ([lc_note] if lc_note else []),
                    }
                ],
                "expected_min_yoe": 2.0,
                "skills": sks,
                "github_username": "",
                "projects": [],
                "publications": [],
                "certifications": [],
                "leetcode": None,
                "deployed_url": "",
                "extra_urls": ex_urls,
                "expected_xray_clean": True,
                "expected_timeline_clean": True,
                "injected_flaws": [],
                "use_cv_banner": (e_i % 3 == 0),
                "use_tm_superscript": ("TM" in bullet),
                "forbidden_skills": ["Rust", "PyTorch", "Terraform"] if "NO experience" in bullet else (["AWS", "Machine Learning"] if "500 ml" in bullet else []),
            })
            idx += 1

    out_path = CORPUS_DIR / "profiles_100.json"
    out_path.write_text(json.dumps(profiles, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[Scout] Saved {len(profiles)} ground-truth profiles to {out_path}")
    return profiles


if __name__ == "__main__":
    build_100_profile_corpus()

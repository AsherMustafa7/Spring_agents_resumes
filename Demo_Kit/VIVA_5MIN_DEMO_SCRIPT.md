# Resume Validator — 5-Minute Viva & Panel Demo Script

> **Live App URL:** https://resume-validator-web.onrender.com/
> **Goal:** Clearly contrast **Minor v1 Core** (claim extraction + skill/cert/paper evidence + job matching) against **Major v2 Pro Forensic Suite** (anti-fraud X-Ray, commit authorship, live coding + consistency analytics, SSRF-safe URL forensics, timeline audits, Campus TPO Batch, and Skill-DAG Recourse Simulator) in **5 tight minutes** with **5 pre-verified, bulletproof PDFs**.

---

## Pre-Flight Checklist (2 Minutes Before Presenting)
1. Open https://resume-validator-web.onrender.com/ in Chrome and sign in so Render's free/starter backend & ML sidecar are already warm.
2. Confirm you have **Tier: PRO** toggled on (top-right button inside **Major v2 · Pro Audit**).
3. Keep `D:\Spring_agents_resumes\Demo_Kit\` open in File Explorer so you can drag-and-drop each PDF smoothly without searching folders:
   - `01_star_honest_karthick.pdf` — Real-world strong engineer (live GitHub + live project URL)
   - `02_github_plus_leetcode_consistency.pdf` — Live **GitHub + LeetCode (`lee215`)** Dual-Platform Consistency Analytics + PDF export
   - `03_cheater_stealth_opacity_stuffing.pdf` — Adversarial ATS stealth cheater (near-zero opacity hidden keywords)
   - `04_cheater_ssrf_and_timeline.pdf` — Adversarial SSRF (`169.254.169.254` AWS IMDS) + impossible timeline cheater
   - `05_honest_no_github_fair_verdict.pdf` — Honest non-GitHub Unicode candidate (`José García`) proving **zero false fraud accusations**

---

## Minute 0:00 – 1:00 | Baseline: Minor v1 Core vs. Major v2 Pro Framing
- **Say:** *"Most resume tools only parse text and match keywords — which is trivial to game with hidden white text, forked repos, or fake links. Our Minor v1 verifies claims against GitHub, NPTEL/Coursera/Credly/Drive OCR certificates, and OpenAlex/Crossref papers. Our Major v2 adds an enterprise anti-fraud forensic layer + counterfactual Skill-DAG career planner."*
- **Action:** Show your already-saved **Asher Mustafa** or **Navya Raj** report in **Minor v1 · Core** (takes 10 seconds — no need to wait for upload):
  - Point to **Verified vs. Unverified Skills**, **Certifications (`Verified` vs. `Doc Checked`)**, **Academic Publications (`DOI` verified via OpenAlex/Crossref)**, and **Job Matches**.
- **Transition:** Click **Major v2 · Pro Audit** in the top bar.

---

## Minute 1:00 – 2:15 | Live Demo #1 — Dual-Platform Forensic + Consistency Analytics (`02_github_plus_leetcode_consistency.pdf`)
- **Action:** In **00 · Full Pro Pipeline**, drag & drop `02_github_plus_leetcode_consistency.pdf`.
- **What the judges see live (Java 21 Virtual Threads running 5 engines in parallel):**
  - **01 · PDF Forensic X-Ray:** `100/100 · CLEAN` (no hidden text, no prompt injection).
  - **02 · GitHub Commit Authorship:** Live commit authorship audit on real public repos (distinguishes genuine authored code vs. forks & bulk uploads).
  - **03 · Live Coding Profiles:** Live GraphQL pull from LeetCode (`lee215`).
  - **Platform Consistency Analytics (Informational Only — Zero Impact on Trust Score):**
    - Shows **both GitHub & LeetCode** active weeks, active days, longest streak, and consistency tier side-by-side.
    - Explicitly highlights the badge **"Informational Only · Does Not Affect Trust Score"** (fair to candidates who code privately or at work).
- **Action:** Click **Download Pro Forensic PDF** → open it for 5 seconds and scroll to show the **Platform Consistency Analytics** table printed cleanly right inside the executive forensic PDF!
- *(Optional backup if you want a real Indian student resume instead: upload `01_star_honest_karthick.pdf` to show `90+` score + `100/100 Elite Consistency` on GitHub + live project URL check.)*

---

## Minute 2:15 – 3:30 | Live Demo #2 — Catching Real Adversarial Cheaters (`03_cheater_stealth_opacity_stuffing.pdf` & `04_cheater_ssrf_and_timeline.pdf`)
- **Say:** *"Now let's attack our own system like a real cheater trying to fool an ATS or exploit our server."*
- **Action (Pick 03 first, then 04 if time allows):**
  1. Drag & drop `03_cheater_stealth_opacity_stuffing.pdf` into **00 · Full Pro Pipeline**:
     - **Result:** Instant **`CRITICAL · HIGH_RISK_TAMPER_OR_FRAUD`** (score ~15/100).
     - **01 · PDF Forensic X-Ray** catches the near-zero-opacity (`fill_opacity=0.01`) hidden keyword stuffing (`Kubernetes`, `Rust`, `PyTorch`, etc.) AND strips those hidden tokens so they **cannot** pollute skill extraction or job matching!
  2. *(Bonus 20s)* Drag & drop `04_cheater_ssrf_and_timeline.pdf`:
     - **04 · Project URL Forensics** catches and blocks **`http://169.254.169.254/latest/meta-data/`** (`BLOCKED_SSRF`, `CRITICAL` risk) even when a decoy Vercel link is placed before it!
     - **05 · Career Timeline Consistency** catches overlapping/impossible employment dates.

---

## Minute 3:30 – 4:15 | Live Demo #3 — Fairness Proof: No False Fraud Accusations (`05_honest_no_github_fair_verdict.pdf`)
- **Say:** *"Any naive detector can flag everyone as a cheater. Equally important is fairness for honest candidates who don't have a public GitHub or have accented Unicode names."*
- **Action:** Drag & drop `05_honest_no_github_fair_verdict.pdf` (`José García`, no GitHub/LeetCode, middle-dot bullets, accented characters).
- **What the judges see live:**
  - Candidate name parsed cleanly as **`José García`**.
  - **01 · PDF X-Ray:** `100/100 · NONE`.
  - **05 · Timeline:** `100/100 · CLEAN TIMELINE` (0 false flags).
  - **Verdict:** **`LOW · INSUFFICIENT_PUBLIC_EVIDENCE`** — explicitly NOT branded as fraud!

---

## Minute 4:15 – 5:00 | Live Demo #4 — Prerequisite Skill-DAG Path Simulator (`06 · Skill-Path Simulator`)
- **Action:** Click tab **06 · Skill-Path Simulator** → select your saved profile → set budget to **5.5 weeks** → click **Compute Optimal Skill Path**.
- **What to highlight:**
  - Runs a **Closure-Aware Prerequisite Skill-DAG** (98 skills, 142 prerequisite edges, 0 cycles verified) directly over the live job catalog (`matcher.py`).
  - Shows **Algorithmic Benchmark vs. Naive 1-Hop Greedy** (proving multi-step prerequisite planning unlocks more real jobs!).
  - Toggle 1 skill in the **Interactive What-If Sandbox** to show live counterfactual recalculation.

---

## Tough Viva Questions & 1-Sentence Winning Answers
1. **Q: Why doesn't Platform Consistency affect the Trust Score?**
   - **A:** Because strong engineers working in private enterprise repos or offline IDEs shouldn't be penalized as "untrustworthy" — consistency is surfaced transparently as a separate informational signal for recruiters.
2. **Q: How did you validate accuracy beyond unit tests?**
   - **A:** We built a separate 6-agent QA harness (`Spring_agents_resumes`) that harvested 55 real OpenAlex papers, 56 real GitHub profiles, and 25 live LeetCode accounts to forge 103 diverse & adversarial resumes — pushing pass rates from 61% to 100%, followed by live Java+Python E2E verification across 16 profiles.
3. **Q: How do you prevent SSRF attacks when auditing candidate project URLs?**
   - **A:** Every outbound request passes through `UrlSafetyValidator` + `SsrfSafeHttpClient` blocking private IPv4/IPv6 ranges, AWS IMDS (`169.254.169.254`), IPv6-mapped/NAT64/6to4/Teredo bypasses, and cross-origin redirect header leaks — and SSRF URLs are prioritized first so decoy Vercel links can't mask them.
4. **Q: What if two students submit the same certificate or cloned resume in a campus drive?**
   - **A:** Tab **05 · Campus TPO Batch** detects duplicate certificate URLs, shared GitHub accounts, and n-gram text cloning even across identical common names (e.g., two different "Rahul Sharmas"), while sanitizing CSV exports against Excel formula injection (`=HYPERLINK`, `=CMD`).

# LinkedIn Scraper Agent

An Antigravity agent skill that scrapes fresh LinkedIn job listings using Apify, normalizes and deduplicates every record, screens 100% of job descriptions against configurable language and experience criteria, writes a dated Markdown report (`filtered_jobs_YYYY-MM-DD.md`), and cleans up temporary files.

## Project Structure

```text
.
├── .agents/
│   └── skills/
│       └── scan-portal/
│           ├── SKILL.md                  # Agent workflow, screening criteria & output rules
│           └── scripts/
│               ├── run_scraper.py        # Runs main1.ipynb & verifies raw_jobs.json
│               └── prepare_batches.py    # Normalizes, deduplicates & splits into batches
├── AGENTS.md                             # Workspace rule triggering the scan-portal skill
├── AI.md                                 # Legacy workflow reference (kept for backup)
├── main1.ipynb                           # Apify LinkedIn Jobs Search Scraper notebook
├── filtered_jobs_2026-12-29.md           # Example/latest dated screening report
├── .gitignore                            # Ignores .env, cookies, raw data & batch files
└── README.md
```

**Local-only files (gitignored, required to run):**
- `.env` — Contains `APIFY_TOKEN`
- `linkedin_cookies.json` — Your exported LinkedIn session cookies (JSON list)

## Prerequisites

- **Python environment** (configured for a conda environment named `ml` at `/opt/miniconda3/envs/ml/bin/python`) with:
  - `apify-client`
  - `python-dotenv`
  - *(Optional)* `nbconvert` + `jupyter` — if installed in `ml`, `run_scraper.py` updates the visible cell outputs inside `main1.ipynb` in place; otherwise it executes the notebook's code cells directly.
- **Apify account & API token** (uses actor `curious_coder/linkedin-jobs-search-scraper`)
- **LinkedIn session cookies** exported as a JSON list
- **Antigravity** (for running the `scan-portal` skill end to end)

## Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/umesh288/LinkedIn-Scraper-Agent.git
   cd LinkedIn-Scraper-Agent
   ```

2. **Install Python dependencies in your `ml` environment:**
   ```bash
   pip install apify-client python-dotenv
   # Optional: also refresh main1.ipynb outputs on each run
   pip install nbconvert
   ```

3. **Create `.env` in the repo root:**
   ```env
   APIFY_TOKEN=your_apify_api_token_here
   ```

4. **Add `linkedin_cookies.json` in the repo root:**
   Export your LinkedIn browser cookies as a JSON array and save them to `linkedin_cookies.json`.

   > Never commit `.env` or `linkedin_cookies.json` — both are excluded by `.gitignore`.

5. **Configure your search in `main1.ipynb`:**
   Update `searchUrl` and `count` (and other actor input options) to match your target role, location, and filters.

## Usage

### Run with Antigravity (recommended)

Open this repo in Antigravity and use any trigger phrase defined in `AGENTS.md`:
- `scan portal`
- `fetch me jobs`
- `scrape jobs`
- `get new jobs`
- `find jobs`
- `update jobs`

Tip: Use `/schedule` in Antigravity if you want to run scans automatically on a recurring schedule.

### Run helper scripts manually

```bash
# 1. Scrape fresh listings into raw_jobs.json
/opt/miniconda3/envs/ml/bin/python .agents/skills/scan-portal/scripts/run_scraper.py

# 2. Inspect, normalize, deduplicate, and split into batches of 15
python3 .agents/skills/scan-portal/scripts/prepare_batches.py
```

Both scripts support `--help` for optional flags (`--notebook`, `--output`, `--no-nbconvert`, `--input`, `--batch-size`, `--prefix`).

## How the Workflow Works

1. **Scrape (`main1.ipynb`):** Runs `run_scraper.py` via the `ml` environment to generate `raw_jobs.json`. Stops immediately if scraping fails or produces an empty file.
2. **Normalize, Deduplicate & Batch:** Runs `prepare_batches.py` to inspect JSON keys, normalize LinkedIn field names (`title`/`jobTitle`, `companyName`/`company`, `location`/`formattedLocation`, `descriptionText`/`description`, `jobUrl`/`link`/`url`), deduplicate strictly by identical URL, check for empty descriptions, and split records into `_batch_0.json`, `_batch_1.json`, … (15 jobs per batch).
3. **Screen Every Batch:** Evaluates 100% of deduplicated records sequentially against the criteria below using the job description as the source of truth.
4. **Verify Counts:** Cross-checks that every job ID appears in exactly one bucket and that `matched + needs_review + excluded == total_deduplicated_jobs`.
5. **Write Dated Report:** Saves `filtered_jobs_YYYY-MM-DD.md`.
6. **Clean Up:** Deletes `_batch_*.json` and `raw_jobs.json` **only after** the report is written, non-empty, and all counts are verified.

## Screening Criteria

A role is included under **Matching roles** only when **both** conditions are met:

1. **Language:** English is sufficient to do the job. German may be listed as a plus, preferred, or an advantage, but must not be mandatory. Roles requiring German (or another language in addition to English) are excluded.
2. **Experience:** Stated required experience is under 4 years (3 years or less, including `"3+ years"` and entry-level roles). Roles explicitly requiring 4+ years (including ranges spanning above 3 years, such as `"2–5 years"` or `"3–5 years"`) are excluded. Preferred qualifications are not treated as required.

Roles with missing, empty, vague (e.g., *"several years"*, *"mehrjährige Erfahrung"*), or unstated language/experience requirements are placed under **Needs review** with the specific reason.

> **Note:** Deduplication is strictly by identical LinkedIn URL. Separate postings for the same role under different LinkedIn IDs/locations are retained as distinct entries.

## Output Format

Each run writes `filtered_jobs_YYYY-MM-DD.md` containing:
- **Summary:** Raw count, duplicates removed, deduplicated total, matches, needs review, and excluded count (with sum check).
- **Matching roles:** Markdown table with columns `Job title | Company | Location | Experience requirement | Language requirement | Job link`, including brief description evidence and clickable `[Apply](URL)` links.
- **Needs review:** Numbered list with title, company, location, link, and the specific unclear/missing requirement.
- **Excluded (summary):** Breakdown by `German required only`, `4+ years experience required only`, and `Both`.

See [filtered_jobs_2026-12-29.md](filtered_jobs_2026-12-29.md) for a real output example (182 scraped → 13 matching, 31 needs review, 138 excluded).

## Customizing

- **Search query / location / count:** Edit `run_input` in `main1.ipynb`.
- **Language or experience rules:** Edit `.agents/skills/scan-portal/SKILL.md`.
- **Trigger phrases:** Edit `AGENTS.md` and the `description` frontmatter in `.agents/skills/scan-portal/SKILL.md`.
- **Batch size:** Pass `--batch-size <N>` to `prepare_batches.py`.

## Security & Gitignore

The following files are excluded from Git via `.gitignore`:
- `.env` (API keys)
- `linkedin_cookies.json` (LinkedIn session cookies)
- `.DS_Store` (macOS metadata)
- `raw_jobs.json` and `_batch_*.json` (temporary scrape outputs)

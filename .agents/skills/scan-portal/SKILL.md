---
name: scan-portal
description: >-
  Scrape fresh LinkedIn job listings using main1.ipynb and screen 100% of
  deduplicated records against English-only and under-4-years-experience
  criteria, writing a dated filtered_jobs_YYYY-MM-DD.md report. Use this skill
  whenever the user asks to "scan portal", "fetch me jobs", "scrape jobs",
  "get new jobs", "find jobs", "update jobs", or run the job screening workflow.
---

# Scan Portal (LinkedIn Job Scraping & Screening)

End-to-end workflow to scrape fresh LinkedIn listings using `main1.ipynb`, screen every deduplicated job record by its description, write `filtered_jobs_YYYY-MM-DD.md`, and clean up temporary files.

## Helper Scripts

- [run_scraper.py](./scripts/run_scraper.py) — Executes `main1.ipynb` (via `jupyter nbconvert --execute --inplace` when available in the active Python environment, otherwise compiling and executing its code cells with the resolved notebook path so `load_dotenv` finds `.env`) and verifies `raw_jobs.json` is non-empty.
- [prepare_batches.py](./scripts/prepare_batches.py) — Inspects keys, normalizes fields, deduplicates by identical URL, flags empty descriptions, and splits jobs into `_batch_*.json` files of 15 records each.

## Steps

### 1. Scrape fresh listings (`main1.ipynb`)

Run the scraper helper from the workspace root using the `ml` Python environment (which has `apify_client` and `python-dotenv`, and requires network access for Apify, `.env` with `APIFY_TOKEN`, and `linkedin_cookies.json`):

```bash
/opt/miniconda3/envs/ml/bin/python .agents/skills/scan-portal/scripts/run_scraper.py
```

- If `ml` is located elsewhere, locate the Python environment containing `apify_client` and `python-dotenv` and run `run_scraper.py` with it.
- Verify the script exits `0` and prints a non-zero scraped job count.
- **Stop immediately** and report the error if scraping fails or `raw_jobs.json` is missing/empty. Do not proceed or delete any files.
- Report to the user whether `nbconvert` updated `main1.ipynb` outputs in place or fell back to direct cell execution.

### 2. Inspect, normalize, deduplicate, and batch

Run the batch preparation script from the workspace root:

```bash
python3 .agents/skills/scan-portal/scripts/prepare_batches.py
```

Record these exact numbers from its output:
- Total raw records in `raw_jobs.json`
- Duplicates removed (identical LinkedIn URLs)
- Total deduplicated jobs
- Empty descriptions (if missing/empty across records, note that `scrapeJobDetails` was likely disabled)
- Number of batch files (`_batch_0.json` … `_batch_N.json`, 15 jobs per batch)

### 3. Screen every batch sequentially

Read **every single `_batch_*.json` file** without truncation (read in line ranges if a batch exceeds the file-read byte limit) and evaluate each job independently against the criteria below. Do not skip any batch or stop early.

#### Include a role only when BOTH are true

1. **Language:** English is sufficient to do the job. German may be described as a plus, preferred, or an advantage, but must not be mandatory. Exclude roles that require German or another language in addition to English.
2. **Experience:** Stated required experience is under 4 years (3 years or less, including `"3+ years"`). Include entry-level roles, roles requiring up to 3 years (e.g., `"1–3 years"`, `"up to 3 years"`), and `"3+ years"`. Exclude roles explicitly requiring 4 or more years (e.g., `"4+ years"`, `"at least 4 years"`, `"3–5 years"`, `"2–5 years"`). Do not treat preferred experience as required.

#### Screening rules

- Use the job description as the source of truth; do not infer requirements from the job title, company, location, or other listings.
- Distinguish clearly between **required** and **preferred** qualifications.
- Exclude a role if its description explicitly requires 4+ years of experience or requires German.
- If the description is missing, empty, vague (e.g., *"several years"*, *"mehrjährige Erfahrung"*), or contradictory/unstated about either language or required experience, put it under **Needs review** with the specific reason—do not include it in **Matching roles**.
- Do not invent details or links. Use the provided LinkedIn URL; if none is present, write `Link not provided.`
- Deduplicate strictly by identical URL (different posting IDs/locations remain separate entries; note this when relevant).

### 4. Aggregate and verify counts

Track every job ID across all batches and verify with a quick Python check before writing the report:

- `matched_count + needs_review_count + excluded_count == total_deduplicated_jobs`
- Every job ID appears in exactly one bucket (no missing IDs, no double counts).
- Break down excluded counts into:
  - German required only
  - 4+ years experience required only
  - Both German and 4+ years required
- Spot-check that no item in `excl_german_only` actually treats German as optional (e.g., *"plus"*, *"advantage"*, *"vorteil"*, *"oder Englisch"*).

### 5. Write the dated report

Write `filtered_jobs_YYYY-MM-DD.md` (using the current local date) with this structure:

1. **Summary:**
   - Total raw records in `raw_jobs.json`
   - Duplicates removed
   - Total deduplicated jobs reviewed
   - Total matching roles, needs review, and excluded (with sum check)
2. **### Matching roles:** Markdown table:

   | Job title | Company | Location | Experience requirement | Language requirement | Job link |
   |---|---|---|---|---|---|

   Include brief evidence quotes from each description and clickable `[Apply](URL)` links.
3. **### Needs review:** Numbered list with title, company, location, clickable `[Apply](URL)`, and the specific missing or unclear requirement. Omit this section if empty.
4. **### Excluded (summary):** Counts and concise reasons (`German required only`, `4+ years experience required only`, `Both`). Do not list every excluded job unless asked.

### 6. Clean up temporary files

Only **after** `filtered_jobs_YYYY-MM-DD.md` is written, non-empty, and all counts from Step 4 are verified:

```bash
test -s filtered_jobs_YYYY-MM-DD.md && rm -f _batch_*.json raw_jobs.json
```

(Substitute the actual `YYYY-MM-DD` date.) Never delete `raw_jobs.json` if scraping failed, any batch was skipped, or the report failed to write.

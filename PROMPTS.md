# PROMPTS.md — Vibe Coding Workflow Log

**Tool:** Ops Data Guardian (Automation Script)
**Author:** Deborah Omae
**AI Assistant Used:** Claude (Anthropic)

This file documents the key prompts used to design, build, test, and harden
`week10_ops_tool` using an AI-assisted ("vibe coding") workflow, as required
for Part A.

---

## 1. Problem framing / tool selection

**Prompt:**
> "I need a Week 10 ops automation tool for a course assignment. Pick a
> realistic operational problem that a repetitive automation script can
> solve — something like daily report generation, data validation, or
> alerting — and design a CLI tool for it. It needs to run without errors,
> use a .env file for any secrets, and be genuinely useful, not a toy demo."

**Outcome:** Landed on a **data validation + alerting tool** — operations
teams get a daily CSV export and someone has to manually check it for
missing values, duplicates, out-of-range numbers, and stale data. Automating
that check was chosen as the concrete operational problem.

---

## 2. Core script generation

**Prompt:**
> "Build `ops_data_guardian.py`: a Python CLI script that loads a CSV file,
> runs a set of configurable data-quality checks (required columns, missing
> values, duplicates, numeric range checks, allowed categorical values, and
> data freshness/staleness), and outputs a Markdown report with a pass/fail
> summary table. Make the checks configurable via a YAML file instead of
> hardcoded thresholds, and make the whole thing importable and testable as
> functions, not just a monolithic script."

**Outcome:** Generated the initial validation-check functions, the
`ValidationResult` dataclass, and the Markdown report builder.

---

## 3. Alerting + security requirement

**Prompt:**
> "Add an email-alert feature: if any check comes back 'critical', send an
> email summarizing the report. Do NOT hardcode any SMTP credentials — pull
> them from environment variables using python-dotenv, and have the script
> fail gracefully (skip email, print a clear message) if the .env file is
> missing values instead of crashing."

**Outcome:** Added `send_email_alert()`, `.env` loading via `python-dotenv`,
and defensive checks for missing environment variables. Also produced the
`.env.example` template (with placeholder values only) and a `.gitignore`
entry for `.env` so secrets can never be committed.

---

## 4. Config externalization

**Prompt:**
> "Move all the validation thresholds (required columns, numeric min/max
> ranges, allowed status values, max data age) out of the Python code and
> into a `config.yaml` file that a non-engineer on the ops team could edit
> without touching code."

**Outcome:** `config.yaml` created with `load_config()` merging user
overrides on top of sane defaults, so the script still works even if
`config.yaml` is missing.

---

## 5. Demo data generation

**Prompt:**
> "I need to demo this tool showing both a passing run and a failing run.
> Write a `generate_sample_data.py` script that creates two synthetic CSVs:
> one that's fully clean and one with intentionally injected problems
> (a missing value, a negative revenue value, an invalid status, a duplicate
> row, and a stale/old date) so I can show the tool catching each type of
> issue on camera."

**Outcome:** `generate_sample_data.py`, producing
`sample_data/daily_ops_clean.csv` and `sample_data/daily_ops_issues.csv`,
with dates generated relative to "today" so the freshness check behaves
correctly no matter when the demo is actually run.

---

## 6. Debugging / correctness pass

**Prompt:**
> "Run the script against both sample CSVs and show me the output. If the
> exit code isn't reflecting the pass/fail status, fix that — I want this to
> be usable in a cron job or CI pipeline where a non-zero exit code should
> mean 'something critical failed'."

**Outcome:** Verified locally: clean file → `6/6 checks passed`, exit code
`0`; issues file → `1/6 checks passed`, `2` critical issues detected
(out-of-range numbers, stale data), exit code `1`. Confirmed warnings
(missing values, duplicates, invalid status) are correctly reported as
non-blocking.

---

## 7. Documentation pass

**Prompt:**
> "Write a clear README for this repo: what problem it solves, how to
> install and run it, how the config works, how to set up the .env file
> safely, and how someone would schedule it to run daily (cron example).
> Assume the reader is an ops person, not necessarily a developer."

**Outcome:** `README.md` (see repo root).

---

## Reflection

Using Claude to draft each layer (validation logic → security/alerting →
config externalization → demo data → verification → docs) in separate,
scoped prompts kept the tool from becoming an unstructured "one giant
prompt" script. The most valuable prompt was #3 (alerting + security),
because it's the step most people skip when vibe coding quickly, and it's
exactly where hardcoded secrets tend to leak into repos.

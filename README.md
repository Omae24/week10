# Ops Data Guardian

**Author:** Deborah Omae
**Category:** Automation Script (Week 10 Ops Tool)

An automated data-validation and alerting tool that replaces the daily
manual "eyeball the CSV" check ops teams do every morning.

## The problem

Every day, someone on the operations team has to open a CSV export (sales,
inventory, shipments, tickets, etc.) and manually check it for:
- missing values
- duplicate records
- numbers that are clearly wrong (negative revenue, impossible quantities)
- unexpected status values
- stale data (yesterday's export that never actually updated)

That's slow, boring, and the first thing skipped when the team is busy —
which is exactly when a bad file is most likely to slip through.

## The solution

Run one command. Ops Data Guardian:
1. Loads the CSV.
2. Runs six configurable data-quality checks.
3. Generates a timestamped Markdown report with a pass/fail table.
4. Automatically emails an alert **only** when a critical issue is found —
   no email, no noise, when everything's fine.
5. Exits with a non-zero status code on critical failures, so it can be
   dropped straight into a cron job or CI pipeline.

## Quick start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. (Optional) generate demo data
python generate_sample_data.py

# 3. Run against the clean sample (passes all checks)
python ops_data_guardian.py --input sample_data/daily_ops_clean.csv

# 4. Run against the sample with intentional problems
python ops_data_guardian.py --input sample_data/daily_ops_issues.csv
```

## Setting up email alerts (optional, and secret-safe)

1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
2. Fill in your real SMTP credentials in `.env`. This file is listed in
   `.gitignore` and will never be committed.
3. Run with alerting enabled:
   ```bash
   python ops_data_guardian.py --input sample_data/daily_ops_issues.csv --send-email
   ```

If any `.env` value is missing, the script prints a clear message and skips
the email instead of crashing.

## Configuring validation rules

Edit `config.yaml` — no code changes needed:

```yaml
required_columns: [date, region, order_id, units_sold, revenue, status]
numeric_columns:
  units_sold: {min: 0, max: 100000}
  revenue: {min: 0, max: 1000000}
allowed_status_values: [completed, pending, cancelled, refunded]
max_data_age_days: 2
duplicate_check_columns: [date, region, order_id]
```

## Scheduling it daily (cron example)

```cron
# Run every weekday at 7:00 AM and alert on critical issues
0 7 * * 1-5 cd /path/to/week10_ops_tool && python ops_data_guardian.py --input /path/to/daily_export.csv --send-email
```

## Project structure

```
week10_ops_tool/
├── ops_data_guardian.py      # main CLI tool
├── generate_sample_data.py   # creates demo CSVs (clean + with issues)
├── config.yaml                # validation thresholds (editable, no code changes)
├── requirements.txt
├── .env.example                # template for secrets (copy to .env)
├── .gitignore                  # keeps .env and generated files out of git
├── PROMPTS.md                  # AI/vibe-coding prompt log
├── README.md
├── sample_data/                 # demo CSVs
└── reports/                     # generated Markdown reports (git-ignored)
```

## Security notes

- No secrets are hardcoded anywhere in the codebase.
- All credentials load from `.env` via `python-dotenv`.
- `.env` is git-ignored; only `.env.example` (placeholder values) is committed.
- The script fails gracefully — never crashes — if credentials are absent.

## Measured impact

Manually checking a ~40-row daily export for these five issue types took
roughly **8–10 minutes** by hand in testing. Ops Data Guardian does the same
check, plus generates a shareable report, in **under 2 seconds**.

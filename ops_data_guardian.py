#!/usr/bin/env python3
"""
Ops Data Guardian
==================
An automated data-validation and alerting tool for daily operational reports.

Problem it solves
------------------
Operations teams often receive a daily CSV export (sales, inventory, shipments,
support tickets, etc.) that a human has to eyeball for problems every morning:
missing values, duplicate records, out-of-range numbers, and stale data.
That manual check is slow, error-prone, and easy to skip when people are busy.

This tool automates that check:
  1. Loads today's operational CSV file.
  2. Runs a configurable set of data-quality validations.
  3. Generates a timestamped Markdown report summarizing PASS/FAIL results.
  4. Sends an email alert automatically ONLY when critical issues are found
     (using credentials from a local .env file -- never hardcoded).

Usage
-----
    python ops_data_guardian.py --input sample_data/daily_ops.csv
    python ops_data_guardian.py --input sample_data/daily_ops.csv --send-email

Configuration lives in config.yaml (thresholds) and .env (secrets).
"""

import argparse
import csv
import os
import smtplib
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from email.mime.text import MIMEText
from pathlib import Path

import pandas as pd
import yaml
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Setup
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")  # secrets ONLY come from .env, never hardcoded


@dataclass
class ValidationResult:
    check_name: str
    passed: bool
    severity: str  # "info" | "warning" | "critical"
    message: str
    details: list = field(default_factory=list)


def load_config(config_path: Path) -> dict:
    """Load validation thresholds from config.yaml (falls back to sane defaults)."""
    defaults = {
        "required_columns": ["date", "region", "units_sold", "revenue", "status"],
        "numeric_columns": {
            "units_sold": {"min": 0, "max": 100000},
            "revenue": {"min": 0, "max": 1000000},
        },
        "allowed_status_values": ["completed", "pending", "cancelled", "refunded"],
        "max_data_age_days": 2,
        "duplicate_check_columns": ["date", "region", "order_id"],
    }
    if config_path.exists():
        with open(config_path, "r") as f:
            user_cfg = yaml.safe_load(f) or {}
        defaults.update(user_cfg)
    return defaults


# ---------------------------------------------------------------------------
# Validation checks
# ---------------------------------------------------------------------------

def check_required_columns(df: pd.DataFrame, cfg: dict) -> ValidationResult:
    required = cfg["required_columns"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        return ValidationResult(
            "Required Columns", False, "critical",
            f"Missing required column(s): {', '.join(missing)}",
        )
    return ValidationResult("Required Columns", True, "info", "All required columns present.")


def check_missing_values(df: pd.DataFrame, cfg: dict) -> ValidationResult:
    null_counts = df.isnull().sum()
    problem_cols = null_counts[null_counts > 0]
    if len(problem_cols) > 0:
        details = [f"{col}: {count} missing" for col, count in problem_cols.items()]
        return ValidationResult(
            "Missing Values", False, "warning",
            f"Found missing values in {len(problem_cols)} column(s).", details,
        )
    return ValidationResult("Missing Values", True, "info", "No missing values detected.")


def check_duplicates(df: pd.DataFrame, cfg: dict) -> ValidationResult:
    cols = [c for c in cfg["duplicate_check_columns"] if c in df.columns]
    if not cols:
        return ValidationResult("Duplicate Rows", True, "info", "Skipped (key columns not present).")
    dupes = df[df.duplicated(subset=cols, keep=False)]
    if len(dupes) > 0:
        return ValidationResult(
            "Duplicate Rows", False, "warning",
            f"Found {len(dupes)} duplicate row(s) based on {cols}.",
            [f"row index {i}" for i in dupes.index.tolist()[:10]],
        )
    return ValidationResult("Duplicate Rows", True, "info", "No duplicate rows detected.")


def check_numeric_ranges(df: pd.DataFrame, cfg: dict) -> ValidationResult:
    issues = []
    for col, bounds in cfg.get("numeric_columns", {}).items():
        if col not in df.columns:
            continue
        numeric_col = pd.to_numeric(df[col], errors="coerce")
        out_of_range = df[(numeric_col < bounds["min"]) | (numeric_col > bounds["max"])]
        if len(out_of_range) > 0:
            issues.append(f"{col}: {len(out_of_range)} value(s) outside [{bounds['min']}, {bounds['max']}]")
    if issues:
        return ValidationResult("Numeric Ranges", False, "critical", "Out-of-range values detected.", issues)
    return ValidationResult("Numeric Ranges", True, "info", "All numeric values within expected ranges.")


def check_status_values(df: pd.DataFrame, cfg: dict) -> ValidationResult:
    if "status" not in df.columns:
        return ValidationResult("Status Values", True, "info", "Skipped (no status column).")
    allowed = set(cfg["allowed_status_values"])
    bad = df[~df["status"].isin(allowed)]
    if len(bad) > 0:
        return ValidationResult(
            "Status Values", False, "warning",
            f"Found {len(bad)} row(s) with unexpected status values.",
            sorted(set(bad["status"].astype(str).tolist()))[:10],
        )
    return ValidationResult("Status Values", True, "info", "All status values are within the allowed set.")


def check_data_freshness(df: pd.DataFrame, cfg: dict) -> ValidationResult:
    if "date" not in df.columns:
        return ValidationResult("Data Freshness", True, "info", "Skipped (no date column).")
    try:
        dates = pd.to_datetime(df["date"], errors="coerce")
    except Exception:
        return ValidationResult("Data Freshness", False, "warning", "Could not parse date column.")
    if dates.isnull().all():
        return ValidationResult("Data Freshness", False, "warning", "No valid dates found.")
    most_recent = dates.max()
    age_days = (datetime.now() - most_recent.to_pydatetime()).days
    max_age = cfg["max_data_age_days"]
    if age_days > max_age:
        return ValidationResult(
            "Data Freshness", False, "critical",
            f"Most recent record is {age_days} day(s) old (limit: {max_age}).",
        )
    return ValidationResult("Data Freshness", True, "info", f"Data is fresh (most recent record {age_days} day(s) old).")


ALL_CHECKS = [
    check_required_columns,
    check_missing_values,
    check_duplicates,
    check_numeric_ranges,
    check_status_values,
    check_data_freshness,
]


# ---------------------------------------------------------------------------
# Report generation
# ---------------------------------------------------------------------------

def run_validations(df: pd.DataFrame, cfg: dict) -> list:
    return [check(df, cfg) for check in ALL_CHECKS]


def build_markdown_report(input_file: str, df: pd.DataFrame, results: list) -> str:
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    total = len(results)
    passed = sum(1 for r in results if r.passed)
    critical = [r for r in results if not r.passed and r.severity == "critical"]
    warnings_ = [r for r in results if not r.passed and r.severity == "warning"]

    lines = []
    lines.append(f"# Ops Data Guardian Report")
    lines.append(f"**File:** `{input_file}`  ")
    lines.append(f"**Generated:** {timestamp}  ")
    lines.append(f"**Rows analyzed:** {len(df)}  ")
    lines.append(f"**Checks passed:** {passed}/{total}  ")
    overall = "✅ PASS" if not critical else "🔴 CRITICAL ISSUES FOUND"
    lines.append(f"**Overall status:** {overall}\n")

    lines.append("## Check Results\n")
    lines.append("| Check | Status | Severity | Message |")
    lines.append("|---|---|---|---|")
    for r in results:
        status_icon = "✅" if r.passed else ("🔴" if r.severity == "critical" else "⚠️")
        lines.append(f"| {r.check_name} | {status_icon} | {r.severity} | {r.message} |")

    if critical or warnings_:
        lines.append("\n## Details\n")
        for r in critical + warnings_:
            lines.append(f"### {r.check_name} ({r.severity})")
            lines.append(r.message)
            if r.details:
                for d in r.details:
                    lines.append(f"- {d}")
            lines.append("")

    lines.append("\n---\n*Generated automatically by Ops Data Guardian.*")
    return "\n".join(lines)


def save_report(report_text: str, reports_dir: Path) -> Path:
    reports_dir.mkdir(exist_ok=True)
    filename = f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    out_path = reports_dir / filename
    out_path.write_text(report_text)
    return out_path


# ---------------------------------------------------------------------------
# Email alerting (credentials come ONLY from .env)
# ---------------------------------------------------------------------------

def send_email_alert(subject: str, body: str) -> bool:
    smtp_host = os.getenv("SMTP_HOST")
    smtp_port = os.getenv("SMTP_PORT")
    smtp_user = os.getenv("SMTP_USER")
    smtp_password = os.getenv("SMTP_PASSWORD")
    alert_to = os.getenv("ALERT_EMAIL_TO")

    missing = [name for name, val in [
        ("SMTP_HOST", smtp_host), ("SMTP_PORT", smtp_port),
        ("SMTP_USER", smtp_user), ("SMTP_PASSWORD", smtp_password),
        ("ALERT_EMAIL_TO", alert_to),
    ] if not val]

    if missing:
        print(f"[email] Skipped: missing .env variable(s): {', '.join(missing)}")
        return False

    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = smtp_user
    msg["To"] = alert_to

    try:
        with smtplib.SMTP(smtp_host, int(smtp_port)) as server:
            server.starttls()
            server.login(smtp_user, smtp_password)
            server.sendmail(smtp_user, [alert_to], msg.as_string())
        print(f"[email] Alert sent to {alert_to}")
        return True
    except Exception as e:
        print(f"[email] Failed to send alert: {e}")
        return False


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Ops Data Guardian - automated data validation & alerting")
    parser.add_argument("--input", required=True, help="Path to the operational CSV file to validate")
    parser.add_argument("--config", default=str(BASE_DIR / "config.yaml"), help="Path to config.yaml")
    parser.add_argument("--reports-dir", default=str(BASE_DIR / "reports"), help="Directory to write reports to")
    parser.add_argument("--send-email", action="store_true", help="Send an email alert if critical issues are found")
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"ERROR: input file not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    cfg = load_config(Path(args.config))

    try:
        df = pd.read_csv(input_path)
    except Exception as e:
        print(f"ERROR: could not read CSV: {e}", file=sys.stderr)
        sys.exit(1)

    results = run_validations(df, cfg)
    report_text = build_markdown_report(str(input_path), df, results)
    out_path = save_report(report_text, Path(args.reports_dir))

    print(report_text)
    print(f"\nReport saved to: {out_path}")

    critical = [r for r in results if not r.passed and r.severity == "critical"]
    if critical and args.send_email:
        subject = f"🔴 Ops Data Guardian ALERT: {len(critical)} critical issue(s) in {input_path.name}"
        send_email_alert(subject, report_text)
    elif critical:
        print("\n[email] Critical issues found but --send-email not set; skipping email.")

    # Exit non-zero on critical issues so this can be used in a cron/CI pipeline
    sys.exit(1 if critical else 0)


if __name__ == "__main__":
    main()

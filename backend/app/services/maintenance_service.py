"""
Maintenance Intelligence service.

Given rows parsed from an uploaded maintenance-log CSV, this module:
  1. Detects recurring failures per (equipment, failure_type)
  2. Scores severity from frequency + downtime
  3. Asks Gemini for a root-cause hypothesis + recommendation
     (falls back to a rule-based template if no API key is configured)
"""
import logging
from collections import defaultdict
from datetime import date, datetime
from statistics import mean
from typing import List

import pandas as pd

from app.core.config import settings
from app.models.maintenance import MaintenanceLogEntry
from app.services import gemini_client

logger = logging.getLogger(__name__)

# Maps common column-name variants (lowercased) to our canonical schema field.
_COLUMN_ALIASES = {
    "equipment_id": ["equipment_id", "equipment id", "asset_id", "asset id", "tag", "equipment tag"],
    "equipment_name": ["equipment_name", "equipment name", "asset_name", "asset name", "equipment"],
    "log_date": ["log_date", "date", "failure_date", "event_date", "reported_date"],
    "failure_type": ["failure_type", "failure type", "issue_type", "fault_type", "problem"],
    "description": ["description", "notes", "details", "issue_description"],
    "technician": ["technician", "engineer", "assigned_to", "performed_by"],
    "downtime_hours": ["downtime_hours", "downtime (hrs)", "downtime", "hours_lost"],
    "action_taken": ["action_taken", "action taken", "resolution", "repair_action"],
}


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    lower_map = {c.lower().strip(): c for c in df.columns}
    rename_map = {}
    for canonical, variants in _COLUMN_ALIASES.items():
        for variant in variants:
            if variant in lower_map:
                rename_map[lower_map[variant]] = canonical
                break
    return df.rename(columns=rename_map)


def parse_maintenance_csv(csv_path) -> pd.DataFrame:
    """Reads a maintenance-log CSV and normalizes it to our canonical column set."""
    df = pd.read_csv(csv_path)
    df = _normalize_columns(df)

    required = ["equipment_id", "equipment_name", "log_date", "failure_type"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(
            f"Maintenance log is missing required column(s): {', '.join(missing)}. "
            f"Expected at least: equipment_id, equipment_name, log_date/date, failure_type."
        )

    for optional, default in [
        ("description", ""), ("technician", ""), ("downtime_hours", 0.0), ("action_taken", ""),
    ]:
        if optional not in df.columns:
            df[optional] = default

    df["log_date"] = pd.to_datetime(df["log_date"], errors="coerce").dt.date
    df = df.dropna(subset=["log_date", "equipment_id", "failure_type"])
    df["downtime_hours"] = pd.to_numeric(df["downtime_hours"], errors="coerce").fillna(0.0)
    return df


def rows_to_entries(df: pd.DataFrame, document_id: str | None) -> list[MaintenanceLogEntry]:
    entries = []
    for _, row in df.iterrows():
        entries.append(MaintenanceLogEntry(
            document_id=document_id,
            equipment_id=str(row["equipment_id"]),
            equipment_name=str(row["equipment_name"]),
            log_date=row["log_date"],
            failure_type=str(row["failure_type"]),
            description=str(row.get("description", "") or ""),
            technician=str(row.get("technician", "") or ""),
            downtime_hours=float(row.get("downtime_hours", 0.0) or 0.0),
            action_taken=str(row.get("action_taken", "") or ""),
        ))
    return entries

# A pattern needs at least this many occurrences of the same failure type
# on the same equipment to be flagged as "recurring".
MIN_OCCURRENCES_FOR_PATTERN = 2


def detect_patterns(entries: List[MaintenanceLogEntry]) -> list[dict]:
    """
    Groups log entries by (equipment_id, failure_type) and returns a list of
    raw pattern dicts (before AI enrichment) for every group that recurs.
    """
    groups: dict[tuple, list[MaintenanceLogEntry]] = defaultdict(list)
    for e in entries:
        key = (e.equipment_id, e.failure_type.strip().lower())
        groups[key].append(e)

    patterns = []
    for (equipment_id, failure_type), rows in groups.items():
        if len(rows) < MIN_OCCURRENCES_FOR_PATTERN:
            continue
        rows_sorted = sorted(rows, key=lambda r: r.log_date)
        dates = [r.log_date for r in rows_sorted]
        gaps = [(dates[i + 1] - dates[i]).days for i in range(len(dates) - 1)]
        avg_gap = mean(gaps) if gaps else 0.0
        total_downtime = sum(r.downtime_hours for r in rows_sorted)

        patterns.append({
            "equipment_id": equipment_id,
            "equipment_name": rows_sorted[0].equipment_name,
            "failure_type": rows_sorted[0].failure_type,
            "occurrence_count": len(rows_sorted),
            "total_downtime_hours": round(total_downtime, 1),
            "avg_days_between_failures": round(avg_gap, 1),
            "first_seen": dates[0],
            "last_seen": dates[-1],
            "severity": _score_severity(len(rows_sorted), total_downtime, avg_gap),
            "descriptions": [r.description for r in rows_sorted if r.description],
            "actions_taken": [r.action_taken for r in rows_sorted if r.action_taken],
        })

    patterns.sort(key=lambda p: (_SEVERITY_RANK[p["severity"]], p["occurrence_count"]), reverse=True)
    return patterns


_SEVERITY_RANK = {"low": 0, "medium": 1, "high": 2, "critical": 3}


def _score_severity(occurrences: int, total_downtime: float, avg_gap_days: float) -> str:
    """Simple, explainable rule-based severity scoring."""
    score = 0
    if occurrences >= 5:
        score += 3
    elif occurrences >= 3:
        score += 2
    else:
        score += 1

    if total_downtime >= 40:
        score += 3
    elif total_downtime >= 15:
        score += 2
    else:
        score += 1

    if 0 < avg_gap_days <= 30:
        score += 2  # failing again within a month is a bad sign
    elif 0 < avg_gap_days <= 90:
        score += 1

    if score >= 7:
        return "critical"
    if score >= 5:
        return "high"
    if score >= 3:
        return "medium"
    return "low"


RCA_PROMPT_TEMPLATE = """You are a maintenance reliability engineer analyzing recurring equipment failures.

Equipment: {equipment_name} ({equipment_id})
Failure type: {failure_type}
Occurrences: {occurrence_count} times between {first_seen} and {last_seen}
Average days between failures: {avg_gap} days
Total downtime caused: {total_downtime} hours

Past failure descriptions:
{descriptions}

Past actions taken:
{actions}

Based ONLY on the information above, respond in exactly this format:
ROOT CAUSE: <one to two sentences, the most likely underlying cause>
RECOMMENDATION: <one to two sentences, a concrete next maintenance action>
"""


def enrich_pattern_with_ai(pattern: dict) -> dict:
    """Adds root_cause + recommendation to a pattern dict, using Gemini if available."""
    prompt = RCA_PROMPT_TEMPLATE.format(
        equipment_name=pattern["equipment_name"],
        equipment_id=pattern["equipment_id"],
        failure_type=pattern["failure_type"],
        occurrence_count=pattern["occurrence_count"],
        first_seen=pattern["first_seen"],
        last_seen=pattern["last_seen"],
        avg_gap=pattern["avg_days_between_failures"],
        total_downtime=pattern["total_downtime_hours"],
        descriptions="\n".join(f"- {d}" for d in pattern["descriptions"][:6]) or "- (none recorded)",
        actions="\n".join(f"- {a}" for a in pattern["actions_taken"][:6]) or "- (none recorded)",
    )

    try:
        raw = gemini_client.generate_text(
            prompt,
            temperature=0.2,
            max_output_tokens=300,
        )

        root_cause, recommendation = _parse_rca_response(raw)

        pattern["root_cause"] = root_cause
        pattern["recommendation"] = recommendation
        pattern["ai_generated"] = True

    except Exception as e:
        logger.warning(
            "Gemini unavailable (%s). Using rule-based RCA instead.",
            e,
        )

        pattern["root_cause"], pattern["recommendation"] = _rule_based_rca(pattern)
        pattern["ai_generated"] = False

    return pattern

def _parse_rca_response(raw: str) -> tuple[str, str]:
    root_cause, recommendation = "", ""
    for line in raw.splitlines():
        line = line.strip()
        if line.upper().startswith("ROOT CAUSE:"):
            root_cause = line.split(":", 1)[1].strip()
        elif line.upper().startswith("RECOMMENDATION:"):
            recommendation = line.split(":", 1)[1].strip()
    if not root_cause:
        root_cause = raw.strip()[:300]
    if not recommendation:
        recommendation = "Schedule an inspection to confirm root cause before the next duty cycle."
    return root_cause, recommendation


def rule_based_rca(pattern: dict) -> tuple[str, str]:
    """Public alias of _rule_based_rca for use outside this module (e.g. API layer)."""
    return _rule_based_rca(pattern)


def _rule_based_rca(pattern: dict) -> tuple[str, str]:
    """Fallback used only when GEMINI_API_KEY is not configured."""
    root_cause = (
        f"{pattern['equipment_name']} has recorded {pattern['occurrence_count']} "
        f"'{pattern['failure_type']}' events roughly every {pattern['avg_days_between_failures']:.0f} days, "
        f"indicating the current maintenance interval or spare-part spec is likely insufficient."
    )
    recommendation = (
        f"Shorten the preventive maintenance interval for {pattern['equipment_name']} and audit whether "
        f"OEM-specified parts/procedures were used in the last {pattern['occurrence_count']} repairs."
    )
    return root_cause, recommendation

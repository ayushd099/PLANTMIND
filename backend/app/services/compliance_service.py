"""
Compliance Intelligence service.

Hybrid approach (as specified in the brief):
  - Rule-based keyword matching decides whether each checklist item is
    present in the uploaded SOP/safety document text (fast, deterministic,
    always available even with zero API calls).
  - Gemini is used only for the higher-level narrative: summarizing what's
    missing and why it matters. If no API key is set, a template-based
    summary is generated instead so the feature still fully works.
"""
import json
import logging
import re
from pathlib import Path
from typing import List

from app.services import gemini_client

logger = logging.getLogger(__name__)

CHECKLIST_DIR = Path(__file__).resolve().parent.parent / "data" / "checklists"


def list_checklists() -> List[dict]:
    out = []
    for f in CHECKLIST_DIR.glob("*.json"):
        data = json.loads(f.read_text(encoding="utf-8"))
        categories = sorted({item["category"] for item in data["items"]})
        out.append({
            "name": data["name"],
            "display_name": data["display_name"],
            "item_count": len(data["items"]),
            "categories": categories,
        })
    return out


def load_checklist(name: str) -> dict:
    path = CHECKLIST_DIR / f"{name}.json"
    if not path.exists():
        raise FileNotFoundError(f"Checklist '{name}' not found")
    return json.loads(path.read_text(encoding="utf-8"))


def evaluate_document(document_text: str, checklist_name: str = "general_industrial_safety") -> dict:
    """
    Runs every checklist item against the document text and returns a full
    report dict (score, item-by-item results, ai_summary).
    """
    checklist = load_checklist(checklist_name)
    text_lower = document_text.lower()

    results = []
    for item in checklist["items"]:
        is_present, confidence, snippet = _match_item(text_lower, document_text, item["keywords"])
        results.append({
            "category": item["category"],
            "requirement": item["requirement"],
            "is_present": is_present,
            "confidence": confidence,
            "evidence_snippet": snippet,
            "severity_if_missing": item["severity_if_missing"],
        })

    total = len(results)
    present = sum(1 for r in results if r["is_present"])
    missing = total - present
    score = round((present / total) * 100, 1) if total else 0.0

    ai_summary = _generate_summary(results, score, checklist["display_name"])

    return {
        "checklist_name": checklist_name,
        "compliance_score": score,
        "total_items": total,
        "items_present": present,
        "items_missing": missing,
        "ai_summary": ai_summary,
        "items": results,
    }


def _match_item(text_lower: str, original_text: str, keywords: List[str]) -> tuple[bool, float, str]:
    hits = 0
    first_match_span = None
    for kw in keywords:
        idx = text_lower.find(kw.lower())
        if idx != -1:
            hits += 1
            if first_match_span is None:
                first_match_span = (idx, idx + len(kw))

    if hits == 0:
        return False, 0.0, ""

    confidence = min(1.0, hits / max(1, len(keywords) * 0.4))  # partial keyword coverage still counts
    start, end = first_match_span
    ctx_start = max(0, start - 60)
    ctx_end = min(len(original_text), end + 60)
    snippet = original_text[ctx_start:ctx_end].strip()
    snippet = re.sub(r"\s+", " ", snippet)
    return True, round(confidence, 2), snippet


SUMMARY_PROMPT_TEMPLATE = """You are a plant safety/quality auditor. Below is the result of comparing an
uploaded SOP/safety document against a standard checklist named "{checklist_name}".

Compliance score: {score}%
Items present: {present}/{total}

Missing items (with severity):
{missing_list}

In 3-5 sentences, summarize the compliance posture of this document and the priority order
in which the missing items should be fixed. Be specific and practical.
"""


def _generate_summary(results: list[dict], score: float, checklist_display_name: str) -> str:
    missing_items = [r for r in results if not r["is_present"]]

    missing_list = "\n".join(
        f"- [{r['severity_if_missing'].upper()}] {r['requirement']} ({r['category']})"
        for r in missing_items
    ) or "- None, all checklist items were found."

    if not missing_items:
        return (
            f"This document satisfies all {len(results)} checklist items "
            f"({score}%). No gaps detected."
        )

    prompt = SUMMARY_PROMPT_TEMPLATE.format(
        checklist_name=checklist_display_name,
        score=score,
        present=len(results) - len(missing_items),
        total=len(results),
        missing_list=missing_list,
    )

    try:
        return gemini_client.generate_text(
            prompt,
            temperature=0.25,
            max_output_tokens=350,
        )

    except Exception as e:
        logger.warning(
            "Gemini unavailable (%s). Using rule-based compliance summary.",
            e,
        )

        return _rule_based_summary(missing_items, score)

def _rule_based_summary(missing_items: list[dict], score: float) -> str:
    critical = [m for m in missing_items if m["severity_if_missing"] == "critical"]
    high = [m for m in missing_items if m["severity_if_missing"] == "high"]
    parts = [f"This document scores {score}% against the checklist with {len(missing_items)} item(s) missing."]
    if critical:
        parts.append(
            "Critical priority: " + "; ".join(m["requirement"] for m in critical) + "."
        )
    if high:
        parts.append(
            "High priority: " + "; ".join(m["requirement"] for m in high) + "."
        )
    parts.append("Address critical and high-severity gaps before the next audit cycle.")
    return " ".join(parts)

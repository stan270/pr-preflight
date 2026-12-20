"""Verdict aggregation and text / JSON rendering.

Verdict priority: STOP > UNCLEAR > FIX-FIRST > GO.

Exit codes: GO=0, FIX-FIRST=2, STOP=3, UNCLEAR=4.
"""

from __future__ import annotations

import json
import sys
from typing import Any

EXIT_CODES = {
    "GO": 0,
    "FIX-FIRST": 2,
    "STOP": 3,
    "UNCLEAR": 4,
}

VERDICT_PRIORITY = {"STOP": 0, "UNCLEAR": 1, "FIX-FIRST": 2, "GO": 3}


def aggregate(policy_result: dict, duplicates_result: dict, evidence_result: dict) -> dict[str, Any]:
    """Aggregate the three checks into a single verdict.

    Returns a dict with keys:
        verdict, exit_code, checks, reasons, warnings
    """
    # Collect per-check status contributions.
    check_statuses: dict[str, str] = {}
    reasons: list[str] = []
    warnings: list[str] = []

    # Policy
    policy_status = policy_result.get("verdict", "UNCLEAR")
    check_statuses["policy"] = policy_status
    reasons.extend([f"[policy] {r}" for r in policy_result.get("reasons", [])])

    # Duplicates
    dup_status = duplicates_result.get("status", "UNCLEAR")
    check_statuses["duplicates"] = dup_status
    if duplicates_result.get("unverifiable"):
        reasons.append("[duplicates] issue/duplicates check is unverifiable.")
    reasons.extend([f"[duplicates] {r}" for r in duplicates_result.get("reasons", [])])
    warnings.extend([f"[duplicates] {w}" for w in duplicates_result.get("warnings", [])])

    # Evidence
    evidence_status = "GO" if evidence_result.get("all_filled") else "FIX-FIRST"
    check_statuses["evidence"] = evidence_status
    for missing in evidence_result.get("missing", []):
        reasons.append(f"[evidence] missing slot: {missing}")

    # Aggregate verdict by priority.
    verdict = "GO"
    for v in ("STOP", "UNCLEAR", "FIX-FIRST", "GO"):
        if v in check_statuses.values():
            verdict = v
            break

    return {
        "verdict": verdict,
        "exit_code": EXIT_CODES[verdict],
        "checks": {
            "policy": {
                "status": policy_status,
                "tier": policy_result.get("tier", ""),
                "source": policy_result.get("source", ""),
                "reasons": policy_result.get("reasons", []),
            },
            "duplicates": {
                "status": dup_status,
                "stop_links": duplicates_result.get("stop_links", []),
                "warnings": duplicates_result.get("warnings", []),
                "reasons": duplicates_result.get("reasons", []),
            },
            "evidence": {
                "status": evidence_status,
                "missing": evidence_result.get("missing", []),
                "path": evidence_result.get("path", "evidence.md"),
            },
        },
        "reasons": reasons,
        "warnings": warnings,
    }


def render_text(result: dict[str, Any], repo: str, issue_number: int) -> str:
    """Render a human-readable text report."""
    lines: list[str] = []
    lines.append("=" * 60)
    lines.append(f"pr-preflight report for {repo}#{issue_number}")
    lines.append("=" * 60)
    lines.append(f"Verdict: {result['verdict']}  (exit code {result['exit_code']})")
    lines.append("")

    checks = result.get("checks", {})
    for section in ("policy", "duplicates", "evidence"):
        check = checks.get(section, {})
        status = check.get("status", "?")
        lines.append(f"--- {section.title()} ---")
        lines.append(f"status: {status}")
        if section == "policy":
            tier = check.get("tier", "")
            source = check.get("source", "")
            if tier:
                lines.append(f"tier: {tier}")
            if source:
                lines.append(f"source: {source}")
            for r in check.get("reasons", []):
                lines.append(f"  - {r}")
        elif section == "duplicates":
            for r in check.get("reasons", []):
                lines.append(f"  - {r}")
            for w in check.get("warnings", []):
                lines.append(f"  warning: {w}")
            for link in check.get("stop_links", []):
                lines.append(f"  stop link: {link}")
        elif section == "evidence":
            for m in check.get("missing", []):
                lines.append(f"  missing: {m}")
            lines.append(f"path: {check.get('path', 'evidence.md')}")
        lines.append("")

    if result.get("warnings"):
        lines.append("Warnings:")
        for w in result["warnings"]:
            lines.append(f"  - {w}")
        lines.append("")

    if result.get("reasons"):
        lines.append("Reasons:")
        for r in result["reasons"]:
            lines.append(f"  - {r}")

    lines.append("")
    return "\n".join(lines)


def render_json(result: dict[str, Any], repo: str, issue_number: int) -> str:
    """Render the result as JSON."""
    payload = {
        "repo": repo,
        "issue": issue_number,
        "verdict": result["verdict"],
        "exit_code": result["exit_code"],
        "checks": result["checks"],
        "reasons": result["reasons"],
        "warnings": result["warnings"],
    }
    return json.dumps(payload, indent=2)


def print_report(result: dict[str, Any], repo: str, issue_number: int, json_mode: bool = False) -> int:
    """Print the report and return the exit code."""
    if json_mode:
        print(render_json(result, repo, issue_number))
    else:
        print(render_text(result, repo, issue_number))
    return result["exit_code"]


def main_exit(code: int) -> int:
    """Exit helper (kept for symmetry with cli)."""
    return code

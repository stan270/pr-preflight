"""Policy lookup: bundled registry plus conservative remote classification.

The bundled registry (``data/policy_registry.json``) maps ``owner/name`` to an
AI-policy tier.  On a registry miss, the tool fetches the repo's
CONTRIBUTING / AI_POLICY / AGENTS.md / PR-template files and classifies them
with keyword rules.  Unknown is conservative: it never renders as allowed.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any, Optional

# Tier strings
BANNED = "banned"
HUMAN_REVIEW = "human-review"
DISCLOSURE = "disclosure"
NONE = "none"
UNKNOWN = "unknown"

# Policy-file paths fetched on a registry miss, in priority order.
POLICY_FILES = [
    "CONTRIBUTING.md",
    "AI_POLICY.md",
    "AGENTS.md",
    ".github/PULL_REQUEST_TEMPLATE.md",
    ".github/pull_request_template.md",
]

# Verdict contribution per tier.
TIER_VERDICT = {
    BANNED: "STOP",
    UNKNOWN: "UNCLEAR",
    HUMAN_REVIEW: "FIX-FIRST",
    DISCLOSURE: "GO",
    NONE: "GO",
}

# --------------------------------------------------------------------------- #
# keyword-signal rule sets (lowercase matching)
# --------------------------------------------------------------------------- #

BANNED_SIGNALS = [
    "no ai-generated",
    "ai-generated content is not allowed",
    "do not use ai",
    "ai contributions are not accepted",
    "no llm-generated",
]

HUMAN_REVIEW_SIGNALS = [
    "human review",
    "review every line",
    "written by a human",
    "you must be able to explain every line",
]

DISCLOSURE_SIGNALS = [
    "disclose",
    "ai-assisted",
    "ai-assisted:",
    "ai disclosure",
]


def _load_registry() -> list[dict[str, Any]]:
    """Load the bundled policy registry JSON."""
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "data", "policy_registry.json")
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    repos = data.get("repos", [])
    if not isinstance(repos, list):
        return []
    return repos


_REGISTRY: Optional[dict[str, dict[str, Any]]] = None


def _registry_index() -> dict[str, dict[str, Any]]:
    """Case-insensitive index of repo -> registry entry."""
    global _REGISTRY
    if _REGISTRY is None:
        _REGISTRY = {}
        for entry in _load_registry():
            repo = entry.get("repo", "")
            if isinstance(repo, str) and repo:
                _REGISTRY[repo.lower()] = entry
    return _REGISTRY


def lookup_tier(repo: str) -> Optional[dict[str, Any]]:
    """Return the registry entry for ``repo`` (case-insensitive), or None."""
    return _registry_index().get(repo.strip().lower())


# --------------------------------------------------------------------------- #
# remote classification
# --------------------------------------------------------------------------- #

def _window_contains(text: str, anchor: str, target: str, window: int = 120) -> bool:
    """True if ``target`` appears within ``window`` chars of ``anchor``."""
    idx = text.find(anchor)
    if idx == -1:
        return False
    segment = text[max(0, idx - window) : idx + len(anchor) + window]
    return target in segment


def _has_signal(text: str, signals: list[str]) -> bool:
    lowered = text.lower()
    return any(sig in lowered for sig in signals)


def _classify_text(text: str) -> str:
    """Classify a single policy file's text.  Returns a tier or "none"."""
    lowered = text.lower()

    # banned signals (exact phrases)
    if _has_signal(lowered, BANNED_SIGNALS):
        return BANNED
    # "prohibit" within a window of ai/llm/generative
    if "prohibit" in lowered and _window_contains(lowered, "prohibit", "ai", 100):
        return BANNED
    if "prohibit" in lowered and _window_contains(lowered, "prohibit", "llm", 100):
        return BANNED
    if "prohibit" in lowered and _window_contains(lowered, "prohibit", "generative", 100):
        return BANNED

    # human-review signals near ai context
    if _has_signal(lowered, HUMAN_REVIEW_SIGNALS):
        # require ai context nearby to avoid false positives
        if "ai" in lowered or "llm" in lowered or "generative" in lowered:
            return HUMAN_REVIEW

    # disclosure signals
    if _has_signal(lowered, DISCLOSURE_SIGNALS):
        if "ai" in lowered or "llm" in lowered:
            return DISCLOSURE

    return NONE


def classify_remote(client, repo: str) -> tuple[str, str]:
    """Classify a repo remotely by fetching policy files.

    Returns ``(tier, source)``.  ``source`` is a human-readable note about
    which file drove the decision.
    """
    signals_found: list[tuple[str, str]] = []  # (tier, file)
    any_file_present = False

    for path in POLICY_FILES:
        try:
            text = client.get_file(repo, path)
        except Exception:
            # A transient failure fetching one file: skip it.
            continue
        if text is None:
            continue
        any_file_present = True
        tier = _classify_text(text)
        if tier != NONE:
            signals_found.append((tier, path))

    if not any_file_present:
        return UNKNOWN, "no policy files found"

    if not signals_found:
        return NONE, "policy files present but no AI-policy signals"

    # Priority when signals conflict: banned > human-review > disclosure.
    priority = {BANNED: 0, HUMAN_REVIEW: 1, DISCLOSURE: 2}
    signals_found.sort(key=lambda item: priority.get(item[0], 99))
    top_tier = signals_found[0][0]
    top_source = ", ".join(path for _, path in signals_found)
    return top_tier, top_source


# --------------------------------------------------------------------------- #
# public API
# --------------------------------------------------------------------------- #

def classify(repo: str, client) -> dict[str, Any]:
    """Classify ``repo``'s AI policy.

    Returns a dict with keys:
        tier, verdict, source, reasons, note
    """
    entry = lookup_tier(repo)
    if entry is not None:
        tier = entry.get("tier", UNKNOWN)
        source = entry.get("source", "bundled registry")
        note = entry.get("note", "")
        verdict = TIER_VERDICT.get(tier, "UNCLEAR")
        reasons: list[str] = []
        if tier == BANNED:
            reasons.append("Registry lists this repo as banned: AI/Agent contributions not allowed.")
        elif tier == HUMAN_REVIEW:
            reasons.append(
                "Registry lists this repo as human-review: requires human review and "
                "human-written submission text before submitting."
            )
        elif tier == DISCLOSURE:
            reasons.append(
                "Registry lists this repo as disclosure: mark AI-assisted contributions per repo policy."
            )
            if note:
                reasons.append(f"Note: {note}")
        else:
            reasons.append("Registry lists this repo as having no AI policy.")
        return {
            "tier": tier,
            "verdict": verdict,
            "source": source,
            "reasons": reasons,
            "note": note,
        }

    # Registry miss: classify remotely and conservatively.
    tier, source = classify_remote(client, repo)
    verdict = TIER_VERDICT.get(tier, "UNCLEAR")
    reasons = []
    if tier == UNKNOWN:
        reasons.append("No AI-policy files found; unknown tier is never treated as allowed.")
    elif tier == NONE:
        reasons.append("Policy files fetched but contain no AI-policy signals.")
    else:
        reasons.append(f"Remote classification signals: {tier} ({source}).")
    return {
        "tier": tier,
        "verdict": verdict,
        "source": source,
        "reasons": reasons,
        "note": "",
    }

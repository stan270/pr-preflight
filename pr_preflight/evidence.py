"""Evidence pack verification.

An evidence pack is a local Markdown file with exactly four slot headings:

    ## Reproduction (before)
    ## Fix summary
    ## Baseline tests
    ## Patched tests

A slot is filled iff its section body (until the next ``## `` heading or EOF)
contains at least one non-empty line that is not an HTML comment and not a
placeholder token (TODO / TBD / N/A alone / "...").
"""

from __future__ import annotations

import os
from typing import Optional

SLOTS = [
    "Reproduction (before)",
    "Fix summary",
    "Baseline tests",
    "Patched tests",
]

TEMPLATE = """# Evidence pack

## Reproduction (before)
<!-- Describe how to reproduce the problem before the fix: steps, commands, errors observed. -->

## Fix summary
<!-- Summarize what the fix changes and why. Keep it to the point. -->

## Baseline tests
<!-- Record the test run before the fix: command, output, pass/fail. -->

## Patched tests
<!-- Record the test run after the fix: command, output, pass/fail. -->
"""

PLACEHOLDER_TOKENS = {"todo", "tbd", "n/a", "na", "..."}


def _line_is_placeholder(line: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return True
    # HTML comment lines are placeholders.
    if stripped.startswith("<!--") or stripped.startswith("-->"):
        return True
    if stripped.lower() in PLACEHOLDER_TOKENS:
        return True
    return False


def check_evidence(path: str) -> dict:
    """Check an evidence file's four slots.

    Returns a dict with keys:
        filled: dict[slot_name, bool]
        missing: list[str]  # slot names that are not filled
        all_filled: bool
    """
    filled = {slot: False for slot in SLOTS}
    missing: list[str] = []

    if not os.path.exists(path):
        return {
            "filled": filled,
            "missing": list(SLOTS),
            "all_filled": False,
            "path": path,
            "exists": False,
        }

    with open(path, "r", encoding="utf-8") as fh:
        content = fh.read()

    # Split into sections by `## ` headings.
    # Keep track of which heading each body belongs to.
    current_slot: Optional[str] = None
    for raw_line in content.splitlines():
        line = raw_line.rstrip("\n")
        stripped = line.strip()
        if stripped.startswith("## "):
            heading = stripped[3:].strip()
            # Normalize: only exact slot headings count.
            if heading in SLOTS:
                current_slot = heading
            else:
                current_slot = None
            continue
        if current_slot is not None and not _line_is_placeholder(line):
            filled[current_slot] = True

    for slot in SLOTS:
        if not filled[slot]:
            missing.append(slot)

    return {
        "filled": filled,
        "missing": missing,
        "all_filled": len(missing) == 0,
        "path": path,
        "exists": True,
    }


def create_evidence_template(path: str) -> None:
    """Write the evidence.md template if the file does not exist."""
    if os.path.exists(path):
        return
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(TEMPLATE)

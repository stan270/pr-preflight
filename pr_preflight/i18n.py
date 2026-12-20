"""Human-facing message table for pr-preflight.

``en`` is the master table; ``zh`` is a complete translation of every key.
Machine-readable values (tier names, verdict enums, statuses, exit codes,
--json keys and enum values) stay English and are never localized here.
Only human-readable text is translated.

Usage::

    from .i18n import t
    t("zh", "report.title", repo="owner/name", issue=5)
"""

from __future__ import annotations

import os
from typing import Optional, Sequence

# --------------------------------------------------------------------------- #
# Language registry
# --------------------------------------------------------------------------- #

LANGUAGES = ("en", "zh")
DEFAULT_LANG = "en"

# --------------------------------------------------------------------------- #
# Master English message table (every key must also exist in "zh")
# --------------------------------------------------------------------------- #

EN = {
    # --- CLI ---
    "cli.description": "Contributor-side pre-submission checks for GitHub PRs.",
    "cli.check_help": "run policy / duplicates / evidence checks",
    "cli.repo_help": "repository in owner/name form",
    "cli.issue_help": "issue number (positive integer)",
    "cli.keywords_help": "comma-separated extra search keywords",
    "cli.evidence_help": "path to the evidence pack file (default: evidence.md)",
    "cli.json_help": "emit JSON output instead of text",
    "cli.lang_help": 'interface language: "en" or "zh" (default: en)',
    # --- Report (plain text) ---
    "report.title": "pr-preflight report for {repo}#{issue}",
    "report.verdict": "Verdict: {verdict}  (exit code {exit_code})",
    "report.section_policy": "--- Policy ---",
    "report.section_duplicates": "--- Duplicates ---",
    "report.section_evidence": "--- Evidence ---",
    "report.status": "status: {status}",
    "report.tier": "tier: {tier}",
    "report.source": "source: {source}",
    "report.bullet": "  - {text}",
    "report.warning_line": "  warning: {warning}",
    "report.stop_link": "  stop link: {link}",
    "report.missing": "  missing: {missing}",
    "report.path": "path: {path}",
    "report.warnings_header": "Warnings:",
    "report.reasons_header": "Reasons:",
    "report.prefix_policy": "[policy]",
    "report.prefix_duplicates": "[duplicates]",
    "report.prefix_evidence": "[evidence]",
    # --- Verdict reason strings (static skeletons; dynamic values stay English) ---
    "reason.policy.banned": "Registry lists this repo as banned: AI/Agent contributions not allowed.",
    "reason.policy.human_review": "Registry lists this repo as human-review: requires human review and human-written submission text before submitting.",
    "reason.policy.disclosure": "Registry lists this repo as disclosure: mark AI-assisted contributions per repo policy.",
    "reason.policy.none": "Registry lists this repo as having no AI policy.",
    "reason.policy.unknown": "No AI-policy files found; unknown tier is never treated as allowed.",
    "reason.policy.none_signals": "Policy files fetched but contain no AI-policy signals.",
    "reason.policy.remote": "Remote classification signals: {tier} ({source}).",
    "reason.policy.note": "Note: {note}",
    "reason.dup.unverifiable": "issue/duplicates check is unverifiable.",
    "reason.dup.open_pr": "Open PR references this issue: {url}",
    "reason.dup.closed_pr": "Closed/merged PR may duplicate this issue: {url}",
    "reason.dup.open_issue": "Open issue on same topic: {url}",
    "reason.dup.claim": "Claim comment found: {url}",
    "reason.evidence.missing": "missing slot: {missing}",
}

# --------------------------------------------------------------------------- #
# Chinese translation (one entry per EN key)
# --------------------------------------------------------------------------- #

ZH = {
    # --- CLI ---
    "cli.description": "GitHub PR 提交前的贡献者预检查工具。",
    "cli.check_help": "运行政策 / 重复项 / 证据检查",
    "cli.repo_help": "owner/name 形式的仓库",
    "cli.issue_help": "议题编号（正整数）",
    "cli.keywords_help": "逗号分隔的额外搜索关键词",
    "cli.evidence_help": "证据包文件路径（默认：evidence.md）",
    "cli.json_help": "输出 JSON 而非文本",
    "cli.lang_help": '界面语言："en" 或 "zh"（默认：en）',
    # --- Report (plain text) ---
    "report.title": "pr-preflight 检查报告：{repo}#{issue}",
    "report.verdict": "裁定：{verdict}  （退出码 {exit_code}）",
    "report.section_policy": "--- 政策 ---",
    "report.section_duplicates": "--- 重复项 ---",
    "report.section_evidence": "--- 证据 ---",
    "report.status": "状态：{status}",
    "report.tier": "层级：{tier}",
    "report.source": "来源：{source}",
    "report.bullet": "  - {text}",
    "report.warning_line": "  警告：{warning}",
    "report.stop_link": "  阻止链接：{link}",
    "report.missing": "  缺失：{missing}",
    "report.path": "路径：{path}",
    "report.warnings_header": "警告：",
    "report.reasons_header": "理由：",
    "report.prefix_policy": "[政策]",
    "report.prefix_duplicates": "[重复项]",
    "report.prefix_evidence": "[证据]",
    # --- Verdict reason strings ---
    "reason.policy.banned": "该仓库在注册表中列为禁止：不允许 AI/代理投稿。",
    "reason.policy.human_review": "该仓库在注册表中列为人工审核：提交前需要人工审核和人工撰写的提交文本。",
    "reason.policy.disclosure": "该仓库在注册表中列为披露：请按仓库政策标记 AI 辅助的投稿。",
    "reason.policy.none": "该仓库在注册表中列为无 AI 政策。",
    "reason.policy.unknown": "未找到 AI 政策文件；未知层级永不被视为允许。",
    "reason.policy.none_signals": "已获取政策文件，但未发现 AI 政策信号。",
    "reason.policy.remote": "远程分类信号：{tier}（{source}）。",
    "reason.policy.note": "备注：{note}",
    "reason.dup.unverifiable": "议题/重复项检查无法验证。",
    "reason.dup.open_pr": "公开 PR 引用此议题：{url}",
    "reason.dup.closed_pr": "已关闭/合并的 PR 可能重复此议题：{url}",
    "reason.dup.open_issue": "同主题的公开议题：{url}",
    "reason.dup.claim": "发现认领评论：{url}",
    "reason.evidence.missing": "缺失插槽：{missing}",
}

TABLES = {"en": EN, "zh": ZH}

# Every ZH key must exist in EN (complete translation).  Verify at import.
assert set(ZH) == set(EN), "zh table must have exactly the same keys as en table"

# --------------------------------------------------------------------------- #
# Prefix map for translating reason skeletons that end in a dynamic English
# value (URL, slot name, tier, source, note).  The dynamic tail is left as-is
# because it is machine-readable / inherently English.
# --------------------------------------------------------------------------- #

_PREFIX_MAP = [
    ("[policy] Registry lists this repo as banned: AI/Agent contributions not allowed.",
     "[政策] 该仓库在注册表中列为禁止：不允许 AI/代理投稿。"),
    ("[policy] Registry lists this repo as human-review: requires human review and human-written submission text before submitting.",
     "[政策] 该仓库在注册表中列为人工审核：提交前需要人工审核和人工撰写的提交文本。"),
    ("[policy] Registry lists this repo as disclosure: mark AI-assisted contributions per repo policy.",
     "[政策] 该仓库在注册表中列为披露：请按仓库政策标记 AI 辅助的投稿。"),
    ("[policy] Registry lists this repo as having no AI policy.",
     "[政策] 该仓库在注册表中列为无 AI 政策。"),
    ("[policy] No AI-policy files found; unknown tier is never treated as allowed.",
     "[政策] 未找到 AI 政策文件；未知层级永不被视为允许。"),
    ("[policy] Policy files fetched but contain no AI-policy signals.",
     "[政策] 已获取政策文件，但未发现 AI 政策信号。"),
    ("[policy] Remote classification signals: ",
     "[政策] 远程分类信号："),
    ("[policy] Note: ",
     "[政策] 备注："),
    ("[duplicates] issue/duplicates check is unverifiable.",
     "[重复项] 议题/重复项检查无法验证。"),
    ("[duplicates] Open PR references this issue: ",
     "[重复项] 公开 PR 引用此议题："),
    ("[duplicates] Closed/merged PR may duplicate this issue: ",
     "[重复项] 已关闭/合并的 PR 可能重复此议题："),
    ("[duplicates] Open issue on same topic: ",
     "[重复项] 同主题的公开议题："),
    ("[duplicates] Claim comment found: ",
     "[重复项] 发现认领评论："),
    ("[evidence] missing slot: ",
     "[证据] 缺失插槽："),
]


def resolve_lang(argv: Optional[Sequence[str]] = None) -> str:
    """Resolve the effective UI language.

    Order of precedence: explicit ``--lang`` on the command line wins over
    ``PR_PREFLIGHT_LANG``.  An invalid env value falls back to ``en``.  An
    invalid explicit ``--lang`` is returned as-is so argparse (``choices``)
    can reject it with a clean error.
    """
    env = os.environ.get("PR_PREFLIGHT_LANG", "").strip()
    explicit = _scan_lang(argv)
    candidate = explicit if explicit is not None else env
    if not candidate:
        return DEFAULT_LANG
    if candidate in LANGUAGES:
        return candidate
    # Invalid value.
    if explicit is not None:
        return candidate  # let argparse choices reject it
    return DEFAULT_LANG  # invalid env -> en


def _scan_lang(argv: Optional[Sequence[str]]) -> Optional[str]:
    """Scan argv for an explicit ``--lang VALUE`` (no full parse)."""
    if not argv:
        return None
    i = 0
    args = list(argv)
    while i < len(args):
        a = args[i]
        if a == "--lang" and i + 1 < len(args):
            return args[i + 1]
        if a.startswith("--lang="):
            return a.split("=", 1)[1]
        i += 1
    return None


def t(lang: str, key: str, **kwargs) -> str:
    """Translate ``key`` for ``lang`` with optional ``str.format`` kwargs."""
    table = TABLES.get(lang, TABLES[DEFAULT_LANG])
    msg = table.get(key)
    if msg is None:
        msg = TABLES[DEFAULT_LANG].get(key, key)
    if kwargs:
        try:
            return msg.format(**kwargs)
        except (KeyError, IndexError):
            return msg
    return msg


def translate_text(lang: str, text: str) -> str:
    """Translate an already-rendered English human string for plain-text output.

    Exact matches are looked up in the zh table; otherwise the static prefix
    map is applied so dynamic English tails (URLs, slot names, tier, source)
    are left unchanged.  Returns the input unchanged for ``en``.
    """
    if lang == DEFAULT_LANG:
        return text
    table = TABLES["zh"]
    if text in table:
        return table[text]
    for en_pref, zh_pref in _PREFIX_MAP:
        if text.startswith(en_pref):
            return zh_pref + text[len(en_pref):]
    return text

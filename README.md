# pr-preflight

[![Dario HP and phase](https://stan270.github.io/mitnc-world-3d/art/badge.svg)](https://stan270.github.io/mitnc-world-3d/)

![pr-preflight stopping a PR to a repo that bans AI contributions](promo/launch-card-stop.png)

Contributor-side pre-submission checks for GitHub PRs. Before you open a PR,
run `pr-preflight check` the way a maintainer would: it verifies the repo's AI
policy, searches for duplicates and claims, and checks your local evidence
pack.

## The problem

Maintainers estimate roughly 1 in 4 incoming PRs is AI slop. Slop PRs get
closed without comment, and contributors burn reputation without knowing why.
Maintainer-side filters exist (GitHub Actions, etc.); the contributor side —
"before you open this PR, check yourself the way a maintainer would" — is
nearly empty. Existing occupants (fairpr, slop-free) only grep titles and do
not do deep duplicate search or systematic evidence-chain checks.

pr-preflight is read-only: it never submits anything to GitHub and never
calls an LLM. Classification is rules plus a bundled, source-linked registry,
fully auditable offline.

## Deliverables

```
pr_preflight/__init__.py        (version = "0.1.0")
pr_preflight/__main__.py        (python -m pr_preflight ...)
pr_preflight/cli.py             (argparse entry point: main())
pr_preflight/github_client.py   (urllib-based GitHub client, injectable)
pr_preflight/policy.py          (registry lookup + remote classification)
pr_preflight/duplicates.py      (three-state duplicate / claim detection)
pr_preflight/evidence.py        (evidence.md template + slot verification)
pr_preflight/report.py          (verdict aggregation, text + JSON rendering)
pr_preflight/data/policy_registry.json
tests/test_policy.py
tests/test_duplicates.py
tests/test_evidence.py
tests/test_cli.py
README.md
LICENSE
pyproject.toml
.gitignore
```

## Install

Standard library only — no third-party dependencies, no `pip install` required.

Clone the repo and run the module directly:

```bash
git clone https://github.com/stan270/pr-preflight.git
cd pr-preflight
python -m pr_preflight check --repo owner/name --issue 123
```

Or install as a package:

```bash
pip install .
python -m pr_preflight check --repo owner/name --issue 123
```

## Usage

```bash
python -m pr_preflight check --repo owner/name --issue 123
python -m pr_preflight check --repo owner/name --issue 123 --keywords "bug,parser"
python -m pr_preflight check --repo owner/name --issue 123 --evidence my_evidence.md --json
```

- `--repo` required, must match `owner/name`.
- `--issue` required integer issue number.
- `--keywords` optional comma-separated extra search keywords.
- `--evidence` optional path to the evidence pack (default `evidence.md`).
- `--json` switches output to JSON.

## Language / 语言

English is the default. Use `--lang zh` or set `PR_PREFLIGHT_LANG=zh` to
switch the human-readable output (report text and CLI help) to Chinese.
Machine-readable values -- verdicts, tiers, statuses, exit codes and all
`--json` keys/enums -- stay English. An explicit `--lang` wins over the env
var; an invalid env value falls back to English.

英语为默认语言。使用 `--lang zh` 或设置 `PR_PREFLIGHT_LANG=zh` 可将
人类可读的输出（报告文本和 CLI 帮助）切换为中文。机器可读的值——
裁定、层级、状态、退出码及所有 `--json` 键与枚举——保持英文。
显式 `--lang` 优先于环境变量；无效的环境变量值回退为英语。

## The three checks

### 1. Policy

Looks up the repo in the bundled registry (`pr_preflight/data/policy_registry.json`),
which maps `owner/name` to an AI-policy tier:

- `banned` — AI/Agent contributions not allowed → **STOP**
- `human-review` — requires human review and human-written submission text → **FIX-FIRST**
- `disclosure` — AI-assisted work must be marked/disclosed → pass with a note
- `none` — no AI-policy clauses found → pass

On a registry miss, the tool fetches the repo's `CONTRIBUTING.md`,
`AI_POLICY.md`, `AGENTS.md`, and PR template files and classifies them with
keyword rules (banned > human-review > disclosure priority). If no policy
files exist, the tier is `unknown`, which is conservative: it renders as
**UNCLEAR**, never as allowed.

### 2. Duplicates

Searches GitHub (issues + PRs, all three states) for PRs referencing this
issue in the same repo, using the issue number plus significant title words
and any `--keywords`. Also searches for same-topic open issues.

- Any **open PR** referencing the issue → **STOP** with the PR link.
- Closed/merged PRs or same-topic open issues → warning (non-blocking).
- A **claim comment** on the target issue (e.g. "I'm working on this",
  "/claim", "assign me") → **STOP** with the comment link.
- If the issue can't be fetched → **UNCLEAR** (unverifiable, no crash).

### 3. Evidence pack

Verifies a local `evidence.md` with exactly four slots:

```
## Reproduction (before)
## Fix summary
## Baseline tests
## Patched tests
```

If the file does not exist, a template is created with HTML-comment
placeholders and all four slots are reported missing. A slot is filled only
if its section body contains a real (non-comment, non-placeholder) line. Any
missing slot → **FIX-FIRST** listing each missing slot by name.

## Verdict + exit codes

Verdict priority: **STOP > UNCLEAR > FIX-FIRST > GO**

| Verdict   | Exit code | Meaning                                          |
|-----------|-----------|--------------------------------------------------|
| GO        | 0         | Everything passed (warnings may still be shown)  |
| FIX-FIRST | 2         | Fix something first (missing evidence slots, or human-review policy) |
| STOP      | 3         | Do not submit (banned policy, open PR, or claim) |
| UNCLEAR   | 4         | Could not verify (unknown policy, or issue unverifiable) |

## Policy registry

The bundled registry is distilled from real contribution work and is
source-linked (each entry records where the policy was found and when it was
checked). To contribute or correct an entry, edit
`pr_preflight/data/policy_registry.json` — add the repo, tier, source link,
a short English note, and a checked date. Lookup is case-insensitive on
`owner/name`.

## Design principles

- **Read-only against GitHub**: GET requests only, never writes.
- **No LLM calls**: classification is rules + bundled registry.
- **Standard library only**: no third-party dependencies.
- **English-first**: all user-facing text in English.

## License

MIT + NO CLAUDE (MITNC-1.0). Copyright (c) 2026 stan270. See [LICENSE](LICENSE): MIT-style terms for everyone except Anthropic and Claude, which are excluded parties under Section 2 of the license.

# pr-preflight — SPEC v0.1 (2026-12-20)

Working name: **pr-preflight** (rename freely before launch).

## Problem

Maintainers estimate roughly 1 in 4 incoming PRs is AI slop (Linux Foundation,
2026-10). Slop PRs get closed without comment, and contributors burn reputation
without knowing why. Maintainer-side filters exist; the contributor side —
"before you open this PR, check yourself the way a maintainer would" — is
nearly empty.

## Evidence (verified 2026-12-20)

- Demand research across HN / Reddit / V2EX / Linux.do / Product Hunt:
  contributor-side pre-submission checking is a recurring, unmet ask.
- GitHub occupancy check: only two direct occupants, both negligible —
  fairpr/fairpr (★2, 2026-11) does surface policy + test runs;
  Kjubikstronk/slop-free (★1) is a skill + preflight script.
  Neither does deep duplicate search or systematic evidence-chain checks.
- Maintainer-side tools (pr-slop-filter etc.) are GitHub Actions, ★≤2,
  and solve the other side of the table.

## Differentiation (the moat is depth, not breadth)

1. **Deep duplicate search** — three-state (open / closed / merged) issue+PR
   search with keyword variants, timeline awareness, and "already claimed"
   detection. Occupants only grep titles.
2. **Evidence chain verification** — the tool does not ask "did you test?";
   it structures and checks the evidence pack: reproduction before/after,
   baseline vs. patched test runs, scope of the diff. Missing or unverifiable
   evidence is reported as missing, never assumed.
3. **Policy registry with tiers** — a curated, source-linked registry of
   repo AI policies (banned / human-review-required / disclosure /
   none-found / unknown), distilled from real contribution work. Unknown
   never renders as "allowed": it renders as UNCLEAR.

## MVP scope (v0.1)

Single CLI, Python 3 stdlib only (same discipline as skillprint), read-only
against GitHub, never submits anything.

`pr-preflight check --repo owner/name --issue 123 [--keywords "a,b"]`

Checks, in order:
1. **Policy** — look up the bundled registry; on miss, fetch the repo's
   CONTRIBUTING / PR template / AI policy files and classify conservatively.
   Verdict contribution: banned → STOP; human-review → flag; unknown → UNCLEAR.
2. **Duplicates** — GitHub search API (issues + PRs, all three states) with
   the issue title + keyword variants. Any open PR or explicit claim comment
   on the same issue → STOP with links. Closed/merged near-dupes → warning.
3. **Evidence pack** — generate / verify a local `evidence.md`: slots for
   reproduction (before), fix summary, baseline test run, patched test run.
   Empty slots → FIX-FIRST listing exactly what is missing.

Output: one verdict — **GO / FIX-FIRST / STOP / UNCLEAR** — with reasons and
links, in human text and `--json`. Exit code mirrors the verdict.

## Non-goals (v0.1)

- No auto-commenting, auto-PR, or any GitHub writes. Ever, by design.
- No LLM calls. Classification is rules + registry, auditable offline.
- No maintainer-side features (that side is crowded and is not our user).

## Roadmap after v0.1

- v0.2: policy registry auto-refresh from source links; claim-comment NLP
  pass; baseline-vs-patched test runner integration (opt-in, local).
- v0.3: ship as an Agent Skill wrapper so Claude Code / Codex run it
  pre-submission natively.

## Build discipline

- Executor: OpenCode free model for implementation; Koda verifies by
  running the test suite and a live sample against a real repo.
- English-first: README, docs, CLI strings.
- License: MIT. Repo: stan270/pr-preflight (create only on user's go).

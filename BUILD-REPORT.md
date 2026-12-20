# pr-preflight v0.1 — Build Report (2026-12-20)

## Execution chain

- **Decomposition / task authoring / verification:** Koda (coordinator).
- **Implementation:** OpenCode free-model route, in two attempts:
  1. `opencode/deepseek-v4.1-flash-free` (OpenCode CLI v2.5.1) — **failed at
     launch**: the provider's free quota was exhausted. Log head evidence:
     `> build · deepseek-v4.1-flash-free` followed by
     `Error: Free usage limit reached. Connect a provider or subscribe to
     OpenCode Go to keep going, or switch models.` (exit 1, zero files written).
  2. `kilo/kilo-auto/free` (Kilo anonymous gateway via the same OpenCode CLI,
     the standing overflow route for non-sensitive work) — **succeeded**.
     Log head evidence: `> build · kilo-auto/free`, first actions
     `Read SPEC.md` / `Read /tmp/pr-preflight-task.md`; the run wrote all
     files, ran the test suite itself, and exited 0 after ~11.9 minutes.
     Full logs: `/tmp/pr-preflight-opencode.log` (attempt 1),
     `/tmp/pr-preflight-kilo.log` (attempt 2).
- **Independent verification:** Koda re-ran the full test suite, validated the
  registry JSON, audited imports (stdlib only), and ran two live CLI smoke
  tests (see below). Per the task instruction, no escalation to any other
  executor was made; the free-model route completed the work.

## Files delivered

```
SPEC.md                                (pre-existing, authoritative)
pr_preflight/__init__.py               version 0.1.0
pr_preflight/__main__.py               `python -m pr_preflight` entry
pr_preflight/cli.py                    argparse CLI (121 lines)
pr_preflight/github_client.py          urllib GitHub client, injectable (141)
pr_preflight/policy.py                 registry + remote classification (239)
pr_preflight/duplicates.py             three-state dup / claim detection (195)
pr_preflight/evidence.py               evidence.md slots (115)
pr_preflight/report.py                 verdict GO/FIX-FIRST/STOP/UNCLEAR (165)
pr_preflight/data/policy_registry.json 36 entries (13 banned, 3 human-review,
                                       6 disclosure, 14 none), every entry
                                       with source link + note + checked date
tests/_fake.py                         FakeGitHubClient (same interface)
tests/test_policy.py                   registry + remote classification
tests/test_duplicates.py               open PR / claim / warnings
tests/test_evidence.py                 slot filling rules
tests/test_cli.py                      end-to-end verdict scenarios
README.md                              English, usage + verdict/exit-code table
LICENSE                                MIT, Copyright (c) 2026 stan270
pyproject.toml                         setuptools, zero dependencies
.gitignore
```

## Tests — command and actual output

Executor's own run and Koda's independent re-run agree:

```
$ python3 -m unittest discover -s tests
................................
----------------------------------------------------------------------
Ran 32 tests in 0.018s

OK
```

All seven required scenarios are covered: banned registry hit → STOP (exit 3);
open PR referencing the issue → STOP with link; claim comment → STOP;
missing evidence slots → FIX-FIRST listing them; all green → GO (exit 0);
unknown repo → UNCLEAR (exit 4); human-review registry repo → FIX-FIRST.

## Live smoke tests (Koda, read-only, unauthenticated)

1. `check --repo alacritty/alacritty --issue 9132 --json` → **STOP, exit 3**
   (registry: banned, source CONTRIBUTING.md). The duplicates sub-check
   degraded to UNCLEAR in that run because the issue fetch failed
   (unauthenticated rate limiting observed from this host); the STOP verdict
   from policy still dominated, per the priority rules.
2. `check --repo getsotto/sotto --issue 949` (complete evidence pack) →
   **STOP, exit 3**: policy tier `none`, and the duplicates check found a
   real claim comment — ayushgupta704, 2026-12-05, "I'm working on this!"
   (https://github.com/getsotto/sotto/issues/949#issuecomment-7437474471).
   Koda cross-verified the comment through the separate GitHub read-only
   connector: **true positive**, matching the earlier manual scan that had
   flagged sotto#949 as already claimed.

## Not done / open questions

- No GitHub repo created, nothing pushed, no external content posted
  (per task instruction; repo creation is gated on the user's go per SPEC).
- The remote policy classifier uses keyword windows as specified; it has not
  been validated against a broad live sample of unregistered repos — only
  unit tests with fixture texts. Treat remote classification as v0.1-grade.
- Claim detection is pattern-based (v0.3 roadmap already notes an NLP pass);
  patterns are English-only.
- Unauthenticated GitHub rate limits (60/h core, 10/min search) make live
  runs flaky without `GITHUB_TOKEN`; the tool degrades to UNCLEAR rather
  than failing, by design.
- Working name remains `pr-preflight`; SPEC allows renaming before launch.

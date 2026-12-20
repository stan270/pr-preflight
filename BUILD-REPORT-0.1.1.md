# pr-preflight v0.1.1 — Build Report (optional Chinese UI)

Date: 2026-12-20

## Executor chain (as run)

- Route per standing orders: OpenCode free tier first, Kilo free gateway on
  overflow. This run went straight to the Kilo gateway
  (`kilo/kilo-auto/free` via OpenCode v2.5.1, non-interactive, stdin closed),
  because the OpenCode free quota was already exhausted in the v0.1.0 round.
- Log head verified: `> build · kilo-auto/free`. The gateway was slow
  (long pauses between steps, ~15 min wall clock) but completed with a
  final summary; no other executor was substituted.

## What changed

- `pr_preflight/i18n.py` (new): single message table, `en` master + full
  `zh` translation of every key.
- `pr_preflight/cli.py`, `pr_preflight/report.py`: human-facing strings
  routed through the table; new global `--lang {en,zh}` (default `en`)
  with `PR_PREFLIGHT_LANG` env fallback (explicit flag wins; invalid env
  value falls back to `en`).
- Machine-readable surface unchanged: tier names, verdict enums
  (GO / FIX-FIRST / STOP / UNCLEAR), statuses, exit codes, and all
  `--json` keys/values — including reason strings inside JSON — stay
  English. Only plain-text report and help localize.
- `README.md`: new "Language / 语言" section (English primary, one
  Chinese sentence).
- Version bumped to 0.1.1 in `pyproject.toml` and `pr_preflight/__init__.py`.
- Not touched: `SPEC.md`, `pr_preflight/data/policy_registry.json`.
  Stdlib only. Nothing pushed.

## Tests

- Executor's run and independent re-run agree:

```
Ran 38 tests in 0.018s
OK
```

- 32 pre-existing tests: no regressions. 6 new zh tests assert Chinese
  reason text in plain-text output and verdict/exit-code parity with en
  across scenarios (banned STOP→3, human-review FIX-FIRST→2,
  unknown UNCLEAR→4, evidence-missing FIX-FIRST→2).

## Independent smoke checks (coordinator-verified)

- `--lang zh` on alacritty/alacritty#9132: Chinese report text
  （裁定：STOP, --- 政策 ---), enums `STOP` / `banned` stay English,
  exit code 3.
- `PR_PREFLIGHT_LANG=zh` (no flag): same Chinese output.
- `--lang zh --json`: verdict/tier/reason strings remain English.

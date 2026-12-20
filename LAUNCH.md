# Launch kit — pr-preflight v0.1.0 (drafts, nothing posted yet)

Repo: https://github.com/stan270/pr-preflight

## X main post (EN, for @blacfm)

Maintainers say ~1 in 4 incoming PRs now reads as AI slop — and most get closed without a word.

So I built the check I run on myself before opening a PR:

pr-preflight — policy tier of the target repo, three-state duplicate + claim search, and an evidence pack check. Verdict: GO / FIX-FIRST / STOP.

Read-only. Never submits anything.

https://github.com/stan270/pr-preflight

## V2EX 分享创造 (中文)

标题：开 PR 之前先自查一遍：目标仓让不让 AI 贡献、有没有人已经在修、证据齐不齐

正文要点（口语化，忌营销腔）：
- 自己给开源仓提 PR 踩过的坑：仓不收 AI 贡献白写、issue 早被认领、测试证据不全被打回
- 做了个小工具 pr-preflight，提 PR 前跑一遍：政策档位（内置 36 个仓的登记表，带出处）、三态重复+认领搜索、证据包四槽核查
- 给结论 GO / FIX-FIRST / STOP / UNCLEAR；查不到就报 UNCLEAR，不装没事
- 纯 Python 标准库、只读、永不代提交；求试用和反馈，政策登记表欢迎 PR 补充

## Linux.do (中文)

标题同 V2EX 风格，正文更技术向：贴一条真实输出（sotto #949 查出认领评论报 STOP 的 JSON 片段），讲三关实现与注册表来源，邀请补充登记表与报 bug。

## Show HN (EN)

Title: Show HN: pr-preflight – check a PR before you open it (policy, duplicates, evidence)

Body sketch:
- Problem from the contributor's side: slop closures are silent; the checks a maintainer runs are knowable in advance.
- What it does (three checks), what it refuses to do (no writes, no LLM verdicts, unknown = UNCLEAR).
- Registry is curated from real contribution work, source-linked; PRs to extend it welcome.
- Ask: what check would you want before opening a PR?

## Not yet (wait for first feedback)

- awesome-list submission PRs
- Product Hunt launch

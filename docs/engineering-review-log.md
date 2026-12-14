# Independent engineering review log

Purpose: help improve implementation quality and learn from the project without taking over creative development or seeking recognition. Attribute code accurately where provenance or a genuine dependency requires it; otherwise focus on the issue and its solution. Do not rewrite or remove existing attribution or Git history. The repository owner controls design and release decisions.

## 2026-12-14 — initial checkpoint

- Original upstream baseline: `ebdc21579ce08474c454bfefac3eb75e6648b071` (v5.97, 3 December). At latest verified checkpoint, development `914575de4be0228d7a5849e241446b132207c327` (v6.14) is 72 commits ahead; main `30c406c12bad3cee9093a29ca56aaf8b9d47a581` (v6.13); integration `ad3645931e856b3ada30368c7f4a1f925d66d0cd`. Actual upstream branches: `main`, `ccr-e72dc481-u56a0v`, `integration/chin-contributions`.
- Upstream [PR #1](https://github.com/Deadwork1/Test1/pull/1) documents adoption or adaptation of all seven original proposals. Fork PRs #1–7 remained open drafts at last verified checkpoint. Multiplayer protocol exists but is not wired to the game. No need to resubmit adopted work.
- Latest development change [914575d](https://github.com/Deadwork1/Test1/commit/914575d): outlying defensive squads. Static review concerns: competing squad assignments, repeated entity scans. Runtime behavior not tested.
- [Advisory register](engineering-advisory.md) records ENG-001–008, including paused-game updates, release-consistent caching, input cancellation and contexts, AI squad ownership, performance, multiplayer, controllers, settings and save recovery. Register commit `96ef57534f6c8703ffbcd58e90b218cf26d6045e`; optional Claude rule commit `e9b762500fa21b8c54bb3fd8d6548d7e89a0163a`. Both are documentation only. No gameplay changes or runtime validation.
- Upstream already has CLAUDE.md and AGENTS.md. Supplementary rules on the advisory branch are optional guidance only. A separate branch cannot automatically change the owner's active Claude session; adoption requires an explicit reference or incorporation into the relevant working branch.
- Access: upstream repository metadata reports push and triage permissions, but the attempt to create `advisory/engineering-review` directly upstream returned HTTP 403, `Resource not accessible by integration`. No upstream changes made. Await an actual change in integration access before retrying; do not bypass the restriction.

## Continuing reviews

Record only new evidence, actionable findings, independently resolved items or materially changed access. Include date, upstream revision, finding ID, source, evidence, impact, proposed remedy, acceptance checks and validation status. Reuse existing finding IDs; no duplicate reports. Keep code and all upstream branches read-only. Advisory documentation may be maintained on the existing fork advisory branch only; do not change other branches, open PRs/issues, contact the owner, merge or publish without separate authority. Do not use the advisory to override owner instructions. No unnecessary names, branding or credit requests; truthful authorship and dependency references remain intact.

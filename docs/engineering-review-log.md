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

## 2026-12-14 — save envelope follow-up

- Verified all three upstream branch heads unchanged at the initial checkpoint and all seven fork PRs still open drafts; upstream PR #1 remains merged. Ten fork branches enumerated, including the advisory branch. No new gameplay commits, adoption changes or conflicts identified since the checkpoint.
- ENG-008a (high, static defect): valid JSON with missing mapChoice and a truthy game field passes loadSave, then saveLabel throws during showMenu/showContinue before gameLoaded. This is outside the restore exception handler; the fallback suggests a map problem. Existing recovery tests do not cover malformed envelope metadata. Suggested minimal envelope validation, total label formatting, raw-data preservation, invalid resume guard and specific startup regression cases. See advisory register commit [c8cbc12](https://github.com/ChinITRepo/Test1/commit/c8cbc128e1ef5923e3df18ccdb4a1e20c9f89fc9) for exact source references. Static source inspection only; browser reproduction not performed.
- No change to upstream access; no upstream write attempted. Only advisory documentation updated.

## 2026-12-14 — cached route context follow-up

- All three upstream heads and all seven fork PR head revisions remain at the previous verified checkpoint. Upstream PR #1 remains merged; no new gameplay commits or branches, adoption changes or conflicts. Direct REST enumeration returned three upstream and ten fork branches, one upstream PR and seven open fork drafts.
- ENG-005a (medium, static defect): cached waypoint clearance in navigate inherits global P.team from unrelated prior findPath/AI entrance queries. Own/hostile gate shortcut decisions may depend on query order; actual collision logic is separate, so no gate bypass established. Minimal scoped-context correction and regression fixture recorded in [advisory commit 61d780c](https://github.com/ChinITRepo/Test1/commit/61d780c435253113afba7822bba42acc9af8aa73). No runtime reproduction or benchmarks.
- No upstream write attempted. No change in previously known upstream access limitation.

## 2026-12-15 — v6.14 promotion and regression coverage

- Main and development both advanced to `2529c916fca32f43fe8af0bd943b742331d03e42`; eight commits ahead of the previous main and two ahead of the previous development cursor. Integration remains `ad36459`. No new upstream branches or PRs. Both new commits modify only `tools/tests/test_v614.py`. All prior gameplay findings remain open or unverified; no implementation fix since previous development review.
- ENG-009: bridge test records first-hit position but only asserts positive artillery damage across a 20-second window; does not assert crossing progress or attribution to designated posts. Coverage gap, not established gameplay regression. Suggested precise acceptance fixture and test-only seeded reproducibility recorded in [698b1af](https://github.com/ChinITRepo/Test1/commit/698b1af072309689d96e7b2b08b6e8f8d862f33d). Three passing runs reported by upstream commit, not independently executed.
- Historical seven fork PRs no longer tracked routinely, per operator direction. Prioritize behavior-preserving groundwork and small modular extractions under existing project rules. No upstream writes or gameplay changes.

## 2026-12-15 — formation command foundation

- Upstream main and development remain `2529c916fca32f43fe8af0bd943b742331d03e42` (v6.14); integration `ad36459`. No new gameplay changes or upstream PRs identified in this checkpoint.
- ENG-006a: verified numeric match-local IDs and the integration constraint between the 256-ID wire cap and whole-selection formation geometry. Proposed pure formation planner extraction, explicit local/remote command adapters, atomic formation planning for any supported larger batch and regression fixtures preserving order, markers and specialised actions. See [930ebf6](https://github.com/ChinITRepo/Test1/commit/930ebf6faf30127a78f5adc141173bb8975041b0). Static source review only; no gameplay changes or runtime tests.
